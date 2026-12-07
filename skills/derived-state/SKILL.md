---
name: derived-state
description: Rules for keeping Solid 2.0 state derived instead of synced by effects. Never write a signal or store from an effect, and reach for a plain function, createMemo, an async memo, createSignal(fn), createStore(fn), an action or onSettled before createEffect, createRenderEffect, createTrackedEffect or createReaction. Use this skill whenever writing, reviewing or fixing Solid 2.0 code (solid-js 2.x) that creates an effect, copies one value into another signal, keeps a value in sync, fetches data, or reports EFFECT_RELAY_TEAR or EFFECT_WRITES_OWN_SOURCE, even if the user does not mention effects.
---

# Derived state

Signals, stores, props and memos already form a graph of derived values. An effect belongs only at the end of that graph, where a settled value leaves Solid. Everything before that point is a derivation.

## Rules

1. **Never write reactive state from an effect function.** The effect function runs after the batch has landed. A setter called there starts a second pass, so every reader of the written value shows a stale frame. Dev builds with attribution report `[EFFECT_RELAY_TEAR]`, or `[EFFECT_WRITES_OWN_SOURCE]` when the effect writes something it reads.
2. **Avoid `createEffect` and its variants.** That covers `createRenderEffect`, `createTrackedEffect` (deprecated) and `createReaction`. Before writing one, find the derivation in the table below.
3. **Keep `createEffect` for the imperative boundary.** Use it only when a settled value must drive something Solid does not own: a third-party widget, a subscription, telemetry or a browser API with no JSX form.

## What to use instead

| The effect would | Use |
| --- | --- |
| Compute a value from other state | A plain function read in JSX, or `createMemo` when several readers share it or it needs an equality check |
| Fetch data and store the result | An async memo: `createMemo(() => api.get(id()))`, or `createStore(fn, seed)` for a list or tree |
| Reset a local copy when its source changes | `createSignal(() => props.value)` or `createStore(() => props.value, seed)` |
| React to a click, submit or other interaction | The event handler, or an `action` for async work |
| Run setup once after render | `onSettled(() => { setup(); return cleanup; })` |

```tsx
// Avoid: the subtotal is one flush behind the cart
const [subtotal, setSubtotal] = createSignal(0);
createEffect(
  () => cart.items.reduce((sum, item) => sum + item.price * item.quantity, 0),
  total => setSubtotal(total),
);

// Prefer: derive it where it is read
const subtotal = () => cart.items.reduce((sum, item) => sum + item.price * item.quantity, 0);
```

```tsx
// Avoid: a copy of a prop kept in step by an effect
const [draft, setDraft] = createSignal(props.value);
createEffect(() => props.value, value => setDraft(value));

// Prefer: a writable derivation that resets when props.value changes
const [draft, setDraft] = createSignal(() => props.value);
```

## When an effect is right

Read every input in the compute function. The effect function is untracked, so a read there never re-runs the effect.

Declare the effect function at module level when you can, and pass everything it needs through the compute function's return value. A module-level function cannot close over the component's signals, props or setters. It can only use what the compute function tracked and handed over, so an untracked read or a stray state write becomes impossible instead of a review finding.

```ts
// Module level: sees only its arguments
function syncTitle({ title, unread }: { title: string; unread: number }) {
  document.title = unread > 0 ? `(${unread}) ${title}` : title;
}

function Inbox(props: { title: string }) {
  createEffect(() => ({ title: props.title, unread: unreadCount() }), syncTitle);
  // ...
}
```

Keep the effect function inline only when it needs something that cannot pass through the compute value, and still read every reactive input in the compute function.

One write is allowed: a callback the effect or `onSettled` registers, such as a `ResizeObserver`, a socket listener or a media query listener, may write a signal. That write records a new input from outside the graph. It does not copy a value the graph already has.

## Check before adding an effect

1. Can the value be computed in JSX or a function? Derive it.
2. Is it async data? Return the promise from a memo or a `createStore` function.
3. Is it a local edit of a reactive source? Use `createSignal(fn)` or `createStore(fn, seed)`.
4. Did an interaction cause it? Do the work in the handler or an `action`.
5. Is it one-time setup after render? Use `onSettled`.
6. Does a settled value drive a system Solid does not own? Only then use `createEffect`.

## Related

- `node_modules/solid-js/skills/reactivity-diagnostics/SKILL.md` maps each diagnostic code to its fix.
- The Solid docs guide "Avoid unnecessary effects" covers each case with a runnable example.
- `async-boundaries` covers where the `Loading` and `Errored` boundaries go for async memos.
