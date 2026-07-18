(function () {
  const socket = typeof io !== 'undefined' ? io({ transports: ['websocket', 'polling'] }) : null;

  async function fetchJSON(url, options = {}) {
    const response = await fetch(url, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    });
    let data;
    try { data = await response.json(); } catch (_) { data = { ok: false, error: await response.text() }; }
    if (!response.ok) throw new Error(data.error || `HTTP ${response.status}`);
    return data;
  }

  function toast(message, tone = 'info') {
    const root = document.getElementById('toastContainer');
    if (!root) return;
    const el = document.createElement('div');
    el.className = `toast text-bg-${tone === 'error' ? 'danger' : tone === 'success' ? 'success' : 'dark'} border`;
    el.innerHTML = `<div class="d-flex"><div class="toast-body"></div><button class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
    el.querySelector('.toast-body').textContent = message;
    root.appendChild(el);
    const instance = bootstrap.Toast.getOrCreateInstance(el, { delay: 4200 });
    el.addEventListener('hidden.bs.toast', () => el.remove());
    instance.show();
  }

  function formatJSON(value) {
    return JSON.stringify(value, null, 2);
  }

  function setStatus(status) {
    const badge = document.getElementById('globalConnectionBadge');
    if (badge) {
      badge.classList.toggle('online', !!status.connected);
      badge.classList.toggle('offline', !status.connected);
      badge.querySelector('span:last-child').textContent = status.connected
        ? `HA ${status.ha_version || 'Connected'}` : 'Disconnected';
    }
    document.dispatchEvent(new CustomEvent('ha:status', { detail: status }));
  }

  const api = {
    socket,
    fetchJSON,
    toast,
    formatJSON,
    status: () => fetchJSON('/api/session/status'),
    connect: (payload) => fetchJSON('/api/session/connect', { method: 'POST', body: JSON.stringify(payload) }),
    disconnect: () => fetchJSON('/api/session/disconnect', { method: 'POST', body: '{}' }),
    states: () => fetchJSON('/api/ha/states'),
    rest: (method, path, body = null, confirm = false, params = null) => fetchJSON('/api/ha/rest', {
      method: 'POST', body: JSON.stringify({ method, path, body, confirm, params }),
    }),
    ws: (command, confirm = false) => fetchJSON('/api/ha/ws', {
      method: 'POST', body: JSON.stringify({ command, confirm }),
    }),
    subscribe: (eventType) => fetchJSON('/api/ha/events/subscribe', {
      method: 'POST', body: JSON.stringify({ event_type: eventType || null }),
    }),
  };

  if (socket) {
    socket.on('connect', () => socket.emit('join_workbench'));
    socket.on('ha_status', setStatus);
    socket.on('ha_event', (payload) => document.dispatchEvent(new CustomEvent('ha:event', { detail: payload })));
  }
  api.status().then(setStatus).catch(() => setStatus({ connected: false }));
  window.HAWorkbench = api;
  document.addEventListener('DOMContentLoaded', () => { if (window.lucide) lucide.createIcons(); });
})();

