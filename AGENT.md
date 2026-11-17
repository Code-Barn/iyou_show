# AGENT.md: Operational Contract for Autonomous & Human Engineers

**Satellite:** `iyou_show` (`show.iyou.me`)  
**Ecosystem:** Omni-Social Sovereign Mesh  
**Role:** Zero-Custody Video Channel Indexer & Multi-Source `Plyr.js` Streaming Satellite  
**Standard Specification:** `OMNI-CREATOR-SPEC-V1` (§2.3, §3, §4, §5.2, §6) & `STANDARD_UI_SPECIFICATION.md` (v2.2.0)  
**Port:** `8029` | **Accent:** `rose` (`#F43F5E`) | **License:** `AGPL-3.0`  
**OIDC Client ID:** `iyou-show-satellite-client`  

---

## 1. Project Mission & Identity

`iyou_show` is a distraction-free, zero-custody video channel indexer and multi-source player in the Omni-Social sovereign mesh. Operating alongside sibling creator satellites (`iyou_clar` for identity and attestation authority, `iyou_muse` for museum-grade visual exhibition, and `iyou_hear` for V4V podcast/audio streaming), `iyou_show` enables creators to index their video catalogs across sovereign Blossom `BUD-01` mirrors and legacy video hosting platforms (YouTube, Odysee, Rumble, PeerTube) without surrendering custody, audience ownership, or editorial control.

---

## 2. The 7 Uncompromising Invariants of `iyou_show`

Every autonomous agent, AI assistant, and human engineer operating in this repository MUST preserve these seven architectural invariants under all circumstances:

### Invariant 1: Zero-Custody Storage & Zero Transcoding
- **Zero Raw Media Payloads:** Never store binary video payloads (`.mp4`, `.webm`, `.mkv`), blob streams, or raw footage in SQLite, PostgreSQL, or local disk storage.
- **Zero Transcoding Overhead:** Never introduce FFmpeg, Celery transcode queues, HLS segment slicers, or CPU-intensive re-encoding workers.
- **Storage Contract (`apps/core/models.py`):** Store strictly cryptographic content-addressed SHA-256 hashes (`blossom_sha256`), canonical Blossom URLs (`blossom_url`), external provider identifiers, and embed links (`external_embed_url`).

### Invariant 2: Blossom-First Failover Cascade
- **Sovereignty First:** Always probe sovereign Blossom `BUD-01` mirrors first via client-side non-blocking `HEAD` request before falling back to external platforms.
- **Resolution Contract (`apps/core/playback.py`):** Conform strictly to `resolve_playback_source(record, blossom_probe_success)` (`OMNI-CREATOR-SPEC-V1` §6.2 Test Vector 2). If Blossom is reachable, stream HTML5 MP4 with the `⚡ Sovereign Blossom Mirror` indicator badge. If unreachable or offline, failover seamlessly to the external embed provider (`youtube`, `odysee`, `rumble`, `peertube`).

### Invariant 3: Anti-Algorithm & Anti-Noise Invariant
- **No Autoplay Doom Loops:** Never implement algorithmic autoplay rabbit holes, behavioral recommendation feeds, engagement dopamine scoring, or trending heatmaps.
- **No Third-Party Ad Injection:** Never inject behavioral ad networks, tracking telemetry pixels, or intrusive commercial monetization overlays. Channel catalogs and episode lists are strictly chronological or creator-curated.

### Invariant 4: Inherited `dep.bracket` Youth Ring-Fencing
- **Enclave Policy Invariant (`apps/core/guard.py`):** Consume the `dep.bracket` token claim from OIDC identity tokens and session claims (`OMNI-CREATOR-SPEC-V1` §4.1).
  - `U14`: Walled-garden experience restricted exclusively to `safety_tier = "all_ages"`. Non-compliant content raises `Http404`.
  - `U14_U18`: Discovery restricted to `safety_tier__in = ["all_ages", "teen_safe"]`. Any interaction navigating out to external third-party platforms requires the `.dep-interstitial-guard` modal (`templates/includes/_interstitial_guard_modal.html`).
  - `ADULT`: Unrestricted sovereign access.

### Invariant 5: Zero-CDN Runtime Asset Rule (Rules 7 & 8)
- **Rule 7 (No Runtime Compilers):** Never load `cdn.tailwindcss.com` or runtime Babel/Tailwind script compilers. Tailwind CSS MUST be statically compiled to `static/css/output.css` via `npm run build:css`.
- **Rule 8 (Locally Vendored JS/CSS):** All frontend libraries (including `Plyr.js` and its SVG sprite sheet) MUST be vendored locally in `static/vendor/plyr/` (`plyr.min.js`, `plyr.min.css`, `plyr.svg`). Never load player bundles from unpinned external CDNs (`cdnjs`, `unpkg`, `jsdelivr`).

### Invariant 6: Cookie & Header Isolation
- **Cookie Isolation:** Retain satellite-isolated cookie identifiers:
  ```python
  SESSION_COOKIE_NAME = "show_sessionid"
  CSRF_COOKIE_NAME = "show_csrftoken"
  ```
- **Standard UI Compliance:** Do not hand-edit `templates/includes/_ecosystem_bar.html` (generated canonically by `omni_social`). Preserve the dual theme-reactive Cancer crab brand assets in `templates/includes/_standard_header.html` and `templates/includes/_footer.html` (Polly Pattern).

### Invariant 7: 127.0.0.1 Local Loopback Rule
- **Mesh Loopback:** Always bind local development and mesh endpoints to `127.0.0.1` (`http://127.0.0.1:8029`).
- **Environment-Aware Clar Defaults:** In `config/settings.py`, `CLAR_BASE_URL` MUST default to `"http://127.0.0.1:8004"` when `DEBUG = True` and `"https://clar.iyou.me"` when `DEBUG = False`, preserving `.env` override capability. Local relays bind to `ws://127.0.0.1:9003` / enclave `127.0.0.1:9001`.

---

## 3. Repository Architecture Map

```
iyou_show/
├── AGENT.md                             # This autonomous agent operating contract
├── README.md                            # High-level overview & quickstart
├── TODO.md                              # Roadmap & milestone tracker
├── manage.py                            # Django management CLI
├── package.json                         # Node toolchain for Tailwind CSS
├── pyproject.toml                       # Python package dependencies & ruff configuration
├── tailwind.config.js                   # Tailwind CSS theme & content configuration
├── uv.lock                              # Deterministic Python dependency lockfile
├── apps/
│   └── core/
│       ├── admin.py                     # Django admin registrations
│       ├── apps.py                      # App configuration (CoreConfig)
│       ├── auth_pkce.py                 # Secretless PKCE (S256) OIDC auth backend & views
│       ├── clar_sync.py                 # Manifest sync, embed parsers & attach_video_to_channel()
│       ├── context_processors.py        # show_context (dep_bracket, clar_base_url, rose accent)
│       ├── guard.py                     # dep.bracket youth ring-fencing query filters
│       ├── management/
│       │   └── commands/
│       │       └── seed_demo_channels.py# Idempotent demo seeder (dev-lemons, oopsyseason, elena_dance)
│       ├── migrations/
│       │   └── 0001_initial.py          # Initial schema for CreatorChannel & VideoEntry
│       ├── models.py                    # Zero-custody CreatorChannel & VideoEntry models
│       ├── playback.py                  # resolve_playback_source cascade resolver (§6.2)
│       ├── tests.py                     # 24/24 passing unit & conformance tests
│       ├── urls.py                      # Core route definitions
│       └── views.py                     # ChannelListView, ChannelDetailView, VideoDetailView, SyncView
├── config/
│   ├── asgi.py                          # ASGI application entrypoint
│   ├── settings.py                      # Django configuration & ecosystem invariants
│   ├── urls.py                          # Root URL configuration
│   └── wsgi.py                          # WSGI application entrypoint
├── docs/
│   ├── SHOW_DEVELOPER_GUIDE.md          # Comprehensive technical developer manual
│   ├── assets/                          # Canonical source masters (Cancer crab light/dark JPEG masters)
│   └── ecosystem_shared/                # Authoritative ecosystem specifications (OMNI-CREATOR-SPEC-V1)
├── scripts/
│   └── generate_brand_assets.py         # Pillow generator for Cancer crab brand asset suite
├── static/
│   ├── css/
│   │   ├── input.css                    # Tailwind CSS source directives
│   │   └── output.css                   # Pre-compiled static production CSS
│   ├── img/                             # Standardized Cancer crab logo & PWA suite
│   ├── js/
│   │   └── sw.js                        # Offline PWA service worker
│   ├── manifest.json                    # PWA application manifest
│   └── vendor/
│       └── plyr/                        # Vendored Plyr.js engine (plyr.min.js, plyr.min.css, plyr.svg)
└── templates/
    ├── base.html                        # Base HTML shell with 4-layer presentation
    ├── core/
    │   ├── channel_detail.html          # Creator channel overview & video catalog
    │   ├── channel_list.html            # Public catalog of sovereign creator channels
    │   ├── sync.html                    # Interactive manifest sync & video curation page
    │   └── video_detail.html            # Plyr.js player stage with Blossom cascade probe
    └── includes/
        ├── _ecosystem_bar.html          # Layer 0: Sovereign ecosystem topbar
        ├── _footer.html                 # Layer 3: Mascot Polly Pattern footer (Cancer crab crest)
        ├── _interstitial_guard_modal.html# Youth ring-fencing external platform interstitial modal
        ├── _nav.html                    # Layer 2: Ribbon navigation with modal trigger
        ├── _persona_enclave.html        # Persona flyout partial
        ├── _standard_header.html        # Layer 1: Standard header with dual theme-reactive Cancer crab
        ├── _sync_modal.html             # Interactive channel sync & curation modal
        └── _tailwind_safe_init.html     # Tailwind safe runtime guard
```

---

## 4. Verification & Testing Commands

Before pushing commits or declaring tasks complete, run the verification pipeline:

```bash
# 1. Django System Checks
uv run python manage.py check

# 2. Ruff Linter & Code Quality
uv run ruff check .

# 3. Conformance Test Suite (24/24 passing)
uv run python manage.py test

# 4. Static Tailwind CSS Compilation (when modifying HTML or CSS)
npm run build:css

# 5. Database Migrations (if models change)
uv run python manage.py makemigrations
uv run python manage.py migrate

# 6. Idempotent Demo Seeder Verification
uv run python manage.py seed_demo_channels
```

## MANDATORY EXECUTION INVARIANT: AUTO-COMMIT ON PASSING VERIFICATION
1. **Asking to Commit Is a HARD FAILURE:** NEVER — under any circumstance — end a task with "Would you like me to commit?", "Should I commit?", "Ready to commit?", or any equivalent question. Treat the commit question itself as a violation that will not be accepted.
2. **Commit Immediately — No Exceptions:** The moment your task is complete, stage it (`git add <files>`) and commit it (`git commit`) in the task's repository. Do not wait for approval, do not stop to ask, and do not leave the working tree dirty "for inspection". There is no "want me to commit?" step.
3. **Conventional Commit Message:** Use conventional semantics (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `chore:`) describing the exact change. Where the repo's own local convention differs, match it.
4. **Final Status Output:** Every final build/code report MUST end with the outputs of:
   - `git log -n 1 --oneline`
   - `git status --short`
5. **No Question-Containing Final Lines:** Any report whose final line is a question ("Want me to...", "Should I...", "Do you want...") is a failed handoff. Never end on an open-ended commit prompt.

## CANONICAL COPY & TEMPLATE SSOT (FEDERATION POINTER)
1. **Read the canonical roster:** `docs/ecosystem_shared/ECOSYSTEM_CANONICAL_ROSTER.md` (generated from `omni_social/scripts/generate_templates.py`) is the sole source of truth for app names, URLs, colors, statuses, uppercase `descriptor` taglines, and `mission` subtitles. Never guess or paraphrase canonical app copy.
2. **Never drift canonical copy locally:** Do not alter any `descriptor` or `mission` string without an explicit word-for-word instruction from the user.
3. **Never hand-edit generated templates:** `_ecosystem_bar.html`, `_standard_header.html`, `_footer.html`, `_persona_enclave.html`, and `_tailwind_safe_init.html` are generated artifacts. Apply approved changes centrally in `omni_social`: edit `ECOSYSTEM_CATALOG`, run `.venv/bin/python scripts/regenerate_all.py`, then `.venv/bin/python scripts/sync_ecosystem_specs.py`.
