const gridRoot = document.getElementById('dashboardGrid');
const palette = document.getElementById('widgetPalette');
const widgetLibrary = document.getElementById('widgetLibrary');
const empty = document.getElementById('dashboardEmpty');
const storageKey = 'ha-workbench-layout-v1';
const moduleCache = new Map();
let manifest;
let instanceCounter = 0;

const grid = GridStack.init({
  column: 12,
  cellHeight: 72,
  margin: 5,
  float: true,
  animate: true,
  resizable: { handles: 'all' },
}, gridRoot);

async function widgetModule(definition) {
  if (!moduleCache.has(definition.id)) moduleCache.set(definition.id, import(definition.module_url));
  return moduleCache.get(definition.id);
}

function widgetShell(definition, instanceId) {
  const item = document.createElement('div');
  item.dataset.widget = definition.id;
  item.dataset.instance = instanceId;
  item.innerHTML = `
    <div class="grid-stack-item-content">
      <section class="widget-shell">
        <header class="widget-header grid-stack-item-content-header">
          <div class="widget-title"><i data-lucide="${definition.icon}"></i><h2>${definition.name}</h2></div>
          <div class="widget-actions">
            <button class="widget-refresh" title="Refresh"><i data-lucide="refresh-cw"></i></button>
            <button class="widget-remove" title="Remove"><i data-lucide="x"></i></button>
          </div>
        </header>
        <div class="widget-body"><div class="text-secondary small">Loading module…</div></div>
      </section>
    </div>`;
  return item;
}

async function addWidget(definition, position = {}) {
  const instanceId = `${definition.id}-${Date.now()}-${++instanceCounter}`;
  const item = widgetShell(definition, instanceId);
  gridRoot.appendChild(item);
  grid.makeWidget(item, {
    x: position.x,
    y: position.y,
    w: position.w || definition.default_width,
    h: position.h || definition.default_height,
    autoPosition: position.x == null,
  });
  const body = item.querySelector('.widget-body');
  try {
    const module = await widgetModule(definition);
    const context = {
      id: instanceId,
      definition,
      api: window.HAWorkbench,
      refreshButton: item.querySelector('.widget-refresh'),
      item,
    };
    const cleanup = await module.mount(body, context);
    item._widgetCleanup = cleanup;
  } catch (error) {
    body.innerHTML = `<div class="alert alert-danger">Widget failed: ${error.message}</div>`;
  }
  item.querySelector('.widget-remove').addEventListener('click', () => {
    if (typeof item._widgetCleanup === 'function') item._widgetCleanup();
    grid.removeWidget(item);
    saveLayout();
    updateEmpty();
  });
  if (window.lucide) lucide.createIcons({ nodes: [item] });
  updateEmpty();
  return item;
}

function saveLayout() {
  const layout = grid.getGridItems().map(item => {
    const node = item.gridstackNode;
    return {
      widget: item.dataset.widget,
      x: node.x, y: node.y, w: node.w, h: node.h,
    };
  });
  localStorage.setItem(storageKey, JSON.stringify(layout));
}

function updateEmpty() {
  empty.classList.toggle('d-none', grid.getGridItems().length > 0);
}

function renderPalette() {
  palette.innerHTML = manifest.widgets.map(widget => `
    <article class="widget-palette-card">
      <div class="icon"><i data-lucide="${widget.icon}"></i></div>
      <div><h3>${widget.name}</h3><p>${widget.description}</p></div>
      <button class="btn btn-sm btn-outline-light add-widget" data-widget="${widget.id}" aria-label="Add ${widget.name}" title="Add ${widget.name}"><i data-lucide="plus"></i></button>
    </article>`).join('');
  palette.querySelectorAll('.add-widget').forEach(button => button.addEventListener('click', async () => {
    const definition = manifest.widgets.find(widget => widget.id === button.dataset.widget);
    await addWidget(definition);
    saveLayout();
    bootstrap.Offcanvas.getOrCreateInstance(widgetLibrary).hide();
  }));
  if (window.lucide) lucide.createIcons({ nodes: [palette] });
}

async function loadLayout(layout) {
  grid.removeAll();
  for (const position of layout) {
    const definition = manifest.widgets.find(widget => widget.id === position.widget);
    if (definition) await addWidget(definition, position);
  }
  saveLayout();
}

grid.on('change', saveLayout);
document.getElementById('resetLayoutBtn').addEventListener('click', () => loadLayout(manifest.default_layout));

manifest = await HAWorkbench.fetchJSON('/api/widgets');
renderPalette();
let saved;
try { saved = JSON.parse(localStorage.getItem(storageKey)); } catch (_) { saved = null; }
await loadLayout(Array.isArray(saved) && saved.length ? saved : manifest.default_layout);
