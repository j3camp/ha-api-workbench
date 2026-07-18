export async function mount(root, context) {
  root.innerHTML = `<div class="input-group input-group-sm mb-2"><input class="form-control entity" placeholder="sensor.power"><button class="btn btn-outline-light clear">Clear</button></div><div style="height:calc(100% - 42px);min-height:190px"><canvas></canvas></div>`;
  const entityInput = root.querySelector('.entity');
  const chart = new Chart(root.querySelector('canvas'), { type: 'line', data: { labels: [], datasets: [{ label: 'State', data: [], borderColor: '#4cf0b5', backgroundColor: 'rgba(76,240,181,.12)', fill: true, tension: .28, pointRadius: 2 }] }, options: { responsive: true, maintainAspectRatio: false, animation: false, scales: { x: { ticks: { color: '#78928d' }, grid: { color: 'rgba(255,255,255,.04)' } }, y: { ticks: { color: '#78928d' }, grid: { color: 'rgba(255,255,255,.06)' } } }, plugins: { legend: { labels: { color: '#c7d8d4' } } } } });
  const listener = event => {
    const e = event.detail?.event;
    if (event.detail?.type !== 'event' || e?.event_type !== 'state_changed' || e.data?.entity_id !== entityInput.value.trim()) return;
    const value = Number(e.data?.new_state?.state);
    if (!Number.isFinite(value)) return;
    chart.data.labels.push(new Date(e.time_fired).toLocaleTimeString()); chart.data.datasets[0].data.push(value);
    if (chart.data.labels.length > 60) { chart.data.labels.shift(); chart.data.datasets[0].data.shift(); }
    chart.data.datasets[0].label = e.data.entity_id; chart.update();
  };
  document.addEventListener('ha:event', listener);
  root.querySelector('.clear').addEventListener('click', () => { chart.data.labels = []; chart.data.datasets[0].data = []; chart.update(); });
  return () => { document.removeEventListener('ha:event', listener); chart.destroy(); };
}

