export async function mount(root, context) {
  root.innerHTML = `<div class="input-group input-group-sm mb-3"><input class="form-control event-type" value="state_changed" placeholder="event_type (blank = all)"><button class="btn btn-outline-light subscribe">Subscribe</button></div><div class="event-list"><div class="text-secondary small">state_changed is subscribed automatically after connection.</div></div>`;
  const eventList = root.querySelector('.event-list');
  const events = [];
  const listener = event => {
    const message = event.detail || {};
    if (message.type !== 'event') return;
    events.unshift(message);
    events.splice(40);
    eventList.innerHTML = events.map(item => {
      const type = item.event?.event_type || 'event';
      const entity = item.event?.data?.entity_id || '';
      const time = item.event?.time_fired ? new Date(item.event.time_fired).toLocaleTimeString() : '';
      return `<div class="event-row"><span class="event-time">${time}</span><strong>${type}</strong><div class="text-secondary text-truncate">${entity || JSON.stringify(item.event?.data || {})}</div></div>`;
    }).join('');
  };
  document.addEventListener('ha:event', listener);
  root.querySelector('.subscribe').addEventListener('click', async () => {
    try { await context.api.subscribe(root.querySelector('.event-type').value.trim()); context.api.toast('Event subscription created.', 'success'); }
    catch (error) { context.api.toast(error.message, 'error'); }
  });
  return () => document.removeEventListener('ha:event', listener);
}

