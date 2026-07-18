export async function mount(root, context) {
  root.innerHTML = `
    <form id="${context.id}-form" class="d-flex flex-column gap-3">
      <div><label class="form-label">Home Assistant URL</label><input name="base_url" class="form-control" placeholder="http://homeassistant.local:8123" required></div>
      <div><label class="form-label">Access token</label><input name="token" type="password" class="form-control" autocomplete="off" placeholder="Long-lived access token" required></div>
      <div class="d-flex align-items-center justify-content-between gap-2">
        <div class="form-check"><input name="verify_ssl" class="form-check-input" type="checkbox" checked><label class="form-check-label small">Verify TLS</label></div>
        <button class="btn btn-accent btn-sm" type="submit">Connect</button>
      </div>
    </form>
    <div class="status-line mt-3"><span class="connection-text">Disconnected</span><button class="btn btn-sm btn-link text-danger p-0 disconnect-btn">Disconnect</button></div>`;
  const form = root.querySelector('form');
  const text = root.querySelector('.connection-text');
  const update = status => { text.textContent = status.connected ? `${status.base_url || 'Home Assistant'} · ${status.ha_version || ''}` : 'Disconnected'; };
  const statusListener = event => update(event.detail);
  document.addEventListener('ha:status', statusListener);
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const values = new FormData(form);
    try {
      const status = await context.api.connect({ base_url: values.get('base_url'), token: values.get('token'), verify_ssl: values.get('verify_ssl') === 'on' });
      form.elements.token.value = '';
      update(status);
      context.api.toast('Connected to Home Assistant.', 'success');
    } catch (error) { context.api.toast(error.message, 'error'); }
  });
  root.querySelector('.disconnect-btn').addEventListener('click', async () => { await context.api.disconnect(); update({ connected: false }); });
  context.api.status().then(update).catch(() => {});
  return () => document.removeEventListener('ha:status', statusListener);
}
