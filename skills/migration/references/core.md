# Core: solid-js and @solidjs/web

The 1.x to 2.0 map for the runtime and renderer. Sources: `documentation/solid-2.0/MIGRATION.md` in the `solidjs/solid` repo and the "From Solid 1.x" page at `https://docs.solidjs.com/migration/from-solid-1`. Solid's own `solid-2.0` skill (`node_modules/solid-js/skills/solid-2.0/SKILL.md`) has a shorter version of the same table.

## Dependencies

Upgrade these as one set. Nothing in it runs alongside a 1.x package.

| 1.x | 2.0 |
| --- | --- |
| `solid-js` 1.x | `solid-js` 2.x |
| (part of `solid-js`) | `@solidjs/web` 2.x, a peer of every web app |
| `vite-plugin-solid` | `@solidjs/vite-plugin` 3.x ([tooling.md](tooling.md#vite-plugin)) |
| `@solidjs/router` 0.x | `@solidjs/router` 2.x ([router.md](router.md)) |
| `@solidjs/meta` 0.x | `@solidjs/meta` 1.x ([tooling.md](tooling.md#solid-meta)) |
| `@solidjs/start` | no upgrade; a new start-mode target ([start.md](start.md)) |

Each third-party Solid package needs a release that peers on `solid-js` `^2.0.0`. Read its `peerDependencies`. A package that imports `solid-js/web` or `solid-js/store`, or relies on `createResource`, does not work on 2.0.

## Imports and JSX types

| 1.x | 2.0 |
| --- | --- |
| `solid-js/web` | `@solidjs/web` |
| `solid-js/store` | `solid-js` (stores are core exports) |
| `solid-js/h` | `@solidjs/h` |
| `solid-js/html` | `@solidjs/html` |
| `solid-js/universal` | `@solidjs/universal` |
| `solid-js/jsx-runtime`, `solid-js/jsx-dev-runtime` | `@solidjs/web/jsx-runtime`, `@solidjs/web/jsx-dev-runtime` |
| `"jsxImportSource": "solid-js"` | `"jsxImportSource": "@solidjs/web"` (`"@solidjs/h"` for hyperscript) |
| `import type { JSX, ComponentProps } from "solid-js"` | from `@solidjs/web` |

For an API that does not depend on the DOM, use `Element` and `Component` from `solid-js` instead of `JSX.Element`. Search source, test config, declaration files and package export maps for the old paths.

## Writes and reads

A setter stages its value. Reads return the old value until the microtask flush or `flush()`.

```ts
setCount(1);
count(); // still 0
flush();
count(); // 1
```

- Delete `batch(...)` wrappers. Writes already batch per microtask. Replacing `batch` with `flush` turns deferred work into synchronous work.
- Code that wrote a signal and read it back on the next line now reads the old value. Use the value you wrote, or move the read into a memo.
- `flush()` belongs at imperative boundaries and in tests. Never inside an `action`.
- Writing a signal or store in a component body, memo or effect compute function throws in dev. Derive with `createMemo`, or write from an event handler, action or effect apply function. `ownedWrite: true` is only for an internal signal that must accept such writes.

## Effects and lifecycle

`createEffect(compute, apply)`. The compute function tracks and returns a value. The apply function gets that value and the previous one, runs the side effect, and may return a cleanup.

```ts
// 1.x
createEffect(() => {
  const id = setInterval(() => log(name()), 1000);
  onCleanup(() => clearInterval(id));
});

// 2.0
createEffect(
  () => name(),
  value => {
    const id = setInterval(() => log(value), 1000);
    return () => clearInterval(id);
  }
);
```

| 1.x | 2.0 |
| --- | --- |
| `createEffect(fn)` | `createEffect(compute, apply)` |
| `createEffect(fn, initialValue)` | `createEffect((prev = initial) => ..., (value, prev) => ...)` |
| `createEffect(on(dep, fn))` | `createEffect(() => dep(), (v, prev) => fn(v, prev))` |
| `on([a, b], ...)` | `createEffect(() => [a(), b()], ([a, b]) => ...)` |
| `on(dep, fn, { defer: true })` | `createEffect(dep, fn, { defer: true })` |
| `createMemo(fn, initialValue)` | `createMemo(fn)`; the second argument is options; `prev` is `undefined` on the first run |
| `onMount(fn)` | `onSettled(fn)`; it may return a cleanup |
| `createComputed(() => setX(f()))` | `const x = createMemo(f)` |
| `createComputed` for a side effect | split `createEffect` |
| `createComputed(() => setValue(props.initial))` | `createSignal(() => props.initial)`, a writable derived signal |

Effects do not compare values. When the compute function re-runs, the apply function and the previous cleanup run again even if the value is equal. To skip work on an equal value, read a memo in the compute function.

Before turning a 1.x effect into a split effect, ask whether it should be an effect at all. An effect that copies one signal into another becomes a memo or `createSignal(fn)`. See the `derived-state` skill.

Props:

- A component that destructures props, or reads `props.x` at the top of its body, reads once and warns `STRICT_READ_UNTRACKED`. Read `props.x` in JSX, a memo or a compute function, or pass `() => props.x` to a hook.
- Do not wrap the read in `untrack` to silence the warning. The value still goes stale.

Ownership:

- A `createRoot` made inside another owner is now that owner's child and is disposed with it. For the 1.x lifetime, detach it: `runWithOwner(null, () => createRoot(dispose => ...))`.
- Ref callbacks are unowned. `getOwner()` is `null` there, so `onCleanup` inside a ref callback does nothing. Move the setup and its cleanup into `onSettled`, or into the setup half of a directive factory ([DOM and events](#dom-and-events)).

## Errors

| 1.x | 2.0 |
| --- | --- |
| `<ErrorBoundary fallback={(err, reset) => ...}>` | `<Errored fallback={(err, reset) => ...}>`; `err` is an accessor: `err().message` |
| `onError(fn)`, `catchError(fn, handler)` | `<Errored>`, or `createEffect(compute, { effect, error })` |
| `resetErrorBoundaries()` | delete it; `Errored` heals when its inputs change, or through `reset` |
| `resource.error` | throw from the async function and let `Errored` show it |

## Stores

Setters take a draft. `produce` is the default behavior.

| 1.x | 2.0 |
| --- | --- |
| `setStore("user", "name", "B")` | `setStore(s => { s.user.name = "B"; })` |
| `setStore("todos", t => t.done, "archived", true)` | `setStore(s => { for (const t of s.todos) if (t.done) t.archived = true; })` |
| `setStore("todos", [0, 2], ...)` (range) | a loop over the indexes in the draft |
| set a key to `undefined` to remove it | `delete s.key` |
| `setStore(produce(s => ...))` | `setStore(s => ...)` |
| `unwrap(store)` | `snapshot(store)` |
| `createMutable(v)`, `modifyMutable` | `createStore(v)` with draft setters |
| `createSelector(source)` | `createProjection` or `createStore(fn)` |

`createStore(fn, seed)` is new: a derived store, sync or async. Use it for fetched collections ([Async data](#async-data)).

## Props helpers

| 1.x | 2.0 |
| --- | --- |
| `mergeProps(a, b)` | `merge(a, b)` |
| `const [local, rest] = splitProps(props, ["class"])` | `const rest = omit(props, "class")`; read `props.class` directly |

`merge` treats `undefined` as a value. `merge({ a: 1 }, { a: undefined }).a` is `undefined`. Defaults that relied on 1.x skipping `undefined` need `??` at the read.

## Async data

Do this after the app runs on 2.0 with its 1.x fetching shape. Convert one fetch at a time, and decide for each what the user sees while it reloads (see the skill's "Data fetching" section).

| 1.x | 2.0 |
| --- | --- |
| `const [user] = createResource(id, fetchUser)` | `const user = createMemo(() => fetchUser(id()))` |
| a resource for a list or object | `const [items] = createStore(() => api.list(), [])` |
| `user()` typed `T \| undefined` | `user()` typed `T`; the read suspends until ready |
| `user.loading` on first load | `<Loading fallback={...}>` |
| `user.loading` on refetch | `isPending(() => user())` |
| `user.latest` | a plain read |
| `refetch()` | `refresh(user)`; `affects(user)` first if the reload should read as pending |
| `mutate(v)` | an `action` with `createOptimistic` or `createOptimisticStore` |
| `<Suspense>` | `<Loading>` |
| `<SuspenseList revealOrder="forwards">` | `<Reveal>` (default `order="sequential"`) |
| `revealOrder="together"` | `<Reveal order="together">` |
| `tail="collapsed"` | `<Reveal collapsed>` (sequential only) |
| `startTransition(fn)` | delete it; changing an async input holds the old page by default |
| `useTransition()` pending flag | `isPending(() => expr)` |
| async function plus loading flags plus refetch | `action(function* (x) { setOptimistic(...); yield api.save(x); refresh(source); })` |

The changed default: when an input of an async memo changes, Solid keeps the current page until the new value is ready. Every other write made at the same time waits with it. A 1.x resource under `Suspense` showed the fallback again on refetch unless it ran in a transition. To bring back the fallback for one region when its subject changes, use `<Loading on={key}>`, where `key` is a value such as `params.id`, not an accessor.

Abort controllers and "is this response still current" checks can go. Solid ignores the result of a superseded run. A thrown error reaches `Errored`.

If a first-load branch must live in your own JSX instead of a boundary, give the memo a placeholder: `createMemo(fn, { loadingValue: undefined })`. Prefer a boundary.

## External sources

| 1.x | 2.0 |
| --- | --- |
| `const value = from(observable$)` | `const value = createMemo(() => from(observable$))` |
| `from(set => { ...; return unsubscribe; })` | `from((next, error, complete) => unsubscribe)`; `next` stores the value it gets, so compute `prev => ...` updates yourself |
| `observable(signal).subscribe(fn)` | `createEffect(signal, fn)` |

`from` accepts a subscribe function, an Observable (RxJS included) or an async iterable. The memo closes the source when it re-runs or its owner is disposed.

## Context

| 1.x | 2.0 |
| --- | --- |
| `<Theme.Provider value="dark">` | `<Theme value="dark">` |
| `useContext(Ctx)` returns `T \| undefined` for a context with no default | returns `T`; throws `ContextNotFoundError` when no provider is mounted |
| a `useX()` wrapper that throws on `undefined` | delete it; call `useContext` directly |
| `createContext<T \| undefined>(undefined)` as an optional context | `createContext<T \| null>(null)`; `undefined` always means "not provided" |

## Control flow

| 1.x | 2.0 |
| --- | --- |
| `<Index each={xs}>{(item, i) => ...}</Index>` | `<For each={xs} keyed={false}>{(item, i) => ...}</For>`; `item` is an accessor, `i` a number |
| `<For each={xs}>{(item, i) => ...}</For>` | unchanged shape: raw item, index accessor |
| `indexArray(list, fn)` | `mapArray(list, fn, { keyed: false })` |
| `<Dynamic component={c} {...props} />` | `const C = dynamic(() => c); <C {...props} />`, hoisted to the component body or module |
| `createDynamic(source, props)` | `createComponent(dynamic(source), props)` |

`<Dynamic>` still works in 2.0 but is deprecated. When the source only returns components, never tag names, `dynamicComponent` from `solid-js` avoids bundling the element runtime. `<Show>` and `<Match>` function children receive accessors: `{u => <Profile user={u()} />}`.

## DOM and events

The compiler rejects the removed forms on native elements, and the error names the replacement. On components they are ordinary prop names.

| 1.x | 2.0 |
| --- | --- |
| `classList={{ active: on() }}` | `class={{ active: on() }}` or `class={["card", { active: on() }]}` |
| `use:tooltip={opts}` | `ref={tooltip(opts)}`; several: `ref={[autofocus, tooltip(opts)]}` |
| `on:click={fn}`, `oncapture:click={fn}` | `onClick={fn}`; for listener options, `ref={el => el.addEventListener("click", fn, { capture: true })}` |
| `onclick={fn}` (lowercase) | `onClick={fn}`; lowercase `on*` is now a plain attribute and warns `LOWERCASE_EVENT_ATTRIBUTE` |
| `attr:x="1"`, `bool:muted={b}` | `x="1"`, `muted={b}` (boolean attributes by presence) |
| `/*@once*/ props.value` | `props.value`; `defaultValue={props.initial}` for inputs; `untrack(() => props.value)` outside JSX only when it must never update |
| `tabIndex`, other camelCase attributes | lowercase HTML names: `tabindex` |
| `clearDelegatedEvents()` | delete it; dispose the render root |

A directive is now a factory. Its body runs owned during render, so primitives and `onCleanup` go there. It returns the ref callback, which runs unowned and only stores or touches the element:

```tsx
function tooltip(options) {
  let el;
  const instance = createTooltip();
  createEffect(() => options.content, content => el && instance.setContent(content));
  onCleanup(() => instance.destroy());
  return next => {
    el = next;
    instance.attach(next);
  };
}

<button ref={tooltip({ content: "Save" })} />;
```

Delegated events belong to each render root. Test nested roots, `ShadowRoot` hosts and portals after the move.

## SSR

| 1.x | 2.0 |
| --- | --- |
| `import { renderToString, renderToStream, hydrate } from "solid-js/web"` | from `@solidjs/web` |
| `renderToStringAsync(() => <App />)` | `await renderToStream(() => <App />)` |
| `renderToStream(...).pipe(res)` | `pipe`, `pipeTo` or `.readable` (a `ReadableStream` for `Response`); one consumer per render |

`renderToString` is synchronous and renders `Loading` fallbacks for unresolved reads. Async memos serialize their server value, and the client adopts it while hydrating (`ssrSource: "server"`, the default). Use `"hybrid"` or `"client"` only after checking the client behavior. `clientOnly`, `httpStatus` and `httpHeader` are in `@solidjs/web`.

## Renames

| 1.x | 2.0 |
| --- | --- |
| `Suspense` | `Loading` |
| `SuspenseList` | `Reveal` |
| `ErrorBoundary` | `Errored` |
| `mergeProps` | `merge` |
| `splitProps` | `omit` |
| `unwrap` | `snapshot` |
| `onMount` | `onSettled` |
| `equalFn` | `isEqual` |
| `getListener` | `getObserver` |
| `classList` | `class` |

## Removed APIs

| 1.x | 2.0 |
| --- | --- |
| `createResource` | async `createMemo` or `createStore(fn)` with `Loading` |
| `startTransition`, `useTransition` | built-in transitions, `isPending`, optimistic primitives |
| `batch` | nothing; `flush()` for a synchronous point |
| `createComputed` | `createMemo`, split `createEffect`, or `createSignal(fn)` |
| `on` | the effect compute function |
| `onError`, `catchError` | `Errored` or the effect `error` option |
| `produce` | the default setter |
| `createMutable`, `modifyMutable` | `createStore` with draft setters |
| `observable` | `createEffect` pushing to the subscriber |
| `createDeferred` (idle-time deferral, `timeoutMs`) | same name, new meaning: an async memo that keeps its last answer during a refetch. Move idle scheduling outside Solid |
| `indexArray` | `mapArray` with `{ keyed: false }` |
| `resetErrorBoundaries` | nothing |
| `enableScheduling`, `writeSignal` | nothing |
| `sharedConfig`, `$DEVCOMP` | `solid-js/internal`, for renderers and tooling only, no semver guarantee |

An import that existed for a compiler, renderer, devtools or metaframework may have no app-level replacement. Check it against the owning package's 2.0 source.
