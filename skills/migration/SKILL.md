---
name: migration
description: Migrate a Solid 1.x app or library to Solid 2.0, including Solid Router 0.x/1.x to 2, Solid Meta 0.x to 1, vite-plugin-solid to @solidjs/vite-plugin, and SolidStart apps to start mode. Gives the order of work, a scan script that lists every 1.x pattern by file and line, the behavior changes that compile but break, and a per-fetch decision for data loading. Use this skill whenever the user asks to upgrade, migrate or port to Solid 2, when the code imports solid-js/web or solid-js/store, uses createResource, onMount, Suspense, ErrorBoundary, Index, classList, use: directives, createAsync, <Route> or <A>, when package.json pins solid-js 1.x, vite-plugin-solid, @solidjs/start or vinxi, or when 2.0 code fails because 1.x idioms remain, even if the user does not say "migration".
---

# Migrating from Solid 1.x to 2.0

Solid 2.0 changes the execution model as well as the names. Treat the move as one dependency upgrade, then convert one subsystem at a time, with tests between steps.

This is the only skill in this plugin that names 1.x APIs. It says what to change. The other skills say how 2.0 code must look, and they apply during the migration, not after it. Load the skills listed for each step before editing in that step (see [Skills per step](#skills-per-step)).

## 1. Inventory

1. Create a branch. Record passing baselines: tests, client build, SSR output if any.
2. Run the scan from the project root:

   ```sh
   python3 <this skill>/scripts/scan.py .
   ```

   It lists findings by phase as `path:line [fix|check] message (references/...)`. `fix` means the API or syntax is gone. `check` means the code may be fine but often hides a 1.x idiom. `--json` gives the same list as data. The exit code is 1 while any `fix` remains.
3. List every Solid dependency and read its `peerDependencies`. Each needs a release that peers on `solid-js` `^2.0.0`. `@solid-primitives/*` packages are on 2.0 under the `latest` tag, except `fetch` and `resource`.
4. If `@solidjs/start` or `vinxi` is in `package.json`, stop here and read [references/start.md](references/start.md). SolidStart does not run on Solid 2. The work is a new start-mode app that code moves into, not an in-place upgrade.

## 2. Order of work

Run the scan again after each step. Commit each step separately.

1. **Dependencies, as one set.** `solid-js` 2.x, `@solidjs/web`, `@solidjs/vite-plugin` in place of `vite-plugin-solid`, `@solidjs/router` 2.x, `@solidjs/meta` 1.x. Router 2 and Meta 1 need Solid 2, and none of these run beside a 1.x package. See [references/tooling.md](references/tooling.md#vite-plugin).
2. **Imports and JSX types** until TypeScript and the build resolve: `solid-js/web` to `@solidjs/web`, `solid-js/store` to `solid-js`, `jsxImportSource` to `@solidjs/web`.
3. **Reactivity.** Split effects into compute and apply, `onMount` to `onSettled`, remove `batch`, move writes out of component bodies and memos, stop destructuring props.
4. **Stores.** Path setters to draft setters, `produce` dropped, `unwrap` to `snapshot`, `mergeProps` and `splitProps` to `merge` and `omit`.
5. **Async.** `Suspense` to `Loading`, `ErrorBoundary` to `Errored`, `createResource` to an async memo. Fetches built from effects and flags keep their shape until step 9.
6. **JSX and DOM.** `Index` to `For keyed={false}`, `Ctx.Provider` to `Ctx`, `classList` to `class`, `use:` to `ref` factories, lowercase `onclick` to `onClick`.
7. **Router and meta.** See [references/router.md](references/router.md) and [references/tooling.md](references/tooling.md#solid-meta).
8. **Tests in dev mode**, so 2.0 diagnostics print. Fix each code. Then production client and server builds.
9. **Data fetching, one fetch at a time.** See the next section.

### Skills per step

Load these with the Skill tool before the step's first edit. Code a step writes must follow them, not only compile on 2.0.

| Step | Load | Why |
| --- | --- | --- |
| 1. Dependencies | `app-setup`; `community-primitives` when replacing a 1.x package; `solid-library` when the project is a library | 2.0 config shape, Solid 2 lines of community packages, peer and export rules |
| 2. Imports and JSX types | `typescript` | tsconfig and ambient references |
| 3. Reactivity | `derived-state`, `reactivity` | most 1.x effects become memos or `createSignal(fn)`, not split effects |
| 4. Stores | `derived-state`, `reactivity` | `createStore(fn, seed)` for editable copies, signal or store or projection by shape |
| 5. Async | `async-boundaries`, `reactivity`; `streaming` when the app renders on the server | where `Loading` and `Errored` go, inputs read before the first `await` |
| 6. JSX and DOM | `components-jsx`; `community-primitives` for `use:` directives and effects that wrap browser APIs; `hydration-safe-code` when the app renders on the server | `lazy` and `clientOnly`, primitives before hand-written listeners |
| 7. Router and meta | `router-setup`, `router-data`; `forms` for form actions; `auth` for guarded routes | route tree, `query` and `preload`, revalidation keys |
| 8. Tests | `testing` | flush points, client and server projects |
| 9. Data fetching | `reactivity`, `async-boundaries`, `router-data` | waterfalls, cancellation, boundaries, queries |
| SolidStart ([references/start.md](references/start.md)) | `app-setup`, `server-functions`, `auth`, `ssr-safe-state`, `hydration-safe-code` | start-mode target, validated server functions, request-scoped state |

Scope: apply these rules to the code the step already touches. When a 1.x effect, resource or component is converted, convert it to the shape the skill asks for, not a literal translation. Do not redesign code the step does not touch. Note it for later instead.

The full map for steps 2 to 6 is [references/core.md](references/core.md). Solid ships a shorter table in `node_modules/solid-js/skills/solid-2.0/SKILL.md`, and each dev warning code has a section in `node_modules/solid-js/skills/reactivity-diagnostics/SKILL.md`.

## 3. Data fetching: decide per fetch

In 2.0 an async memo is part of the graph. When one of its inputs changes, Solid keeps the current page until the new value is ready. Other writes made at the same time wait too. A 1.x resource or effect-plus-flag updated each region on its own and showed the fallback again on refetch. A migrated app gets the new default everywhere at once.

So convert in two steps:

1. Make the app run on 2.0 without changing how it fetches. Effect-plus-flag fetching keeps its shape. `createResource` is gone, so it becomes an async memo now. Where its fallback-on-refetch mattered, add `<Loading on={key}>` to keep it. Test. This is the baseline.
2. Convert the effect-based fetches one at a time to `createMemo(() => fetchX(id()))` or `createStore(() => api.list(), seed)`. Start with fetches that stand alone on a page.

For each fetch, ask what the user should see while it reloads:

| The user should see | Use |
| --- | --- |
| Nothing change until everything on that input is ready | The default. Add `isPending(() => data())` so the wait is visible |
| The control they touched update now, the content wait | `latest(source)` on the control, `isPending` to dim the content |
| A placeholder where the content for the changed subject goes | `<Loading on={params.id}>` around that content (a value, not an accessor) |

Then delete what Solid now does: loading flags, `AbortController` guards against stale responses, and `success` checks that turned errors into empty states. A thrown error reaches `Errored`. A reload signal becomes `refresh(source)`, with `affects(source)` first when the reload should read as pending.

## 4. Changes that compile but break

The scan cannot see these. Check each one.

- **Reads lag writes.** `setX(1); x()` returns the old value until the microtask or `flush()`. Code that writes then reads on the next line breaks quietly.
- **Effects do not compare.** The apply function and its cleanup re-run whenever the compute function re-runs, even for an equal value. Put a memo in the compute function to skip equal values.
- **Ref callbacks are unowned.** `onCleanup` inside a ref callback does nothing. Move the work into `onSettled` or a directive factory's setup half.
- **Nested `createRoot` is owned by its parent** and is disposed with it. Use `runWithOwner(null, () => createRoot(...))` for the 1.x lifetime.
- **Lowercase `onclick={fn}` is an attribute**, not a handler. It renders the function as a string.
- **`merge` keeps `undefined`.** `merge(defaults, { size: undefined }).size` is `undefined`.
- **`useContext` throws** without a provider for a context with no default. `undefined` is never a context value. Use `null` for an optional context.
- **Router params are decoded.** A leftover `decodeURIComponent` decodes twice.
- **Leading `/` under a router `base`** is now a full path that skips the base.
- **Router link preloading is off** by default. Add `preloadLinks: intentPreload()` to keep 1.x behavior.
- **Every `POST` server function call revalidates every query on screen** when a router is mounted and the call declares no keys.
- **`createDeferred` and `from` keep their names with new meanings.** See [references/core.md](references/core.md#removed-apis).
- **Solid Meta dedupes tags** by `name`, `property` or `http-equiv`, last wins.
- **Delegated events belong to each render root.** Test portals, nested roots and shadow roots.

## 5. Rules

- Do not replace `batch` with `flush`. Delete it.
- Do not wrap reads in `untrack` to silence `STRICT_READ_UNTRACKED`. Move the read.
- Do not write compatibility shims that recreate 1.x APIs (`createResource`, `onMount`, `mergeProps`) on top of 2.0. Convert the call sites.
- Do not convert every fetch in one commit. The hold starts when the last fetch in a chain converts, which can be far from the edited code.
- A passing type check does not prove an integration works. Event delegation, hydration and async timing are runtime behavior.
- Before turning a 1.x effect into a split effect, check whether it copies state. Then it becomes a memo or `createSignal(fn)` (`derived-state` skill).
- Translate 1.x examples from third-party READMEs before copying them.

## 6. Done

1. `scan.py` exits 0, and every `check` finding is read and resolved or left on purpose.
2. Each converted file is reviewed against the skills for its step. `scan.py` only finds 1.x patterns. It cannot see 2.0 rule breaks, such as an effect that writes a signal or an async read with no `Loading` boundary.
3. TypeScript, lint (`eslint-plugin-solid/configs/v2`) and the production build pass.
4. Tests pass in dev mode with no diagnostics, then in production mode.
5. Exercise first load, a changed input, a manual refresh, a successful and a failed mutation, and boundary recovery.
6. Compare SSR output, streaming, hydration and events with the 1.x baseline.
7. Each third-party Solid package is on a release that supports Solid 2.

## References

- [references/core.md](references/core.md): `solid-js` and `@solidjs/web`, every rename and removal with its replacement.
- [references/router.md](references/router.md): Solid Router 0.x/1.x to 2.
- [references/start.md](references/start.md): SolidStart 1 and released SolidStart 2 to start mode.
- [references/tooling.md](references/tooling.md): `@solidjs/vite-plugin`, TypeScript, tests, lint, Solid Meta.
