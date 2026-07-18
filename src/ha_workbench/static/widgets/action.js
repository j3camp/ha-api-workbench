export async function mount(root, context) {
  root.innerHTML = `<form class="d-flex flex-column gap-2"><div class="row g-2"><div class="col"><label class="form-label">Domain</label><input name="domain" class="form-control form-control-sm" value="light"></div><div class="col"><label class="form-label">Action</label><input name="service" class="form-control form-control-sm" value="turn_on"></div></div><div><label class="form-label">Target entity_id</label><input name="entity" class="form-control form-control-sm" placeholder="light.living_room"></div><div><label class="form-label">service_data JSON</label><textarea name="data" class="form-control code-area" rows="4">{}</textarea></div><div class="alert alert-warning py-2 small mb-0">This can control a real device. Review target and payload before running.</div><button class="btn btn-accent btn-sm" type="submit">Confirm and call action</button></form><pre class="mt-2 small response-output"></pre>`;
  const form = root.querySelector('form');
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const values = new FormData(form);
    try {
      const command = { type: 'call_service', domain: values.get('domain'), service: values.get('service'), service_data: JSON.parse(values.get('data') || '{}') };
      if (values.get('entity')) command.target = { entity_id: values.get('entity') };
      const result = await context.api.ws(command, true);
      root.querySelector('.response-output').textContent = context.api.formatJSON(result);
      context.api.toast('Action completed.', 'success');
    } catch (error) { context.api.toast(error.message, 'error'); }
  });
  return null;
}

