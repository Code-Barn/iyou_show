(function () {
  const KEY = "iyou_theme";
  const html = document.documentElement;

  function setCookie(name, value, days = 365) {
    const expires = new Date(Date.now() + days * 864e5).toUTCString();
    document.cookie = `${name}=${encodeURIComponent(value)}; expires=${expires}; path=/; SameSite=Lax`;
  }

  function getSavedTheme() {
    try {
      const cookieMatch = document.cookie.match(/(?:^|; )iyou_theme=([^;]*)/);
      if (cookieMatch) {
        return decodeURIComponent(cookieMatch[1]);
      }
      const stored = localStorage.getItem(KEY);
      if (stored) {
        return stored;
      }
      return (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) ? "dark" : "light";
    } catch (e) {
      return "dark";
    }
  }

  function apply(theme) {
    if (theme === "light") {
      html.classList.remove("dark");
    } else {
      html.classList.add("dark");
    }
  }

  function toggleTheme() {
    const isDark = html.classList.contains("dark");
    const next = isDark ? "light" : "dark";
    try {
      localStorage.setItem(KEY, next);
      setCookie(KEY, next);
    } catch (e) {}
    apply(next);
  }

  window.toggleTheme = toggleTheme;

  // Apply on init
  apply(getSavedTheme());

  function bindToggle() {
    const btn = document.getElementById("theme-toggle");
    if (btn && !btn.__themeBound) {
      btn.__themeBound = true;
      btn.addEventListener("click", toggleTheme);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindToggle);
  } else {
    bindToggle();
  }
})();
