# Tooling, tests and Solid Meta

## Vite plugin

Source: "Migrating from vite-plugin-solid" in the `@solidjs/vite-plugin` README.

```sh
npm uninstall vite-plugin-solid
npm install -D @solidjs/vite-plugin
npm install solid-js @solidjs/web
```

```ts
// vite.config.ts
import solid from "@solidjs/vite-plugin";
```

`@solidjs/vite-plugin` 3.x needs Vite 8 or 9 and Node.js `>=22.12.0`. `@solidjs/web` is a peer next to `solid-js`.

| `vite-plugin-solid` | `@solidjs/vite-plugin` |
| --- | --- |
| `hot: false` | `refresh: false`; `hot` is a config error |
| `dev: true` | delete it; dev builds are the default under `vite dev`, and `true` also forces them in `vite build` |
| `dev: false` | serves production builds under `vite dev`; HMR falls back to full reloads |
| `solid: { moduleName: "solid-js/web" }` | delete it; both compilers default to `@solidjs/web` |
| `babel` | still runs, in its own pass before the native `@solidjs/compiler`; install `@babel/core`. `compiler: "babel"` needs `@solidjs/babel-plugin` |
| `include`, `exclude` | relative globs resolve against the Vite root, not `process.cwd()` |
| `ssr: false` | modules Vite loads on the server (`ssrLoadModule`) compile to SSR output |

Other options keep their names. `start`, `serverFunctions`, `env` and `css` are new and opt-in. See the `app-setup` skill.

## TypeScript

```json
{
  "compilerOptions": {
    "jsx": "preserve",
    "jsxImportSource": "@solidjs/web"
  }
}
```

Import `JSX` and `ComponentProps` from `@solidjs/web`. See the `typescript` skill for the rest of the 2.0 config.

## Tests

- The plugin no longer sets `test.environment`. Add `environment: "jsdom"` or `"happy-dom"` to the Vitest config for DOM component tests, or they run in Node.
- Delete an `ssr: mode !== "test"` workaround. Tests compile for the client unless a project sets `environment: "node"`.
- Resolve the browser and development conditions so component tests load the `@solidjs/web` client build.
- Writes are staged. Call `flush()` after setters and after creating an effect, before asserting. `await user.click(...)` drains its own events.
- `await resolve(() => value())` waits for an async expression to settle. Await an action before asserting its committed or reverted state.
- Test the first `Loading` fallback, the settled content, the held update with `isPending`, and the `Errored` state as separate cases.
- Run the suite in development mode first, so the 2.0 diagnostics show. Fix each code instead of silencing it. Then run the client, SSR, streaming and hydration paths in production mode.

See the `testing` skill.

## Lint

`eslint-plugin-solid` has 2.0 configs: `import solid from "eslint-plugin-solid/configs/v2"`, or `v2-strict`. Turn it on early. It finds destructured props and reads outside tracking scopes that the scan script only guesses at.

## Solid Meta

Source: "From Solid Meta 0.x" at `https://docs.solidjs.com/migration/from-solid-meta`. `@solidjs/meta` 1.x needs Solid 2 and is a thin layer over the head registry in `@solidjs/web`.

| 0.x | 1.x |
| --- | --- |
| `<MetaProvider>` | delete it; the head registry needs no provider |
| `MetaContext` | gone |
| `tags={[]}` on the server plus `renderTags(tags)` in the template | delete; `renderToString` and `renderToStream` write the tags into `<head>`. With a hand-built document, use the `onHead` render option |
| several `<Meta>` with the same `name` and different attributes, all kept | deduped by `name`, `property` or `http-equiv` (with `media`), last wins. Wrap deliberate sets in `<Head>`, or give each tag a distinct `key` |
| `useHead` from `@solidjs/meta` | `useHead` from `@solidjs/web`, taking `{ tag, props, key? }`, an array, or a function |
| `escape` prop | gone; text is always escaped |
| `ref` and event handlers on head tags | gone; head tags are data |
| `<Base>` and `<Meta charset>` changing on the client | rendered into the server shell only; ignored on the client with a dev warning |
| `<noscript>` through meta | write it in `Document.tsx` |

New in 1.x:

- `<Script>` for JSON-LD and other head scripts.
- `<Head>` for a replaceable group of tags.
- Icons that replace each other instead of piling up.
- `theme-color` variants per `media`.
