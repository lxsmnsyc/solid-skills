---
name: testing
description: Test Solid 2.0 components and reactive code with Vitest and @solidjs/vite-plugin. Set the DOM environment explicitly, call flush() before asserting on reactive state, split client and server tests into Vitest projects, and use @solidjs/diagnostics to assert that reactive code re-runs only as expected. Use this skill whenever writing, configuring or fixing tests for Solid 2.0 code, components, stores, async memos, server functions or server rendering, even if the user does not mention Vitest.
---

# Testing

`@solidjs/vite-plugin` configures Vitest for Solid. It compiles tests for the client by default: DOM output, not hydratable, with browser export conditions. It adds `@testing-library/jest-dom` to `setupFiles` when the package is installed.

## Configure

The plugin does not set `test.environment`, and Vitest's default is `node`. Set it yourself.

```ts
// vite.config.ts
export default defineConfig({
  plugins: [solid()],
  test: {
    projects: [
      {
        extends: true,
        test: { name: 'client', environment: 'jsdom', include: ['src/**/*.test.tsx'] },
      },
      {
        extends: true,
        test: { name: 'server', environment: 'node', include: ['src/server/**/*.test.ts'] },
      },
    ],
  },
});
```

- **Client project.** `environment: 'jsdom'` or `'happy-dom'` for component tests.
- **Server project.** `environment: 'node'` (or `'edge-runtime'`) switches that project to the server build: server export conditions, SSR output and `isServer` true. Use it for server functions, sessions and `renderToString` tests.

## Write

- **Flush before asserting.** Writes apply on the next microtask. `setCount(1); count()` still returns the old value. Call `flush()` from `solid-js` after a write and before the assertion.
- **Own every computation.** Create signals, memos and effects inside `createRoot`, return what the test needs, and call `dispose` at the end, so nothing leaks into the next test.
- **Write outside the root.** A setter called inside the `createRoot` callback is a write in an owned scope and throws `[REACTIVE_WRITE_IN_OWNED_SCOPE]`.
- **Render components** with `@solidjs/testing-library` (the `next` tag for Solid 2.0). Query by role and label, as a user would find the element.
- **Async values.** Wait for the content to replace the `Loading` fallback with `findBy*` queries. Do not assert on the fallback disappearing at a fixed time.

```ts
import { createMemo, createRoot, createSignal, flush } from 'solid-js';

it('doubles the count', () => {
  const { doubled, setCount, dispose } = createRoot(dispose => {
    const [count, setCount] = createSignal(1);
    const doubled = createMemo(() => count() * 2);
    return { doubled, setCount, dispose };
  });
  setCount(2);
  flush();
  expect(doubled()).toBe(4);
  dispose();
});
```

## Assert on reactivity

`@solidjs/diagnostics` captures what the reactive graph did during a scenario. Use it to fail a test when code writes from an effect, re-runs more than it should, or recomputes unchanged values.

```ts
import { captureArtifact } from '@solidjs/diagnostics';
import '@solidjs/diagnostics/vitest';

const { artifact } = await captureArtifact(() => scenario(), { scenario: 'add-to-cart' });
expect(artifact).toHaveNoDiagnostics();
expect(artifact).toStayWithinRerunBudget(2, { scope: 'subtotal' });
```

`node_modules/@solidjs/diagnostics/skills/agent-loops/SKILL.md` covers the full set of loops and budgets.

## Related

- `derived-state` lists the patterns these assertions catch.
