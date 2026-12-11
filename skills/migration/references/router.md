# Solid Router 0.x/1.x to 2

Source: "From Solid Router 0.x/1.x" at `https://docs.solidjs.com/migration/from-solid-router`. Router 2 (`@solidjs/router` 2.x) needs `solid-js` and `@solidjs/web` 2.0. It cannot wrap a 1.x app, and an app has one router instance. Do not mount a Router 2 instance inside an old `<Router>`. Upgrade the router in the same change as Solid. For the 2.0 rules after the move, use the `router-setup` and `router-data` skills.

## Create the router

The route tree moves out of JSX into a module-level `createRouter` call. The instance is the provider component.

```tsx
// 1.x
<Router root={RootLayout} rootPreload={loadSession}>
  <Route path="/" component={Home} />
  <Route path="/users/:id" component={User} />
  <Route path="*404" component={NotFound} />
</Router>

// 2.0: src/router.tsx
import { createRouter } from "@solidjs/router";

export const Router = createRouter({
  routes: [
    { path: "/", component: Home },
    { path: "/users/:id", component: User },
    { path: "*404", component: NotFound },
  ],
  preload: loadSession,
});

// src/index.tsx
render(() => <Router>{props => <RootLayout {...props} />}</Router>, root);
```

| 1.x | 2.0 |
| --- | --- |
| `<Route path component>` | a route object in `routes` |
| nested `<Route>` | a `children` array; the parent renders `props.children` |
| a layout `<Route>` with no path | a route object with no `path` |
| nested `<Routes>` | one tree; a lazy subtree is `children: () => import("./admin/routes")` |
| `root={Layout}` | the instance's function child: `<Router>{props => <Layout {...props} />}</Router>` |
| `rootPreload` | `createRouter({ preload })`; its result is `props.data` in the root child |
| `<HashRouter>` | `createRouter({ routes, history: hashHistory() })` |
| `<MemoryRouter>`, `createMemoryHistory()` | `createRouter({ routes, history: memoryHistory("/initial") })` |
| link preloading on hover and focus (default on) | off by default; `preloadLinks: intentPreload()` to keep it |
| `preload={false}` on `<Router>` | delete it |

Keep an index child with path `/` when a layout also has deeper children. Wrap a route array declared in another module with `defineRoutes` so its literal paths keep their types.

## Links and navigation

| 1.x | 2.0 |
| --- | --- |
| `<A href="/users/42">` | `<a href={Router.paths.users(42)}>` or a plain `href` string |
| `activeClass`, `inactiveClass` | CSS on `a[data-active]` (exact or descendant match) |
| `end` | CSS on `a[aria-current="page"]` (exact path and query) |
| `noScroll`, `replace`, `state`, `preload` props | lowercase anchor attributes: `noscroll`, `replace`, `state`, `preload` |
| pending link styling | `createRouter({ links: pendingLinks })`, then `a[data-pending]` |
| `<Navigate href="/login" />` | `useNavigate()("/login", { replace: true })` at setup, or `redirect` from a query or action |
| `useCurrentMatches` | `useRouteMatches` |
| custom link reading active state | `useLinkState` |

Under a `base`, a string that starts with `/` is now a full path. With `base: "/app"`, `navigate("/login")` and `href="/login"` went to `/app/login` in 1.x and go to `/login` in 2.0. The same holds for `useResolvedPath`, `useLinkState` and `redirect`. Use a `paths` node such as `Router.paths.login`, which includes the base.

## Params and search

- Path params are decoded now. `/item/%E7%8C%AB` gives `"猫"`. Remove `decodeURIComponent` on params, or the value is decoded twice. Encode by hand when building a URL, or use `paths`.
- `location.pathname` keeps its encoding.
- An untyped `useSearchParams()` behaves as before: strings or string arrays.
- A route `search` schema (sync Standard Schema) types and parses search values: `useSearchParams(Router.paths.search)`.

## Data

| 1.x | 2.0 |
| --- | --- |
| `cache(fn, "name")` | `query(fn, "name")` |
| `createAsync(() => getUser(id))` | `createMemo(() => getUser(id))` |
| `createAsyncStore(...)` | `createProjection(...)` or `createStore(fn, seed)` |
| `user()?.name` | `user().name`; the read suspends under `Loading` |
| `load` returning data the component read | `preload: ({ params }) => void getUser(params.id)`; the component reads the same query through a memo |
| `rootPreload` | factory `preload` |

`props.data` still holds what `preload` returns, captured once when the route matches. Do not pass a promise that depends on params through it. Keep query names and argument shapes stable: they form the cache key and the hydration key. `revalidate(getUser.key)` covers every argument set, `revalidate(getUser.keyFor("42"))` one.

Router navigations already ran in a transition in 1.x, so a route that kept its content during navigation still does.

## Mutations

| 1.x | 2.0 |
| --- | --- |
| `action(fn, "name")` from `@solidjs/router` | `formAction(fn, "name")` |
| `Action<Args, R>` | `FormAction<Args, R>` |
| `useAction(act)` | call the server function directly; wrap it in the core `action` from `solid-js` when it also writes optimistic state |
| `useSubmission(act).pending` | `aria-busy` on the form for styling, `act.onSubmit(...)` plus an optimistic store for the pending row |
| `useSubmission(act).error`, `.result` | `useSubmissions(act)`; `.onSettled(...)` to see every completion |
| `json(data, init)` | `respond(data, init)` from `@solidjs/web` |
| `redirect`, `reload` from `@solidjs/router` | from `@solidjs/web` |

The old router `action` and `Action` names still work as deprecated aliases with a dev warning. The core `action` from `solid-js` is a different primitive and keeps its name.

Behavior to check:

- A mounted router applies the response of every server function call, form or not: revalidate keys, redirects and single-flight data.
- Unless `singleFlight: false`, each `POST` server function call counts as a mutation. One with no revalidate keys revalidates every query on screen. Return `respond(value, { revalidate: "" })` from a `POST` that changes nothing.
- A submission record is kept only when the action returns a result or throws. `submissions.at(-1)` can be an old error after a later void success. Clear old records in `onSubmit` to show only the latest outcome.
- Keep `method="post"` and a stable name on server-rendered form actions.

## Server rendering

- Render the same module-level instance on the server and client.
- A request event supplies the URL. Pass `<Router url={request.url} />` only for renders without one, such as static generation or tests.
- Use `renderToStream` when a matched route crosses a lazy `children` boundary.
- Single-flight mutations: register `configureServerFunctionsServer({ collectFlightData: createFlightDataCollector(Router) })` in a server-only module set as `serverFunctions.serverSetup` in `@solidjs/vite-plugin`.

## File routes

```tsx
// 1.x with SolidStart
<Router root={App}>
  <FileRoutes />
</Router>

// 2.0
import { pageRoutes } from "virtual:file-routes";
import { createRouter } from "@solidjs/router";
import { fileRoutes } from "@solidjs/router/fs";

export const Router = createRouter({ routes: fileRoutes(pageRoutes) });
```

Each route module default-exports its component. Route options move to a named export: `export const route = defineFileRoute("/blog/:id", { matchFilters, preload })`. The `filesystem-routing` Vite plugin produces `pageRoutes`. Compare every generated path with the old one before moving the next route.

## Types

- Replace `const routes: RouteDefinition[] = [...]` with `defineRoutes([...])`. The annotation erases literal paths.
- `defineRoute({ path, preload, component })` types params in place.
- For a component in another module: `RouteComponent<typeof Router.paths.users>` or `RouteProps<...>`.
- `useParams(Router.paths.users)` narrows the keys.

## Checklist

- [ ] `solid-js`, `@solidjs/web` and `@solidjs/router` on compatible 2.x versions.
- [ ] One module-level `createRouter`; no JSX `<Route>`.
- [ ] `root` is the function child, `rootPreload` is factory `preload`.
- [ ] `preloadLinks: intentPreload()` if links should preload on intent.
- [ ] `<A>` replaced by `<a>`; active styling on state attributes; `links: pendingLinks` for `data-pending`.
- [ ] Leading-slash paths under a `base` checked.
- [ ] No `decodeURIComponent` on params.
- [ ] `<Navigate>` replaced, `useCurrentMatches` renamed.
- [ ] `cache` is `query`; `createAsync`, `createAsyncStore` and `useSubmission` gone.
- [ ] Router `action` is `formAction`; `useAction` calls replaced.
- [ ] `redirect`, `reload`, `respond` imported from `@solidjs/web`.
- [ ] `<FileRoutes />` replaced by `fileRoutes(pageRoutes)`.
