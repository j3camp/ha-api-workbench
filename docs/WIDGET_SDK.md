# Widget SDK

## Registered dashboard widgets

A dashboard widget has two parts:

1. A `WidgetDefinition` entry in `src/ha_workbench/widgets.py`.
2. An ES module in `src/ha_workbench/static/widgets/`.

Required ES module export:

```js
export async function mount(root, context) {
  // Render into root.
  // Return an optional cleanup callback.
}
```

## Context

```text
context.id             unique widget instance ID
context.definition     server manifest entry
context.api            HAWorkbench browser API
context.refreshButton  header refresh button
context.item           GridStack item element
```

## Browser API

```js
await context.api.status();
await context.api.connect({ base_url, token, verify_ssl: true });
await context.api.disconnect();
await context.api.states();
await context.api.rest(method, path, body, confirm, params);
await context.api.ws(command, confirm);
await context.api.subscribe(eventType);
```

Listen for live messages:

```js
const listener = event => console.log(event.detail);
document.addEventListener('ha:event', listener);

return () => document.removeEventListener('ha:event', listener);
```

Connection status is delivered through `ha:status`.

## Playground bridge

Playground code runs in a sandboxed iframe and receives a smaller API:

```js
await ha.rest('GET', '/api/config');
await ha.ws({ type: 'get_states' });
```

Writes require an explicit final `true` argument. The iframe never receives the HA access token or the Workbench session cookie.

## Design guidance

- Treat all HA state as untrusted display data; use `textContent` when possible.
- Provide cleanup for DOM listeners, timers, and Chart.js instances.
- Avoid polling when a `state_changed` event can update the UI.
- Do not embed access tokens in widget configuration.
- Label actions that can affect real devices and require deliberate confirmation.

