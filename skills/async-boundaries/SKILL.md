---
name: async-boundaries
description: Where to put Loading and Errored boundaries in Solid 2.0. Treat every memo, plain function and prop as able to suspend, and wrap the whole output of any component that declares async state in Errored and Loading. Use this skill whenever writing, reviewing or fixing Solid 2.0 code (solid-js 2.x) that creates an async memo, a store from an async function, a lazy component, or that reads props or derived values, or when dev reports ASYNC_OUTSIDE_LOADING_BOUNDARY or REACTIVITY_HALTED, even if the user does not mention boundaries.
---

# Async boundaries

In Solid 2.0 any computation can return a promise, and a value derived from a pending value is pending too. A read of a pending value goes to the nearest `Loading` boundary. A thrown error goes to the nearest `Errored` boundary.

## Rules

1. **Assume every derived value can suspend.** That covers memos, plain functions built on them, and props. A prop such as `product={product()}` compiles to a getter, so the read happens wherever the child uses it. A value that is synchronous today can become async when its source changes. Never write code that relies on a value being ready.
2. **Put the top boundary right below the declaration.** A component that declares async state wraps its whole returned JSX in `Errored` and `Loading`. That pair is the top of the component tree below the declaration, so no read of that value can escape to an outer boundary or to the root.
3. **Add tighter boundaries lower down when the design wants them.** A lower `Loading` gives a smaller fallback for one pane. It adds to the top boundary and never replaces it.

```tsx
function ProductPage(props: { id: string }) {
  const product = createMemo(() => fetchProduct(props.id));

  return (
    <Errored fallback={(error, reset) => <PageError error={error()} onRetry={reset} />}>
      <Loading fallback={<PageSkeleton />}>
        <Layout>
          <Nav />
          <Loading fallback={<DetailSkeleton />}>
            <ProductDetail product={product()} />
          </Loading>
        </Layout>
      </Loading>
    </Errored>
  );
}
```

## What happens without a boundary

| Missing | Effect |
| --- | --- |
| `Loading` | The read reaches the root. `render()` holds back the whole initial mount until the value settles, so the page stays blank. Dev reports `ASYNC_OUTSIDE_LOADING_BOUNDARY` once. |
| `Errored` | The error halts the reactive system and nothing on the page updates again. Dev reports `[REACTIVITY_HALTED]`. |

## What counts as declaring async state

- `createMemo`, `createSignal(fn)` or `createProjection` whose function returns a promise or reads an async value.
- `createStore(fn, seed)` or `createOptimisticStore(fn, seed)` with an async function.
- A `lazy()` component, which suspends while its code loads.

A component that only receives a value through props does not need its own top boundary. The declaring component's boundary covers it. Add one there only for a tighter fallback.

## Notes

- After the first load, a `Loading` boundary keeps showing settled content while new data loads. Use `isPending(() => value())` for an in-progress indicator, and `<Loading on={key()}>` to show the fallback again for a new subject.
- `Errored`'s `reset` retries the failed computations. Keep a retry control in the fallback.
- For prerendered pages, `start.renderMode: 'async'` waits for every boundary so the HTML holds no fallbacks. See `app-setup`.

## Related

- `derived-state` covers async memos as the replacement for fetching in effects.
- `components-jsx` covers `lazy` and `clientOnly`.
