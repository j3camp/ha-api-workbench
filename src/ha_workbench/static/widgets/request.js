export async function mount(root, context) {
  root.innerHTML = `<div class="input-group input-group-sm mb-2"><select class="form-select method" style="max-width:90px"><option>GET</option><option>POST</option><option>DELETE</option></select><input class="form-control path" value="/api/config"></div><textarea class="form-control code-area body" rows="5">{}</textarea><div class="form-check mt-2"><input class="form-check-input confirm" type="checkbox"><label class="form-check-label small">Confirm write/execute request</label></div><button class="btn btn-accent btn-sm mt-2 run">Send request</button><pre class="response-output mt-2"></pre>`;
  const run = async () => {
    try {
      const method = root.querySelector('.method').value;
      const result = await context.api.rest(method, root.querySelector('.path').value, JSON.parse(root.querySelector('.body').value || '{}'), root.querySelector('.confirm').checked);
      root.querySelector('.response-output').textContent = context.api.formatJSON(result);
    } catch (error) { context.api.toast(error.message, 'error'); }
  };
  root.querySelector('.run').addEventListener('click', run);
  context.refreshButton.addEventListener('click', run);
  return null;
}

