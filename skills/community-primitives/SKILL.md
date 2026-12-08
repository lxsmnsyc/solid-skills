---
name: community-primitives
description: Use Solid Primitives (@solid-primitives/*, primitives.solidjs.community) in a Solid 2.0 app instead of hand-writing wrappers for browser APIs. Covers which packages support Solid 2.0, the make/create/use naming, passing element refs as accessors, server fallbacks and hydration, makePersisted cleanup, and when core Solid or the router already covers the need. Use this skill whenever the code needs an event listener, observer (resize, intersection, mutation), media query, local storage, timer, debounce or throttle, keyboard or pointer input, clipboard, geolocation, or other browser API inside a component, when a createEffect only adds and removes a listener, or when the user mentions solid-primitives, even if they do not name a package.
---

# Community primitives

Solid Primitives is the community library of small packages for Solid. Each package wraps one browser API or pattern, owns its effect and cleanup, and handles the server render. Reach for one before writing `createEffect` plus `addEventListener`, an observer or a timer by hand.

The full list of packages is in [references/catalog.md](references/catalog.md). Docs for a package are at `https://primitives.solidjs.community/package/<name>`.

## Install the Solid 2.0 line

```sh
npm install @solid-primitives/event-listener
```

- The `latest` tag of every published package peers on `solid-js` `^2.0.0` and `@solidjs/web` `^2.0.0`. Do not install the `solid-1` tag.
- `@solid-primitives/fetch` and `@solid-primitives/resource` still peer on Solid 1.x. Do not use them. Fetch with an async memo or a router `query` instead (`reactivity`, `router-data`).
- `dismissable`, `floating` and `post-message` are in the repo but not on npm.
- Check `peerDependencies` in the installed `package.json` when adding a package the catalog does not list.

## Read the types, not only the README

Some README examples still show APIs Solid 2.0 removed, such as `onMount`. Take signatures from the installed `dist/*.d.ts` and translate any removed API with the `solid-2.0` skill from `solid-js`. `onMount` becomes `onSettled`.

## Naming

| Prefix | Meaning |
| --- | --- |
| `make*` | Not reactive. Runs once, removes itself when the owner is cleaned up, and often returns a function to clear it early. |
| `create*` | Reactive. Takes accessors, re-applies when they change, returns an accessor or a read-only store. |
| `use*` | A shared `create*` in a singleton root. Every caller reads the same instance, such as `useWindowSize` or `usePrefersDark`. |

Pick `create*` when an input changes over time, `make*` when it is fixed, and `use*` for global state many components read.

## Element targets

A ref runs before the element is in the document. Assign it to a variable and pass the target as an accessor. The primitive attaches in an effect after mount.

```tsx
import { createEventListener } from '@solid-primitives/event-listener';
import { createElementSize } from '@solid-primitives/resize-observer';
import { createSignal } from 'solid-js';

function Panel() {
  let el!: HTMLDivElement;
  const [clicks, setClicks] = createSignal(0);
  const size = createElementSize(() => el);

  createEventListener(() => el, 'click', () => setClicks(n => n + 1));

  return (
    <div ref={el}>
      {clicks()} clicks, {size.width ?? 0}px wide
    </div>
  );
}
```

- Pass `() => el`, not `el`. A plain element is read once, before the ref is assigned.
- Do not store the element in a signal from the ref callback. A ref runs inside the render, and a signal write there throws in dev.
- `createEventListener` has no return value. To remove a listener, set a reactive `type` to `[]`, or end the owner.

## Server and hydration

Primitives that read browser state return a fallback on the server, then switch to the real value after hydration. The server markup and the first client render match.

```tsx
import { createMediaQuery } from '@solid-primitives/media';

const isWide = createMediaQuery('(min-width: 768px)', false);
```

- The second argument is the server value. Pick the one most visitors will see, to keep the layout from jumping.
- `createElementSize` and `createElementBounds` return `null` sizes on the server and before the element exists. Handle `null`.

## Persisted state

`makePersisted` wraps a signal or store and writes it to storage on every set.

```tsx
import { makePersisted } from '@solid-primitives/storage';
import { createSignal, onCleanup } from 'solid-js';

function ThemeToggle() {
  const [theme, setTheme, , dispose] = makePersisted(createSignal('light'), {
    name: 'theme',
    hydrated: true,
  });
  onCleanup(dispose);

  return (
    <button onClick={() => setTheme(t => (t === 'light' ? 'dark' : 'light'))}>
      {theme()}
    </button>
  );
}
```

- Always give `name`. Without it the key is a generated id that changes between builds.
- Set `hydrated: true` in server-rendered apps. It restores the stored value after hydration, so the server markup matches.
- The fourth returned value is `dispose`. Cleanup is not automatic: register it with `onCleanup`.
- `merge: true` keeps new default keys when an older stored object lacks them.
- On the server there is no `localStorage`, and the call returns the signal unchanged. `cookieStorage` works on both sides: on the server it reads and writes the headers of `getRequestEvent()`.

## Debounce and throttle

```tsx
import { createDebounced } from '@solid-primitives/scheduled';
import { createSignal, isPending } from 'solid-js';

const [query, setQuery] = createSignal('');
const debounced = createDebounced(query, 300);
const waiting = () => isPending(() => debounced());
```

- `createDebounced` and `createThrottled` return accessors. Derive from them like any memo.
- While a value is held back, readers see the last value and `isPending` is `true`.
- `debounce` and `throttle` wrap a callback instead, for event handlers. Each has a `.clear()`.

## Core first

Do not add a package for what Solid 2.0 or the router already does:

- Data loading: async memos and `query`, not `async` or `graphql` helpers.
- Server-pushed values: `liveQuery` before `sse` or `websocket`, unless the source is outside the app.
- Stores: `createStore` and `createProjection` before `mutable` or `flux-store`.
- Sessions and auth cookies: the `auth` skill. `@solid-primitives/cookies` is for plain client preferences.
- Ids: `createUniqueId` from `solid-js`.

## Related

- `derived-state` says when an effect is the right tool. A primitive is that effect, already written.
- `hydration-safe-code` covers browser APIs during the server render.
- `solid-library` covers publishing a primitive of your own.
