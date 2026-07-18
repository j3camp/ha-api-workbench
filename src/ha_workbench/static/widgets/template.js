export async function mount(root, context) {
  root.innerHTML = `<textarea class="form-control code-area template-source" rows="7">{% for area in areas() %}{{ area_name(area) }}: {{ area_entities(area) | count }} entities\n{% endfor %}</textarea><button class="btn btn-accent btn-sm mt-2 render">Render template</button><pre class="mt-2 response-output"></pre>`;
  const run = async () => {
    try { const result = await context.api.rest('POST', '/api/template', { template: root.querySelector('.template-source').value }, true); root.querySelector('.response-output').textContent = typeof result.body === 'string' ? result.body : context.api.formatJSON(result.body); }
    catch (error) { context.api.toast(error.message, 'error'); }
  };
  root.querySelector('.render').addEventListener('click', run);
  context.refreshButton.addEventListener('click', run);
  return null;
}

