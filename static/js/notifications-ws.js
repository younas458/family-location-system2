// Connects to /ws/notifications/ on every authenticated page so the bell
// badge count updates live and a toast pops for high-priority events
// (SOS) without the user needing to be on a specific family's page.
document.addEventListener('DOMContentLoaded', function () {
  connectResilientSocket('/ws/notifications/', {
    onMessage: function (data) {
      if (data.type === 'notification.new') {
        bumpBellBadge();
        if (data.notification_type === 'sos') {
          showToast(data.message, 'danger');
        } else {
          showToast(data.message, 'info');
        }
      }
    },
  });
});

function bumpBellBadge() {
  const bell = document.querySelector('.nav-link[href*="notifications"]');
  if (!bell) return;
  let badge = bell.querySelector('.badge');
  if (!badge) {
    badge = document.createElement('span');
    badge.className = 'position-absolute top-0 start-100 translate-middle badge rounded-pill bg-danger';
    bell.appendChild(badge);
  }
  const current = parseInt(badge.textContent || '0', 10);
  badge.textContent = current + 1;
}

function showToast(message, variant) {
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container position-fixed bottom-0 end-0 p-3';
    container.style.zIndex = 1080;
    document.body.appendChild(container);
  }
  const toastEl = document.createElement('div');
  toastEl.className = `toast align-items-center text-bg-${variant} border-0`;
  toastEl.setAttribute('role', 'alert');
  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${message}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button>
    </div>`;
  container.appendChild(toastEl);
  const toast = new bootstrap.Toast(toastEl, { delay: 6000 });
  toast.show();
  toastEl.addEventListener('hidden.bs.toast', () => toastEl.remove());
}
