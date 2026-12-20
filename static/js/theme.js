// Persists theme preference in-memory + localStorage(fallback safe for
// plain server-rendered pages; NOT used inside Artifacts sandboxes).
(function () {
  const root = document.documentElement;
  const toggleBtn = document.getElementById('themeToggle');
  const stored = window.localStorage ? localStorage.getItem('theme') : null;
  const preferred = stored || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  root.setAttribute('data-bs-theme', preferred);
  updateIcon(preferred);

  if (toggleBtn) {
    toggleBtn.addEventListener('click', function () {
      const current = root.getAttribute('data-bs-theme');
      const next = current === 'dark' ? 'light' : 'dark';
      root.setAttribute('data-bs-theme', next);
      if (window.localStorage) localStorage.setItem('theme', next);
      updateIcon(next);
    });
  }

  function updateIcon(theme) {
    if (!toggleBtn) return;
    toggleBtn.innerHTML = theme === 'dark'
      ? '<i class="bi bi-sun-fill"></i>'
      : '<i class="bi bi-moon-stars-fill"></i>';
  }
})();
