---
name: observability
description: Monitor a Solid 2.0 app in production. Build with observe true for production speed with the diagnostics and attribution channels kept, report errors with configureClientErrors and configureServerErrors, wire an error monitor or OpenTelemetry through start.clientSetup and start.serverSetup, subscribe to OBSERVE.records for boundary waits, server function calls and interactions, redact values, and read dev timelines in the Chrome Performance panel with performanceTracks. Use this skill whenever adding error reporting, tracing, monitoring, Sentry, OpenTelemetry, performance measurement or profiling to a Solid 2.0 app, even if the user does not mention observability.
---

# Observability

Production monitoring uses hooks and channels the runtime already has. Do not wrap components or patch the runtime. Measure first (see "Measure") and only then change code.

## Builds

| Build | Condition | Keeps |
| --- | --- | --- |
| prod | default | The runtime and the two error hooks. |
| observe | `observe` | prod, plus `OBSERVE` (records, diagnostics, attribution, trace). No console output. |
| dev | `development` | observe, plus checks and console reports. |

Errors report on every build. Records, traces and attribution need the observe build.

```ts
// vite.config.ts
solid({
  ssr: true,
  observe: true,
  start: { serverSetup: './src/server-setup.ts', clientSetup: './src/client-setup.ts' },
});
```

- **`observe: true`** adds the `observe` export condition to every environment and turns on `sourceNames`. Labels like `<Checkout>` survive minification. Source locations stay off unless you set `solid: { sourceNames: { locations: true } }`.
- **Under `vite dev`** the dev build wins, so `observe` changes nothing there.
- **`OBSERVE` is `undefined`** when the prod build resolved. Always write `OBSERVE?.`.
- **Keep `productionErrorBoundary` on** (default). It sends a generic 500 and never leaks error details. Disable it only when your error middleware owns errors.

## Wire the setup modules

- **`start.serverSetup`** runs before any other server module loads. Put the server SDK `init()` and `configureServerErrors` there, so the SDK can patch modules before they load.
- **`start.clientSetup`** runs before hydration. Put the browser SDK `init()`, `configureClientErrors` and record subscriptions there.
- Both may use top-level `await`. Import `OBSERVE`, `configureClientErrors` and `attribution` from `solid-js`. Import `configureServerErrors` and `getTraceContext` from `@solidjs/web`. Never import `@solidjs/signals`.

```ts
// src/client-setup.ts
import { configureClientErrors } from 'solid-js';

configureClientErrors({
  onError(error, { ownerPath, boundaryPath }) {
    report(error, { thrownIn: ownerPath?.join(' > '), caughtBy: boundaryPath?.join(' > ') });
  },
});
```

```ts
// src/server-setup.ts
import { configureServerErrors } from '@solidjs/web';

configureServerErrors({
  onError(error, { kind, handling, ownerPath, boundaryPath, functionId }) {
    const ref = report(error, { kind, handling, functionId, ownerPath, boundaryPath });
    return new Error(`Something went wrong (ref ${ref})`);
  },
});
```

- **Capture exceptions from these two hooks only.** They fire once per error object. Records carry the same error beside a failed call, so capturing there reports it twice. Set a span status from records instead.
- **The server hook's return value goes to the client.** Return a reference or nothing. Never return the error, its message or its stack.
- **Paths** are `undefined` on the prod build. Owner names need observe or dev.
- **Request failures from middleware** reach the server hook only through `reportRequestFailure(error, event)` from `@solidjs/web`.

## Records

`OBSERVE?.records.subscribe(type, listener, options?)` returns an unsubscribe function. Keep it and drop it on re-init.

| Type | Platform | One record per |
| --- | --- | --- |
| `render` | server | `renderToString` or `renderToStream` render. |
| `boundary` | server | `Loading` boundary that waited. |
| `invocation` | server | Server function execution. |
| `request`, `call` | client | Server function request sent, and call settled. |
| `frame` | both | Frame stream produced or applied. |
| `recovery` | client | `Loading` boundary the client re-rendered after the server gave up. |

- **Records are plain data.** Live objects (request, error as thrown) come in the second listener argument. Never send those.
- **Listeners run synchronously inside the runtime.** Never write a signal in one. Start SDK spans in `queueMicrotask`, with `startTime = (performance.timeOrigin + at) / 1000`.
- **A client `call` and the server `invocation` it caused share an `id`.**
- **Request and response bodies** are taken only with `{ bodies: true }`. Leave it off for exporters.
- **Interactions, holds, navigations and reruns** need `attribution.enable({ values: 'none' })` from `solid-js/attribution`. It returns a release function. Reruns are only built while a `rerun` listener exists, and cost memory, so fold them per interaction.
- **Trace propagation** needs no middleware. Install `OBSERVE?.server.trace.provide(request => ...)` in `serverSetup` to supply your SDK's ids. Forward `getTraceContext()?.entries` as headers from a server function to other services.
- **Findings as issues**: `OBSERVE?.diagnostics.subscribe(listener)`. Fingerprint by `code` and `ownerPath`.
- **A tool that renders inside the app** calls `OBSERVE?.exclude(getOwner()!)` at its root, so its own effects are not reported.

## Redact

- **Set `values` explicitly** on `attribution.enable` for any exporter. `"none"` drops value previews and element text. `"labels"` keeps button and link text. `"full"` is the dev default.
- **The least permissive `values` wins** when several tools hold the engine.
- **Outside `values`**: `to`, `from` and `params` on navigations, and `data.error` on server findings. Scrub them like any URL or exception before export.

## Measure

- **Record a profile before changing code.** Use the production build for timings and the dev build to learn which scope ran and why. Load the official `agent-loops` skill from `@solidjs/diagnostics` for capture and rerun budgets.
- **`performanceTracks`** is a dev-serve option, on by default. Open Chrome's Performance panel, record, interact, and read the `Solid` track group (`Interactions`, `Propagation`, `Effects`, `Memos`, `Async`, `Holds`, `Navigations`, `Server`). It is off in `vite build`, preview and Vitest. Pass `{ minMs, rich, attribution }` to tune it, or `false` to turn it off.
- **Production tracks** need an explicit `enablePerformanceTracks()` from `@solidjs/web/performance-tracks` on an observe build.
- **Name scopes** with `createMemo(fn, { name })` so tracks do not say `computed`.
- **`diagnostics`** (dev-serve only) turns on when `@solidjs/diagnostics` is a dependency. Do not set it for production.

## Related

- `app-setup` covers `start` modes and the `serverSetup` and `clientSetup` seams.
- `server-functions` covers what a server function trusts from the request.
- `async-boundaries` covers the `Errored` and `Loading` boundaries these hooks report on.
- `testing` covers asserting on reruns with `@solidjs/diagnostics`.
