const htmlArea = document.getElementById('htmlEditor');
const cssArea = document.getElementById('cssEditor');
const jsArea = document.getElementById('jsEditor');
const preview = document.getElementById('widgetPreview');
const consoleEl = document.getElementById('bridgeConsole');
const storageKey = 'ha-workbench-playground-v1';

const example = {
  html: `<main class="card">
  <div class="eyebrow">LIVE HOME ASSISTANT</div>
  <h1>Entity counter</h1>
  <p id="status">Ready to query your instance.</p>
  <button id="load">Load states</button>
  <section id="result"></section>
</main>`,
  css: `:root { font-family: Inter, system-ui, sans-serif; color: #eaf7f3; background: #071011; }
body { margin: 0; padding: 24px; }
.card { padding: 24px; border: 1px solid #28443f; border-radius: 16px; background: #10201f; }
.eyebrow { color: #4cf0b5; font-size: 11px; font-weight: 800; letter-spacing: .16em; }
h1 { margin: 8px 0; }
button { border: 0; border-radius: 9px; padding: 10px 14px; background: #4cf0b5; font-weight: 800; cursor: pointer; }
#result { margin-top: 18px; font-size: 42px; font-weight: 800; }`,
  js: `document.getElementById('load').addEventListener('click', async () => {
  const status = document.getElementById('status');
  status.textContent = 'Loading…';
  try {
    const data = await ha.rest('GET', '/api/states');
    const states = data.body || [];
    document.getElementById('result').textContent = states.length + ' entities';
    status.textContent = 'Response received from Home Assistant.';
  } catch (error) {
    status.textContent = error.message;
  }
});`,
};

function editor(textarea, mode) {
  return CodeMirror.fromTextArea(textarea, { mode, theme: 'material-darker', lineNumbers: true, tabSize: 2, lineWrapping: true });
}
const editors = {
  html: editor(htmlArea, 'xml'),
  css: editor(cssArea, 'css'),
  js: editor(jsArea, 'javascript'),
};

function loadCode(code) {
  Object.entries(editors).forEach(([key, cm]) => cm.setValue(code[key] || ''));
}

function currentCode() {
  return Object.fromEntries(Object.entries(editors).map(([key, cm]) => [key, cm.getValue()]));
}

function bridgeScript() {
  return `<script>
  const pending = new Map(); let nextId = 1;
  window.ha = {
    request(transport, payload) {
      return new Promise((resolve, reject) => {
        const requestId = String(nextId++); pending.set(requestId, { resolve, reject });
        parent.postMessage({ type: 'ha-workbench-request', requestId, transport, payload }, '*');
      });
    },
    rest(method, path, body = null, confirm = false) { return this.request('rest', { method, path, body, confirm }); },
    ws(command, confirm = false) { return this.request('ws', { command, confirm }); },
  };
  addEventListener('message', event => {
    const message = event.data || {}; if (message.type !== 'ha-workbench-response') return;
    const task = pending.get(message.requestId); if (!task) return; pending.delete(message.requestId);
    message.ok ? task.resolve(message.data) : task.reject(new Error(message.error || 'Bridge request failed'));
  });
  <\/script>`;
}

function run() {
  const code = currentCode();
  localStorage.setItem(storageKey, JSON.stringify(code));
  preview.srcdoc = `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><style>${code.css}</style></head><body>${code.html}${bridgeScript()}<script>${code.js}<\/script></body></html>`;
  consoleEl.textContent = 'Preview started. Waiting for bridge requests…';
}

window.addEventListener('message', async event => {
  if (event.source !== preview.contentWindow) return;
  const message = event.data || {};
  if (message.type !== 'ha-workbench-request') return;
  consoleEl.textContent = `${message.transport.toUpperCase()} ${JSON.stringify(message.payload, null, 2)}`;
  try {
    const p = message.payload || {};
    const data = message.transport === 'rest'
      ? await HAWorkbench.rest(p.method, p.path, p.body, !!p.confirm)
      : await HAWorkbench.ws(p.command, !!p.confirm);
    preview.contentWindow.postMessage({ type: 'ha-workbench-response', requestId: message.requestId, ok: true, data }, '*');
    consoleEl.textContent += '\n\n✓ Response delivered.';
  } catch (error) {
    preview.contentWindow.postMessage({ type: 'ha-workbench-response', requestId: message.requestId, ok: false, error: error.message }, '*');
    consoleEl.textContent += `\n\n✕ ${error.message}`;
  }
});

document.getElementById('loadExampleBtn').addEventListener('click', () => { loadCode(example); run(); });
document.getElementById('runPlaygroundBtn').addEventListener('click', run);
let saved;
try { saved = JSON.parse(localStorage.getItem(storageKey)); } catch (_) { saved = null; }
loadCode(saved || example);
run();

