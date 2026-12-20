// Shared helpers used by every page that talks to the REST API or opens
// a WebSocket connection.

function getCsrfToken() {
  const meta = document.querySelector('meta[name="csrf-token"]');
  return meta ? meta.getAttribute('content') : '';
}

function apiFetch(url, options = {}) {
  const opts = Object.assign({}, options);
  opts.headers = Object.assign({
    'X-CSRFToken': getCsrfToken(),
    'Content-Type': 'application/json',
  }, opts.headers || {});
  opts.credentials = 'same-origin';
  return fetch(url, opts).then(async (res) => {
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || 'Request failed');
      err.data = data;
      throw err;
    }
    return data;
  });
}

function buildWsUrl(path) {
  const scheme = window.location.protocol === 'https:' ? 'wss' : 'ws';
  return `${scheme}://${window.location.host}${path}`;
}

// Basic auto-reconnect wrapper around WebSocket.
function connectResilientSocket(path, handlers) {
  let socket;
  let attempt = 0;

  function connect() {
    socket = new WebSocket(buildWsUrl(path));

    socket.addEventListener('open', () => {
      attempt = 0;
      if (handlers.onOpen) handlers.onOpen(socket);
    });

    socket.addEventListener('message', (event) => {
      try {
        const data = JSON.parse(event.data);
        if (handlers.onMessage) handlers.onMessage(data, socket);
      } catch (e) {
        console.error('Failed to parse WS message', e);
      }
    });

    socket.addEventListener('close', () => {
      if (handlers.onClose) handlers.onClose();
      attempt += 1;
      const delay = Math.min(1000 * (2 ** attempt), 15000);
      setTimeout(connect, delay);
    });

    socket.addEventListener('error', () => socket.close());
  }

  connect();
  return {
    send: (obj) => { if (socket && socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(obj)); },
  };
}
