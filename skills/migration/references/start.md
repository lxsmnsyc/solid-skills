# SolidStart to start mode

Source: "From SolidStart" at `https://docs.solidjs.com/migration/from-solid-start`.

SolidStart 1 and released SolidStart 2 both run on Solid 1. Neither supports Solid 2. Do not install Solid 2 into a SolidStart app, and do not move to released SolidStart 2 as a step on the way.

Create a separate Solid 2 app that uses `@solidjs/vite-plugin` start mode, then move code into it one route or server feature at a time. Keep the old app running and compare each slice in both. Start mode is a serving mode of the Vite plugin, not SolidStart, and it does not provide the SolidStart runtime. Use the `app-setup` skill for the target's config.

Order inside each moved slice:

1. Core APIs with [core.md](core.md).
2. Routes and router APIs with [router.md](router.md).
3. Head tags with [tooling.md](tooling.md#solid-meta).
4. Entries, server functions, middleware, sessions and deployment with this file.

## Record the source

Before changing files, write down:

**SolidStart 1** (Vinxi, `app.config.ts`):

- `ssr`, `appRoot`, the route directory, middleware path, route prerendering and every `server` option in `app.config.ts`. Treat the file as a checklist. Do not copy its config object.
- Aliases the framework supplied, such as `~/`.
- Custom code in `entry-client.*`, `entry-server.*` and `app.*`.
- Every import from `@solidjs/start`, `vinxi`, `nitropack`, and Nitro or H3 modules.
- API routes, server functions, session calls, middleware hooks, deployment presets.
- Passing dev server and production deployment tests as a baseline.

**Released SolidStart 2** (`solidStart()` in `vite.config.ts`):

- Every `solidStart()` option: `middleware`, `serialization`, `devOverlay`, route locations, rendering mode.
- The Nitro, Netlify, Cloudflare or other deployment plugin config.
- Custom code in `src/app.*`, `src/entry-client.*`, `src/entry-server.*`.
- Imports from `@solidjs/start/config`, `/client`, `/server`, `/http`, `/middleware`.
- API routes, H3 middleware, session helpers, request-event locals, server functions.
- Passing dev, build, preview and deployment tests as a baseline.

Do not swap `solidStart()` for `solid()` in the existing app. The runtime contracts differ.

## What to copy and what to rewrite

Copy after checking imports:

- `public/`, CSS, images, fonts.
- Components whose imports work on Solid 2.
- Domain code that imports nothing from SolidStart, Vinxi, Nitro or H3.
- Route component bodies, after adapting route exports.
- Server function bodies, after restoring validation and authorization at the new boundary.
- Env variable names and non-secret `.env.example` values.

Rewrite:

- `app.config.ts` or the SolidStart `vite.config.ts`.
- `src/entry-client.*`, `src/entry-server.*`.
- The document shell and app root.
- The router bootstrap and `FileRoutes`.
- Imports from `@solidjs/start/*`, `vinxi/*`, `nitropack/*`, Nitro and H3.
- Middleware, sessions, API handler types, deployment adapters.

Do not copy a build output folder or a lockfile. Add dependencies as their callers move, and only versions that support Solid 2.

## Target config

Start from the closest `solid-v2` template in `solidjs/templates`:

- `bare`: client only.
- `basic`: router and file pages.
- `fullstack`: SSR, server functions, sessions, middleware, API routes.
- `fullstack-tanstack`: TanStack Router and TanStack Query.

```ts
// vite.config.ts
import solid from "@solidjs/vite-plugin";
import { fileRoutes } from "filesystem-routing/vite";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [
    solid({
      start: { middleware: "./src/middleware.ts" },
      ssr: true,
      serverFunctions: true,
      extensions: [".jsx", ".tsx"],
    }),
    fileRoutes({ httpMethods: true }),
  ],
});
```

| SolidStart | Start mode |
| --- | --- |
| `ssr` | top-level `ssr` boolean |
| `appRoot` | `start.app`, only when not using `src/App.*` |
| route directory | `fileRoutes({ dir })`, not `start` |
| middleware path | `start.middleware` |
| `~` alias | `resolve.alias` in Vite, or relative imports |
| Nitro options | nothing in `start`; the deployment boundary owns them |
| `@solidjs/start/env` type reference | `env.ts` with `virtual:solid-env/server` and `virtual:solid-env/client` |
| scripts `vinxi dev`, `vinxi build` | `vite`, `vite build`, `vite preview` |

## Entries, App and Document

- Delete or move `src/entry-client.*` and `src/entry-server.*` before the first build. If they remain, start mode uses them instead of generating entries, and SolidStart entries do not fit its contract.
- Remove `StartClient`, `StartServer`, `mount` and `createHandler`.
- Split the old `app.*` in two. `src/App.tsx` holds the router, providers and layouts, with no `<html>`. `src/Document.tsx` holds `<html>`, `<head>`, `<body>{props.children}</body>` and `<HydrationScript />` from `@solidjs/web`.
- Do not copy `props.assets`, `props.scripts` or an `#app` mount wrapper. The generated entry injects the client script.
- Keep generated entries unless behavior cannot move into `App`, `Document`, middleware, `start.serverRenderSetup` or a server function. Authored entries come as a pair: the server entry exports `render(request?, context?)`, and the client entry hydrates the same tree.

## Routes

Start mode does not pick a router or discover pages. Choose first.

- Solid Router: `filesystem-routing` plus `createRouter({ routes: fileRoutes(pageRoutes) })` from `@solidjs/router/fs` ([router.md](router.md#file-routes)).
- TanStack Router: start from `fullstack-tanstack`. `start.serverRenderSetup` creates a router per request.

The default nested convention keeps common paths: `routes/index.tsx` to `/`, `routes/users/[id].tsx` to `/users/:id`, `routes/docs/[...path].tsx` to `/docs/*path`. `routes/blog/index.tsx` maps to `/blog/`. Check every generated path.

For each route:

1. Confirm the generated path.
2. Copy the component body.
3. Rewrite router imports, preloads, redirects, and head and data APIs.
4. Test direct load, client navigation, refresh, params, pending UI, errors and the `404` status.

The data boundary changes most ([router.md](router.md#data)):

- `createAsync(() => getUser(params.id))` becomes `createMemo(() => getUser(params.id))`.
- A `load` that returned data becomes a `preload` that starts the query with `void`.
- `useSubmission(action).pending` splits into `aria-busy`, an optimistic store and `useSubmissions`.

## Server functions

Turn on `serverFunctions: true`. The endpoint stays `/_server`. Function-level and module-level `"use server"` both work.

| SolidStart | Start mode |
| --- | --- |
| `GET` from `@solidjs/start` | `GET` from `@solidjs/web/server-functions` |
| `fn.GET` proxy | `GET(fn)` |
| `.withOptions(init)` | `configureServerFunctionsClient({ prepareRequest })` |
| custom serialization | `createPlugin` from `@solidjs/web/serialization`, passed as `codec` to client and server |
| `getRequestEvent` from `@solidjs/start/server` or `solid-js/web` | `getRequestEvent()` from `@solidjs/web` |
| `@solidjs/start/http` helpers | web `Request`, `Response` and `getRequestEvent()` |
| manually attached single-flight headers | delete; the router opts in |

Before copying a body:

- Keep database and credential imports in server-only modules.
- Validate every argument and check authorization inside the function (`server-functions` skill).
- Retest values that relied on SolidStart serialization.

## Sessions

Start mode gives a request event, cookies on web headers and response metadata. It has no session helpers and no auth system.

- Rewrite `useSession`, `getSession`, `updateSession`, `clearSession`, `setCookie` and other Vinxi or H3 helpers.
- The `fullstack` template uses `@remix-run/cookie` over `getRequestEvent()`: read `event.request.headers`, append `Set-Cookie` to `event.response.headers`, take the secret from `virtual:solid-env/server`. That cookie is signed, not encrypted. Keep secrets out of it.
- Use a storage-backed session library for revocation or larger data.
- Authorize inside every protected server function and API handler. See the `auth` skill.

## Middleware and API routes

`start.middleware` points to a server-only module whose default export is one middleware or an array:

```ts
type Middleware = (
  request: Request,
  next: (request?: Request) => Response | Promise<Response>
) => Response | Promise<Response>;
```

- `onRequest` code goes before `await next()`; `onBeforeResponse` code goes after it.
- Return a `Response` without calling `next()` to stop.
- `getRequestEvent()` reads and writes `locals` and response metadata.
- API routes: `fileRoutes({ httpMethods: true })`, then `export default [createAPIHandler(routes)]` with `createAPIHandler` from `filesystem-routing/api` and `routes` from `virtual:file-routes`. Modules export `GET`, `POST` and so on, typed `APIHandler`.
- Retest `HEAD`, missing methods, `undefined` results, params, cookies and errors. The fallback rules differ from SolidStart.

## Deployment

1. Remove the deployment plugin. Get `vite build` and `vite preview` working first.
2. The build writes `dist/client` and `dist/server/server.js`, which exports `handleRequest(request): Promise<Response>`.
3. Then add the host integration (`app-setup` skill), or `start: { nodeServer: true }` for a Node server at `dist/server/node.js`.

Do not deploy the old Nitro output or reuse a SolidStart provider preset. Preserve the method, headers, body, status, separate `Set-Cookie` values and the streamed body through the adapter. Set `start.externalServer: true` only when a host integration owns both the server build and HTTP serving.

## Removed framework features

Resolve each one on purpose:

- `~` alias: Vite alias or relative imports.
- SolidStart dev toolbar: `@solidjs/start-devtools`.
- Framework route prerendering: a prerender script or host integration (`app-setup` skill).
- Nitro tasks, storage, WebSockets, presets: services for the new host.
- Islands and other SolidStart render modes: redesign on Solid 2.
- `serialization` option: retest against the server function codec.
- Framework API route dispatch: `filesystem-routing` middleware.

Leave an item open when the host has no verified Solid 2 adapter. Do not hide the gap behind `start.externalServer`.

## Verify each slice

1. Load the route directly in a fresh request.
2. Navigate to and from it.
3. Compare the head and status code with the old app.
4. Run server functions through success, validation failure, authorization failure and redirect.
5. Run API methods, middleware order, cookies and session expiry.
6. `vite build` and `vite preview`.
7. The production adapter with streamed responses and several `Set-Cookie` headers.
8. Search the client output for server-only modules and secrets.
9. Remove the old feature only after the target passes the same tests.
