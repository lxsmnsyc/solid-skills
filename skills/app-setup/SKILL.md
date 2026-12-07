---
name: app-setup
description: Set up a Solid 2.0 application with @solidjs/vite-plugin start mode, @solidjs/router and Nitro, and pick between SSR with a server, SSR prerendered to static files, and a client-rendered app. Covers typed env (env.ts), server-only and client-only markers, renderMode, the middleware and setup seams, Vercel and Cloudflare deployment, and the production error boundary. Use this skill whenever creating, scaffolding or configuring a Solid 2.0 app, writing vite.config.ts for Solid, adding SSR, prerendering, environment variables or deployment, even if the user does not say "start mode".
---

# App setup

A full-stack Solid 2.0 app uses `@solidjs/vite-plugin` with `start` turned on. Start mode owns the entries, the dev server and the build. There is no `index.html`, no entry file and no server script to write.

- `src/App.tsx` is the root component.
- `src/Document.tsx` is the optional document shell.
- Routing uses `@solidjs/router`. Add `filesystem-routing` for generated file routes when the app has many routes.

## Pick the shape

Decide from what the app needs at runtime.

| App | Config | Output |
| --- | --- | --- |
| Has server work: `"use server"` functions, a database, auth, websockets | `solid({ start: true, ssr: true, serverFunctions: true })` plus `nitro()` | Server and client bundles, deployed through Nitro |
| No server work, routes known at build time: docs, blogs, marketing | `solid({ ssr: true, start: { renderMode: 'async' } })` plus a prerender script | Static HTML for every page in `dist/client` |
| No server work, routes not known: dashboards, tools, apps behind a login | `solid({ start: true })` | Static `dist/client` with a prerendered shell. The app renders in the browser |

The same `App` and `Document` work in all three. Moving between them is a config change.

### Server work

```ts
// vite.config.ts
import solid from '@solidjs/vite-plugin';
import { nitro } from 'nitro/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [solid({ start: true, ssr: true, serverFunctions: true }), nitro()],
});
```

- Deploy to Vercel or Cloudflare through Nitro with the host's preset.
- For a plain Node process, `start: { nodeServer: true }` emits `dist/server/node.js` instead.
- On Cloudflare, set `serverFunctions: { devMiddleware: false }` so server functions run in workerd in dev and see the same bindings as in production.

### Prerendered static pages

`vite build` writes the server handler to `dist/server/server.js`. A script then renders each page through it and writes the HTML into `dist/client`.

```ts
// scripts/prerender.ts, run by "build": "vite build && node scripts/prerender.ts"
const { handleRequest } = await import(pathToFileURL(SERVER).href);
for (const page of pages) {
  const response = await handleRequest(new Request(new URL(page.path, 'http://localhost')), {
    renderMode: 'async',
  });
  if (!response.ok) throw new Error(`Prerendering ${page.path} failed: ${response.status}`);
  await writeFile(path.join(CLIENT, page.file), await response.text());
}
```

- `renderMode: 'async'` waits for every `Loading` boundary, so the files hold the full page and no fallbacks.
- List pages from the content source (a folder of Markdown files, a route list). Write a `404.html` too.
- The output is plain files for any static host. Nitro is not needed.

## Rules for every shape

- **Typed env.** Put Standard Schema validators in `env.ts` at the project root, as `{ server, client }`. Import values from `virtual:solid-env/server` in server modules and from `virtual:solid-env/client` anywhere. Do not read `process.env` or `import.meta.env` in app code. Client keys need the `VITE_` prefix. Server validators must be synchronous.
- **Server-only modules.** A module that holds secrets, database access or auth starts with `import 'server-only';`. A client import of it then fails the build. Add `/// <reference types="@solidjs/vite-plugin/boundary-modules" />` to `src/env.d.ts`. Do not name the file `env.d.ts` at the project root: TypeScript skips it because the root `env.ts` has the same name. Use `import 'client-only';` for the reverse.
- **Render mode.** The default `'stream'` sends fallbacks first and the content after. Crawlers, `curl` and clients without scripts never see the content. Use `start.renderMode: 'async'` for prerendered pages and for any page that must be readable without scripts. A middleware can set `event.renderMode` per request.
- **Seams before entry files.** Use these options instead of writing `src/entry-server.tsx` or `src/entry-client.tsx`:

  | Option | Runs | Use for |
  | --- | --- | --- |
  | `start.middleware` | On every request, around the page render | Auth checks, redirects, headers, API routes |
  | `start.serverRenderSetup` | Before each page render | Creating a router per request and loading its data |
  | `start.serverSetup` | Before anything else loads on the server | OpenTelemetry and other instrumentation |
  | `start.clientSetup` | Before the client hydrates or mounts | Error reporters, `vite:preloadError` listeners |

- **Devtools.** Install `@solidjs/start-devtools` as a dev dependency. Start mode detects it and mounts the toolbar in development only (Alt+Shift+D opens it). With authored entries, wrap the app in `DevToolbar` from the package. It is a passthrough in production. The toolbar is for people: when a bug needs runtime evidence the agent cannot capture itself, ask the user to paste the report from the panel's copy button.
- **Production error boundary.** Keep `start.productionErrorBoundary` on. It sends a generic 500 page without the stack. Turn it off only when an error middleware handles errors.

## Related

- `server-functions` covers `"use server"` functions.
- `async-boundaries` covers where `Loading` and `Errored` go.
- The `@solidjs/vite-plugin` README documents every option.
