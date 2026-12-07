---
name: components-jsx
description: Rules for Solid 2.0 components and JSX with @solidjs/vite-plugin. Code-split components that are not shown on first render with lazy, render components that use browser-only libraries with clientOnly, write CSS module classes and asset URLs so the compiler can inline them, and compare against the Babel compiler when output looks wrong. Use this skill whenever writing, reviewing or fixing Solid 2.0 components, dialogs, tabs, routes, charts, maps, editors or other widgets that touch window or the DOM, imports of browser-only libraries, CSS modules or image paths in JSX, even if the user does not mention code splitting.
---

# Components and JSX

## Code splitting with `lazy`

Use `lazy` from `solid-js` for any component the first render does not show:

- dialogs, drawers, popovers and menus,
- tabs other than the open one,
- content behind a `<Show>` or `<Match>` that starts false,
- route components.

```tsx
import { lazy } from 'solid-js';

const SettingsDialog = lazy(() => import('./SettingsDialog'));
const Billing = lazy(() => import('./pages'), { export: 'Billing' });

<button onPointerEnter={() => SettingsDialog.preload()} onClick={() => setOpen(true)}>
  Settings
</button>;
```

- The component suspends while its code loads. Keep it inside a `Loading` boundary, which `async-boundaries` already requires.
- Call `.preload()` when the open can be predicted: hover, focus, or a route the user is about to visit.
- The component must be the module's default export, or name it with `{ export: 'Name' }`. Do not pick an export at runtime inside the import function, because hydration cannot resolve it.
- A `lazy` component still renders on the server and hydrates.

## Browser-only code with `clientOnly`

Use `clientOnly` from `@solidjs/web` for a component that uses a library that touches `window`, `document` or layout: charts, maps, rich text editors, canvas and WebGL widgets.

```tsx
import { clientOnly } from '@solidjs/web';

const Chart = clientOnly(() => import('./Chart'));

<Chart fallback={<div class="chart-placeholder" />} data={data()} />;
```

- The server renders only `fallback`. The component and its import never run on the server.
- The client shows `fallback` until the import loads and the tree has mounted, then swaps in the component. Hydration cannot mismatch.
- `clientOnly` does not suspend, so it does not need a `Loading` boundary.
- Give `fallback` the size of the final component, so the layout does not move when it swaps.
- The import starts when the module loads. Pass `{ lazy: true }` to start it at first render instead, for a component that is rarely shown.
- Never import a browser-only library at the top of a module that the server renders. Moving the call into `onSettled` does not help, because the import itself still runs on the server. Put the component behind `clientOnly`.

## JSX the compiler can inline

- **CSS module classes.** Write `class={styles.button}`, a template literal of classes, or a named import directly in the attribute. The build inlines these as strings in the template. A class built in a helper function becomes a runtime effect.
- **Asset URLs.** Use a relative path such as `<img src="./logo.png" />` for files next to the component. The plugin turns it into an import, so the file is bundled with a hashed name and follows `base`. A path starting with `/` names a file in `public/`.
- **Compiler output.** The native compiler is the default. When its output looks wrong, build once with `compiler: 'babel'` and compare. The difference between the two is the bug report for `@solidjs/compiler`.

## Related

- `async-boundaries` covers the `Loading` boundary that `lazy` needs.
- `node_modules/solid-js/skills/solid-2.0/SKILL.md` covers props, control flow and other JSX rules.
