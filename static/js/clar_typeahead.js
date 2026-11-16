/**
 * clar_typeahead.js
 * Live debounced search & autocomplete against iyou_clar /api/v1/creators/search/
 * OMNI-CREATOR-SPEC-V1
 */
(function() {
  'use strict';

  function initClarTypeahead(options) {
    options = options || {};
    const inputSelector = options.inputSelector || 'input[data-clar-typeahead], #modal-sync-handle, #handle, #modal-handle-input, #handle-input, #artist_handle_input, #artist_handle_b';
    const inputs = document.querySelectorAll(inputSelector);
    if (!inputs.length) return;

    inputs.forEach(input => {
      if (input.dataset.clarTypeaheadBound) return;
      input.dataset.clarTypeaheadBound = 'true';
      setupInputTypeahead(input, options);
    });
  }

  function setupInputTypeahead(input, options) {
    // Find closest relative positioning container or add it to parent
    let container = input.closest('.relative');
    if (!container) {
      container = input.parentElement;
      if (container && !container.classList.contains('relative')) {
        container.classList.add('relative');
      }
    }
    if (!container) return;

    // Detect media filter: options > input dataset > body dataset > window global
    const mediaFilter = options.mediaFilter ||
      input.dataset.mediaFilter ||
      (document.body ? document.body.dataset.mediaFilter : '') ||
      (window.CLAR_TYPEAHEAD_MEDIA_FILTER || '');

    // Satellite accent theme
    const accent = (mediaFilter === 'audio')
      ? { text: 'text-amber-500', bgText: 'text-amber-600 dark:text-amber-400', bg: 'bg-amber-500/10', border: 'border-amber-500/20', ring: 'ring-amber-500' }
      : (mediaFilter === 'visual')
      ? { text: 'text-purple-500', bgText: 'text-purple-600 dark:text-purple-400', bg: 'bg-purple-500/10', border: 'border-purple-500/20', ring: 'ring-purple-500' }
      : { text: 'text-rose-500', bgText: 'text-rose-600 dark:text-rose-400', bg: 'bg-rose-500/10', border: 'border-rose-500/20', ring: 'ring-rose-500' };

    // Default CLAR base URL
    const defaultClarUrl = options.clarBaseUrl ||
      input.dataset.clarBaseUrl ||
      window.CLAR_BASE_URL ||
      'https://clar.iyou.me';

    // Create dropdown container
    const dropdown = document.createElement('div');
    dropdown.className = 'clar-typeahead-dropdown hidden absolute left-0 right-0 top-full mt-1.5 z-50 bg-white dark:bg-[#0E1526] border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl overflow-hidden max-h-80 overflow-y-auto font-sans text-xs';
    dropdown.setAttribute('role', 'listbox');
    container.appendChild(dropdown);

    let debounceTimer = null;
    let currentAbortController = null;
    let selectedIndex = -1;
    let bypassMediaFilter = false;

    function getClarBaseUrl() {
      const form = input.closest('form');
      if (form) {
        const overrideInput = form.querySelector('input[name="clar_base_url"]');
        if (overrideInput && overrideInput.value.trim()) {
          return overrideInput.value.trim().replace(/\/+$/, '');
        }
      }
      if (window.CLAR_BASE_URL && window.CLAR_BASE_URL.trim()) {
        return window.CLAR_BASE_URL.trim().replace(/\/+$/, '');
      }
      return defaultClarUrl.replace(/\/+$/, '');
    }

    input.addEventListener('input', function() {
      clearTimeout(debounceTimer);
      const rawVal = input.value.trim();
      const cleanVal = rawVal.replace(/^@+/, '').trim();

      if (cleanVal.length < 2) {
        closeDropdown();
        return;
      }

      debounceTimer = setTimeout(() => {
        fetchCandidates(cleanVal);
      }, 250);
    });

    input.addEventListener('keydown', function(e) {
      const items = dropdown.querySelectorAll('.clar-candidate-item');
      if (!items.length || dropdown.classList.contains('hidden')) return;

      if (e.key === 'ArrowDown') {
        e.preventDefault();
        selectedIndex = (selectedIndex + 1) % items.length;
        updateSelection(items);
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        selectedIndex = (selectedIndex - 1 + items.length) % items.length;
        updateSelection(items);
      } else if (e.key === 'Enter') {
        if (selectedIndex >= 0 && selectedIndex < items.length) {
          e.preventDefault();
          items[selectedIndex].click();
        }
      } else if (e.key === 'Escape') {
        closeDropdown();
      }
    });

    document.addEventListener('click', function(e) {
      if (!container.contains(e.target)) {
        closeDropdown();
      }
    });

    function updateSelection(items) {
      items.forEach((item, idx) => {
        if (idx === selectedIndex) {
          item.classList.add('bg-slate-100', 'dark:bg-slate-800/80');
          item.scrollIntoView({ block: 'nearest' });
        } else {
          item.classList.remove('bg-slate-100', 'dark:bg-slate-800/80');
        }
      });
    }

    function closeDropdown() {
      dropdown.classList.add('hidden');
      dropdown.innerHTML = '';
      selectedIndex = -1;
      bypassMediaFilter = false;
      if (currentAbortController) {
        currentAbortController.abort();
        currentAbortController = null;
      }
    }

    async function fetchCandidates(q) {
      if (currentAbortController) {
        currentAbortController.abort();
      }
      currentAbortController = new AbortController();

      const clarUrl = getClarBaseUrl();
      const activeFilter = bypassMediaFilter ? '' : mediaFilter;

      let searchUrl = `${clarUrl}/api/v1/creators/search/?q=${encodeURIComponent(q)}&limit=8`;
      if (activeFilter) {
        searchUrl += `&media=${encodeURIComponent(activeFilter)}`;
      }

      try {
        let resp = await fetch(searchUrl, { signal: currentAbortController.signal });
        if (!resp.ok && activeFilter) {
          resp = await fetch(`${clarUrl}/api/v1/creators/search/?q=${encodeURIComponent(q)}&limit=8`, {
            signal: currentAbortController.signal
          });
        }
        if (!resp.ok) return;

        let data = await resp.json();
        let results = (data && data.results) ? data.results : [];

        // Fallback: if media filter returned 0 matches, auto-fallback to all creators
        if (results.length === 0 && activeFilter && !bypassMediaFilter) {
          const fallbackResp = await fetch(
            `${clarUrl}/api/v1/creators/search/?q=${encodeURIComponent(q)}&limit=8`,
            { signal: currentAbortController.signal }
          );
          if (fallbackResp.ok) {
            const fallbackData = await fallbackResp.json();
            const fallbackResults = (fallbackData && fallbackData.results) ? fallbackData.results : [];
            if (fallbackResults.length > 0) {
              results = fallbackResults;
              bypassMediaFilter = true;
            }
          }
        }

        renderDropdown(results, q, activeFilter && !bypassMediaFilter);
      } catch (err) {
        if (err.name !== 'AbortError') {
          console.debug('[clar_typeahead] Search fetch error:', err);
        }
      }
    }

    function renderDropdown(candidates, query, wasFiltered) {
      if (!candidates || candidates.length === 0) {
        dropdown.innerHTML = `
          <div class="p-3.5 text-slate-400 dark:text-slate-500 text-center font-mono text-[11px]">
            No creators found matching "@${escapeHtml(query)}" on CLAR
          </div>
        `;
        dropdown.classList.remove('hidden');
        selectedIndex = -1;
        return;
      }

      let filterNote = '';
      if (wasFiltered && mediaFilter) {
        filterNote = `media: <span class="${accent.text} font-semibold">${escapeHtml(mediaFilter)}</span>`;
      } else if (mediaFilter && bypassMediaFilter) {
        filterNote = `<span class="text-amber-500 font-semibold">all creators</span>`;
      }

      let html = `
        <div class="px-3 py-1.5 bg-slate-50 dark:bg-slate-950/70 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between text-[10px] font-mono text-slate-400">
          <span>iyou_clar Mesh Directory ${filterNote ? `(${filterNote})` : ''}</span>
          <span>${candidates.length} result${candidates.length === 1 ? '' : 's'}</span>
        </div>
        <div class="divide-y divide-slate-100 dark:divide-slate-800/60">
      `;

      candidates.forEach((c) => {
        const initials = getInitials(c.canonical_name || c.handle);
        const avatarHtml = c.avatar_url
          ? `<div class="relative w-8 h-8 shrink-0">
               <img src="${escapeHtml(c.avatar_url)}" alt="${escapeHtml(c.canonical_name)}" class="w-8 h-8 rounded-lg object-cover border border-slate-200 dark:border-slate-700 bg-slate-100 dark:bg-slate-800" onerror="this.style.display='none'; if(this.nextElementSibling) this.nextElementSibling.classList.remove('hidden');">
               <div class="w-8 h-8 rounded-lg ${accent.bg} ${accent.bgText} font-mono font-bold flex items-center justify-center border ${accent.border} text-xs hidden">${initials}</div>
             </div>`
          : `<div class="w-8 h-8 rounded-lg ${accent.bg} ${accent.bgText} font-mono font-bold flex items-center justify-center shrink-0 border ${accent.border} text-xs">${initials}</div>`;

        const verifiedBadge = c.is_verified
          ? `<span class="text-[9px] px-1 py-0.2 rounded bg-sky-100 text-sky-800 dark:bg-sky-500/20 dark:text-sky-300 font-mono font-semibold" title="Domain / Cryptographically Attested">✓</span>`
          : '';

        const pillarBadge = c.pillar
          ? `<span class="text-[9px] px-1.5 py-0.2 rounded bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400 font-mono uppercase">${escapeHtml(c.pillar)}</span>`
          : '';

        const platforms = (c.platforms || []).slice(0, 3).map(p =>
          `<span class="text-[8px] px-1 py-0.2 rounded bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400 font-mono">${escapeHtml(p)}</span>`
        ).join('');

        html += `
          <div class="clar-candidate-item p-2.5 hover:bg-slate-50 dark:hover:bg-slate-800/80 cursor-pointer flex items-center justify-between gap-3 transition" data-handle="${escapeHtml(c.handle)}">
            <div class="flex items-center gap-2.5 min-w-0">
              ${avatarHtml}
              <div class="min-w-0">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <span class="font-bold text-slate-900 dark:text-white truncate text-xs">${escapeHtml(c.canonical_name)}</span>
                  ${verifiedBadge}
                  ${pillarBadge}
                </div>
                <div class="text-[11px] font-mono text-slate-500 dark:text-slate-400 truncate">
                  @${escapeHtml(c.handle)}
                </div>
              </div>
            </div>
            <div class="flex items-center gap-1 shrink-0">
              ${platforms}
            </div>
          </div>
        `;
      });

      html += `</div>`;
      dropdown.innerHTML = html;
      dropdown.classList.remove('hidden');
      selectedIndex = -1;

      dropdown.querySelectorAll('.clar-candidate-item').forEach(item => {
        item.addEventListener('click', function(e) {
          e.preventDefault();
          e.stopPropagation();
          const handle = this.dataset.handle;
          if (!handle) return;

          // Check if there is an '@' prefix outside the input
          const containerHasAt = container.querySelector('span.select-none, span.font-mono, span');
          if (containerHasAt && containerHasAt.textContent.trim() === '@') {
            input.value = handle;
          } else {
            input.value = `@${handle}`;
          }

          input.dispatchEvent(new Event('input', { bubbles: true }));
          input.dispatchEvent(new Event('change', { bubbles: true }));

          closeDropdown();

          // Highlight the submit button
          const form = input.closest('form');
          if (form) {
            const submitBtn = form.querySelector('button[type="submit"]');
            if (submitBtn) {
              submitBtn.classList.add('ring-4', accent.ring, 'ring-offset-2', 'scale-[1.02]');
              submitBtn.focus();
              setTimeout(() => {
                submitBtn.classList.remove('ring-4', accent.ring, 'ring-offset-2', 'scale-[1.02]');
              }, 1200);
            }
          }
        });
      });
    }
  }

  function getInitials(name) {
    if (!name) return 'CL';
    const clean = name.replace(/^@/, '').trim();
    const parts = clean.split(/[\s_-]+/).filter(Boolean);
    if (parts.length >= 2) {
      return (parts[0][0] + parts[1][0]).toUpperCase();
    }
    return clean.slice(0, 2).toUpperCase();
  }

  function escapeHtml(str) {
    if (!str) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => initClarTypeahead({}));
  } else {
    initClarTypeahead({});
  }

  window.initClarTypeahead = initClarTypeahead;
})();
