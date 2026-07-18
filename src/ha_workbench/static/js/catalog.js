const list = document.getElementById('catalogList');
const search = document.getElementById('catalogSearch');
const transportButtons = [...document.querySelectorAll('[data-transport]')];
const runnerTitle = document.getElementById('runnerTitle');
const runnerRisk = document.getElementById('runnerRisk');
const method = document.getElementById('runnerMethod');
const path = document.getElementById('runnerPath');
const body = document.getElementById('runnerBody');
const confirm = document.getElementById('runnerConfirm');
const confirmWrap = document.getElementById('confirmWrap');
const response = document.getElementById('runnerResponse');
const responseMeta = document.getElementById('responseMeta');
let catalog = await HAWorkbench.fetchJSON('/api/catalog');
let transport = 'rest';
let selected = null;

function entries() { return transport === 'rest' ? catalog.rest : catalog.websocket; }
function riskFor(entry) { return entry.risk || 'read'; }

function render() {
  const term = search.value.trim().toLowerCase();
  const filtered = entries().filter(entry => JSON.stringify(entry).toLowerCase().includes(term));
  list.innerHTML = filtered.map(entry => `
    <button class="catalog-card ${selected?.id === entry.id ? 'active' : ''}" data-id="${entry.id}">
      <div class="catalog-card-head">
        <span class="method-badge">${transport === 'rest' ? entry.method : 'WS'}</span>
        <h3>${entry.title}</h3>
        <span class="risk-badge ${riskFor(entry)} ms-auto">${riskFor(entry).toUpperCase()}</span>
      </div>
      <code>${transport === 'rest' ? entry.path : entry.type}</code>
      <p>${entry.description}</p>
    </button>`).join('') || '<div class="empty-state"><p>No matching APIs.</p></div>';
  list.querySelectorAll('.catalog-card').forEach(card => card.addEventListener('click', () => select(entries().find(item => item.id === card.dataset.id))));
}

function select(entry) {
  selected = entry;
  runnerTitle.textContent = entry.title;
  runnerRisk.className = `risk-badge ${riskFor(entry)}`;
  runnerRisk.textContent = riskFor(entry).toUpperCase();
  confirmWrap.classList.toggle('d-none', riskFor(entry) === 'read');
  confirm.checked = false;
  if (transport === 'rest') {
    document.getElementById('restRunner').classList.remove('d-none');
    document.getElementById('wsRunner').classList.add('d-none');
    method.value = entry.method;
    path.value = entry.path;
    body.value = HAWorkbench.formatJSON(entry.body || {});
  } else {
    document.getElementById('restRunner').classList.add('d-none');
    document.getElementById('wsRunner').classList.remove('d-none');
    body.value = HAWorkbench.formatJSON(entry.payload || {});
  }
  render();
}

async function run() {
  response.textContent = 'Running…';
  responseMeta.textContent = 'Pending';
  const started = performance.now();
  try {
    const payload = body.value.trim() ? JSON.parse(body.value) : {};
    const result = transport === 'rest'
      ? await HAWorkbench.rest(method.value, path.value, payload, confirm.checked)
      : await HAWorkbench.ws(payload, confirm.checked);
    response.textContent = HAWorkbench.formatJSON(result);
    responseMeta.textContent = `OK · ${Math.round(performance.now() - started)} ms`;
  } catch (error) {
    response.textContent = error.message;
    responseMeta.textContent = `ERROR · ${Math.round(performance.now() - started)} ms`;
    HAWorkbench.toast(error.message, 'error');
  }
}

transportButtons.forEach(button => button.addEventListener('click', () => {
  transportButtons.forEach(item => item.classList.toggle('active', item === button));
  transport = button.dataset.transport;
  selected = null;
  render();
  select(entries()[0]);
}));
search.addEventListener('input', render);
document.getElementById('runRequestBtn').addEventListener('click', run);
select(entries()[0]);

