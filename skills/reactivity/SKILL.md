---
name: reactivity
description: Reactivity rules for Solid 2.0 that eslint-plugin-solid and the dev diagnostics do not enforce. Read every input before the first await, avoid request waterfalls, cancel superseded work, stop propagation with memos, pick between signal, store and projection, use isPending, latest and Loading on instead of loading flags, land independent writes with onFlush, never cache promises created in a computation, write primitives that take accessors, and keep tentative mutation state in createOptimistic. Use this skill whenever writing, reviewing or fixing reactive Solid 2.0 code (solid-js 2.x): async memos, stores, custom primitives, loading indicators or anything that tracks reactive values, even if the linter and the console are quiet.
---

# Reactivity

`eslint-plugin-solid` (config `v2`) and the dev diagnostics catch reads in the wrong place, writes in pure computations, destructured props and missing owners. Run both. The rules below are the ones they cannot see.

## Async computations

1. **Read every input before the first `await` or `yield`.** Tracking is synchronous. A read after the first `await` is never tracked, so a change to that source does not re-run the computation. Dev only reports the case where the late read is still pending. A late read of a settled value goes stale with no warning.

   ```ts
   // Avoid: permissions() is read after the await and is never tracked
   const profile = createMemo(async () => {
     const user = await fetchUser(id());
     return { user, canEdit: permissions().includes('edit') };
   });

   // Prefer: read every input first
   const profile = createMemo(async () => {
     const userId = id();
     const canEdit = permissions().includes('edit');
     return { user: await fetchUser(userId), canEdit };
   });
   ```

2. **Avoid waterfalls.** Requests run in the order of their data dependencies, not the component tree. Start every request whose input is known up front, from that input. Chain a request only when it needs a field from another response. `ASYNC_WATERFALL` only reports chains when attribution is on.

   ```ts
   // Avoid: reviews wait for the product only to read an id the route already has
   const reviews = createMemo(() => fetchReviews(product().id));
   // Prefer: both start at once
   const reviews = createMemo(() => fetchReviews(props.id));
   ```

3. **Cancel the work a run started.** Solid drops a superseded run's result, but its request keeps going. Register the abort before the first `await`.

   ```ts
   const results = createMemo(async () => {
     const q = query();
     const controller = new AbortController();
     onCleanup(() => controller.abort());
     return (await fetch(`/search?q=${q}`, { signal: controller.signal })).json();
   });
   ```

4. **Never cache a promise created inside a computation** in a cache that outlives it. During hydration, compute functions run with stand-in promises that never settle. Cache resolved values, or start the load outside the computation.

## Propagation and containers

5. **Stop propagation with a memo.** Effects and plain functions never compare values. When a source changes often but the derived value rarely does, put a memo in front. Its `equals` (default `===`) stops the readers from re-running.

   ```ts
   const isActive = createMemo(() => status() === 'active');
   createEffect(() => isActive(), active => widget.setActive(active));
   ```

6. **Pick the container by shape.**

   | State | Use |
   | --- | --- |
   | One value | `createSignal` |
   | An object or tree edited field by field | `createStore` with draft setters |
   | A list or tree derived from a source, rows keeping identity across refetches | `createProjection(fn, seed, { key: 'id' })` |
   | A local editable copy that resets with its source | `createSignal(fn)` or `createStore(fn, seed)` |

## Showing work in progress

7. **Use the built-ins, not loading flags.** A `loading` signal set around a request duplicates state the graph already has.
   - `isPending(() => results())` is true while a newer answer is on its way.
   - `latest(results)` shows the newest value, such as the query being typed, while the screen holds the settled one.
   - `<Loading on={id()}>` shows the fallback again when the subject changes, instead of holding the old item.
8. **Land an independent write with `onFlush`.** Writes in one synchronous frame land together, and a write that starts async work holds the rest with it. A write that must show at once, such as closing a menu before navigating, goes in `onFlush(() => setOpen(false))`. Not `queueMicrotask` or `setTimeout`.
9. **Keep tentative mutation state in `createOptimistic` or `createOptimisticStore`**, written inside an `action`. The value reverts when the action settles. A local edit with its own lifetime is a writable derivation instead (see `derived-state`).

## Custom primitives

10. **Take accessors, return accessors.** A primitive receives `() => props.id`, not `props.id`, and reads it inside its own memos and effects. Reading it in the primitive's body reads it once.

    ```ts
    function useUser(id: () => string) {
      return createMemo(() => fetchUser(id()));
    }
    const user = useUser(() => props.id);
    ```

## Related

- `derived-state` covers effects and derivations.
- `async-boundaries` covers `Loading` and `Errored` placement.
- `node_modules/solid-js/skills/reactivity-diagnostics/SKILL.md` maps each diagnostic code to its fix.
