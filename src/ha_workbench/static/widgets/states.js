export async function mount(root, context) {
  root.innerHTML = `<div class="d-flex gap-2 mb-3"><input class="form-control form-control-sm state-filter" placeholder="Filter entity_id, state, device class…"><button class="btn btn-sm btn-outline-light load-states">Load</button></div><div class="state-summary text-secondary small mb-2">Connect and load states.</div><div class="table-responsive"><table class="table table-sm state-table"><tbody></tbody></table></div>`;
  const tbody = root.querySelector('tbody');
  const summary = root.querySelector('.state-summary');
  const filter = root.querySelector('.state-filter');
  let states = [];
  const render = () => {
    const term = filter.value.trim().toLowerCase();
    const visible = states.filter(item => JSON.stringify(item).toLowerCase().includes(term)).slice(0, 150);
    summary.textContent = `${visible.length} shown · ${states.length} total`;
    tbody.innerHTML = visible.map(item => {
      const [domain, name] = item.entity_id.split('.', 2);
      return `<tr title='${JSON.stringify(item.attributes || {}).replaceAll("'", '&#39;')}'><td><span class="state-domain">${domain}</span>.${name}</td><td class="text-end">${String(item.state)}</td></tr>`;
    }).join('');
  };
  const load = async () => {
    summary.textContent = 'Loading…';
    try { states = (await context.api.states()).states || []; render(); } catch (error) { summary.textContent = error.message; }
  };
  root.querySelector('.load-states').addEventListener('click', load);
  context.refreshButton.addEventListener('click', load);
  filter.addEventListener('input', render);
  return null;
}

