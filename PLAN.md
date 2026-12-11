# Plan

Planned skills and the rules each one holds. Solid 2.0 only, except the `migration` skill, which is the one place for 1.x names and upgrade steps. All twenty-one skills below are written. Debugging reactivity is left to the skills Solid ships in `solid-js`, `@solidjs/web` and `@solidjs/diagnostics`, which the skills point to.

## derived-state

- Do not write signals or stores from an effect function. A write there starts a second pass, so readers of the copy lag one flush (`EFFECT_RELAY_TEAR`, `EFFECT_WRITES_OWN_SOURCE`).
- Avoid `createEffect` and its variants (`createRenderEffect`, `createTrackedEffect`, `createReaction`). Use instead:
  - a plain function or `createMemo` for computed values,
  - an async memo or `createStore(fn)` for fetched data,
  - `createSignal(fn)` or `createStore(fn, seed)` for an editable copy that resets with its source,
  - the event handler or an `action` for work an interaction causes,
  - `onSettled` for one-time setup after render.
- `createEffect` stays for driving systems Solid does not own (widgets, subscriptions, browser APIs). Read every input in the compute function.
- Declare the effect function at module level when possible, so it sees only what the compute function tracked and returned.
- A callback the effect registers (`ResizeObserver`, socket listener) may write a signal: it records a new outside input.

## reactivity

- Read every input before the first `await` or `yield`.
- Avoid waterfalls: start requests from inputs known up front.
- Abort a superseded run's request with `onCleanup` before the first `await`.
- Never cache a promise created inside a computation.
- Stop propagation with a memo. Pick signal, store or projection by shape.
- `isPending`, `latest` and `Loading on` instead of loading flags. `onFlush` for independent writes.
- Tentative mutation state in `createOptimistic` inside an `action`.
- Custom primitives take and return accessors.

## async-boundaries

- Assume every memo, plain function and prop derived from one can suspend, even when it is sync today.
- A component that declares an async value wraps its whole returned JSX in `Errored` and `Loading`, at the top of the tree below the declaration. An async read without a boundary defers the root mount (`ASYNC_OUTSIDE_LOADING_BOUNDARY`); an error without one halts reactivity (`REACTIVITY_HALTED`).
- Tighter boundaries lower down are allowed for better fallbacks. They add to the top one.

## streaming

- Layout outside the boundaries, one `Loading` per slow region, `Reveal` to order them.
- Async generator server functions for values that add up, `liveQuery` for values that replace.
- `createProjection(async function* ...)` to collect chunks, `seedLoadingValue` against fallback flashes.
- Finished blocks in a keyed `For`, only the trailing block re-renders. Sanitize model HTML.
- Forward `request.signal` upstream for single-consumer streams. Durable jobs run server-side with a live source and a Stop action.
- Catch the abort so Stop does not reach `Errored`.

## app-setup

- Full-stack apps use `@solidjs/vite-plugin` with `start`, `@solidjs/router` (generated file routes from `filesystem-routing` for many routes), and Nitro (`nitro/vite`) with the host preset for Vercel and Cloudflare.
- Pick the shape by what the app needs (see poketerra, compostate/website, solid-labels/website, teks):
  - server work: `ssr: true`, `serverFunctions`, Nitro;
  - no server work, routes known at build time: `ssr: true`, `start.renderMode: 'async'`, `vite build` then a prerender script calling `handleRequest` per page into `dist/client`; static host, no Nitro;
  - no server work, app-like: `start: true` client mode, prerendered shell.
- Typed env through `env.ts` and `virtual:solid-env/server` / `virtual:solid-env/client`. Server validators are sync.
- Modules with secrets, database or auth import `server-only`. Add `/// <reference types="@solidjs/vite-plugin/boundary-modules" />`.
- `renderMode: 'async'` for prerendered pages and crawler-facing output.
- Use the seams (`start.middleware`, `serverRenderSetup`, `serverSetup`, `clientSetup`) before authoring entry files.
- Cloudflare: `serverFunctions.devMiddleware: false` so dev sees workerd bindings.
- `@solidjs/start-devtools` as a dev dependency. Ask the user for its copied report when runtime evidence is needed.
- Keep `productionErrorBoundary` on unless an error middleware owns errors.

## server-functions

- Validate every argument of a `"use server"` function first, before auth or side effects, with a Standard Schema library in a `server-only` module. Bound every string, number and list. Arguments arrive through seroval, so check decoded values (`Date`, `Map`, `Set`).
- Validation checks shape. Authorization stays a separate check.
- `serverFunctions.serverSetup` registers the router's single-flight collector before the first dispatch.
- CSRF is same-origin by default. Add trusted origins with `configureServerFunctionsServer({ csrf: { origin } })`; never disable it.
- `serverFunctions: { components: true }` (experimental) lets a server function return a component.

## router-setup

- Always use file routes (`filesystem-routing` with `@solidjs/router/fs`), typed with `defineFileRoute` and `types: true`.
- One router at module level. Components use hooks and import the instance only for `paths` or `match`.
- Plain `<a>` with `paths`. Link state styled through `aria-current` and `data-active`.
- Typed search params through a `search` schema.
- Preload strategy chosen per route: intent, viewport, eager, or `preload="false"`.
- API routes through `httpMethods` and `createAPIHandler` for callers outside the app.

## router-data

- Every read is a `query` with a key, read with `createMemo` or `createProjection`.
- Route `preload` calls the page's queries.
- `liveQuery` for server-pushed state.
- Every POST server function is a mutation. Name revalidation keys with `respond`, and mark non-mutating POSTs with `revalidate: ''`.
- `formAction` for forms with `.with(...)`. Direct calls or `action` from `solid-js` outside forms. No `useAction`.
- `createOptimisticStore` with `.onSubmit` for optimistic UI. `useSubmissions` for settled results only.
- `createFlightDataCollector(Router)` registered in `serverFunctions.serverSetup`.

## components-jsx

- `lazy` (`solid-js`) for components not shown on first render: dialogs, closed tabs, false `Show`/`Match` branches, routes. Inside a `Loading`. `.preload()` on intent. Default export or `{ export: "Name" }`.
- `clientOnly` (`@solidjs/web`) for components using browser-only libraries. Size-matched `fallback`. `{ lazy: true }` for rarely opened ones. Never import a browser-only library from a server-rendered module.
- `class={styles.x}` directly so CSS module classes inline.
- Relative asset URLs in `src`/`href` so they bundle and follow `base`.
- Compare against `compiler: 'babel'` when native output looks wrong.

## images

- `@solidjs/image` for every raster image: `?image` for local files, `image:` with `transformURL` for CDN images.
- `alt` always, one `eager` image per page, `sizes` for narrow images, `errorFallback` for images that can fail.
- A `fallback` must call its `onLoad` argument after mounting.
- `?image-url` for single files (CSS backgrounds, canvas, static `og:image`).

## og-images

- `@solidjs/ogp` only for apps with a runtime server. Static sites use a static image.
- `ogp()` before `solid()`. Absolute `origin` from typed env. 1200 by 630 through an inline `imageOptions` literal.
- Small JSON-safe arguments, no secrets, synchronous content, flexbox layout.

## solid-library

- JSX source under a `solid` export condition before `import`, built with `tsc` (`jsx: "preserve"`, `jsxImportSource: "@solidjs/web"`), CSS copied. `solid-js` and `@solidjs/web` as peers. Each subpath export has its own `solid` entry.

## community-primitives

- A `@solid-primitives/*` package before a hand-written effect for a browser API. `latest` tag only; never `fetch` or `resource`, which peer on Solid 1.x.
- Signatures from the installed `dist/*.d.ts`, since some READMEs still show removed APIs.
- `make*` for fixed inputs, `create*` for reactive ones, `use*` for shared singletons.
- Element targets as `() => el` from a `let el` ref, never a signal written in the ref.
- Server fallbacks that match the most common client value. `makePersisted` with `name`, `hydrated: true` under SSR, and `dispose` in `onCleanup`.
- Core Solid and the router first: async memos, `query`, `liveQuery`, `createStore`, the `auth` skill for sessions.

## testing

- vitest with `environment: 'jsdom'` set explicitly. Tests compile for the client.
- Server tests in a separate project with `environment: 'node'`.

## ssr-safe-state

- App state created in a provider and shared with context, never at module scope (one object for every request on the server).
- Per-request identity on `getRequestEvent().locals`. Constants are fine at module level.

## hydration-safe-code

- Browser APIs in effect functions or `onSettled`. Per-run values computed on the server or read after hydration. `createUniqueId` for ids.
- No markup the browser rewrites. How to read hydration warnings.

## auth

- Identity read from `locals` in every server function, never from an argument.
- Middleware authenticates once and redirects sections. A pathless layout route guards client navigation.
- Signed cookie sessions storing an id. Sign in and out as form actions. `next` validated on the server.

## forms

- `formAction` posting to a validated server function. Expected errors as values per field, failures thrown.
- `aria-busy` for pending, `createOptimisticStore` for optimistic display, live validation as a memo.
- Draft signal on input, commit on change. `createStore(fn, seed)` for edit screens.

## typescript

- `jsxImportSource: "@solidjs/web"`, ambient references, generated env and route types in `include`.
- Async memo accessors have the resolved type. `RouteProps<typeof route>` instead of hand-written params.

## observability

- `observe: true` builds, `configureClientErrors` in `clientSetup`, `configureServerErrors` in `serverSetup`.
- Records through `OBSERVE?.records.subscribe`, explicit `values` redaction, never return error details to the client.

## migration

- The only skill with 1.x content. Other skills stay 2.0 only and point here.
- A "Skills per step" table names the skills to load before each step. Converted code follows them, scoped to what the step touches. Review against them is part of done.
- Inventory first: baselines, `scripts/scan.py` (findings by phase, `fix` or `check`, exit 1 while a `fix` remains), Solid 2 releases of every dependency.
- SolidStart is not upgraded in place: a new start-mode app that code moves into.
- Order: dependencies as one set, then imports, reactivity, stores, async, JSX, router and meta. Then dev-mode tests, then fetches one at a time.
- Per-fetch decision for reload behavior: default hold with `isPending`, `latest` on the control, or `Loading on`.
- List of behavior changes that compile but break. No `batch` to `flush` swaps, no `untrack` to silence warnings, no shims that recreate 1.x APIs.
