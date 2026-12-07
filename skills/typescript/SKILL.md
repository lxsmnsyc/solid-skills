---
name: typescript
description: Type a Solid 2.0 app correctly. Set tsconfig for the @solidjs/web JSX runtime, type props, children and refs, type routes with defineFileRoute, RouteProps and typed search schemas, type context, stores and async memos, and add the ambient references for boundary modules, @solidjs/image and virtual:solid-env. Use this skill whenever writing or fixing TypeScript types, tsconfig, .d.ts files or type errors in a Solid 2.0 app, even if the user only reports a red squiggle.
---

# TypeScript

Solid 2.0 types come from `solid-js` (renderer-neutral) and `@solidjs/web` (DOM `JSX`). Exact signatures are in `node_modules/solid-js/skills/solid-2.0-cheatsheet/SKILL.md`. This skill holds only what is easy to get wrong.

## tsconfig

```json
{
  "compilerOptions": {
    "jsx": "preserve",
    "jsxImportSource": "@solidjs/web",
    "strict": true
  },
  "include": ["src", "env.ts", "solid-env.d.ts", "file-routes.d.ts"]
}
```

- **`jsx: "preserve"`** leaves JSX to the Solid compiler in the Vite plugin.
- **`jsxImportSource: "@solidjs/web"`**, not `solid-js`. `solid-js` has no `JSX` namespace.
- **Keep generated and ambient files in `include`.** `solid-env.d.ts` is written next to `env.ts` and must be inside the program.

## Ambient references

Put ambient references in `src/env.d.ts`, not in an `env.d.ts` at the project root. TypeScript skips a `.d.ts` file that shares its name with a `.ts` file, and the root already holds `env.ts`.

```ts
// src/env.d.ts
/// <reference types="@solidjs/vite-plugin/boundary-modules" />
/// <reference types="@solidjs/image/env" />
```

- **`boundary-modules`** declares `server-only` and `client-only`. Add it when any module imports them.
- **`@solidjs/image/env`** declares `?image` and `?image-url` imports. Add it when the app uses `@solidjs/image`.
- **`virtual:solid-env/server` and `virtual:solid-env/client`** get types from the generated `solid-env.d.ts`, inferred from the Standard Schema validators in `env.ts`. Do not write them by hand.
- **Custom elements and other `JSX` additions** go in a module file (with `export {}`) that does `declare module '@solidjs/web' { namespace JSX { ... } }`. Never augment `solid-js`.

## Components

- **Never destructure `props`.** It type-checks and breaks reactivity.
- **Children**: `ParentProps<P>` for optional children, `FlowProps<P, C>` for required children of type `C`, `VoidProps<P>` for none.
- **`JSX.Element`** comes from `@solidjs/web`. Use `Component<P>` only when the component is a value (a map entry, `lazy`, `dynamic`).
- **Forward element props** with `JSX.ButtonHTMLAttributes<HTMLButtonElement>` and split them with `omit` and `merge`, not spread or destructuring.
- **Pass values, not accessors.** `<Results query={query()} />` is reactive. Type a prop `Accessor<T>` only when the child needs the function.
- **Refs**: declare `let el!: HTMLInputElement` and read it only in handlers or `onSettled`. A forwarded ref prop is `Ref<T>`.
- **Events**: read `event.currentTarget`, which is typed as the element the handler is on.
- **Generic arrow components** in `.tsx` need a trailing comma: `<T,>(props: ...) =>`.

## Signals, memos and stores

- **An async memo's accessor has the resolved type.** `createMemo(async () => getProduct(id()))` gives `() => Product`, not `() => Promise<Product>`. Read it under a `Loading` boundary. Do not type it as a promise or add `| undefined` for the pending state.
- **`createSignal<T>()` includes `undefined`.** A function passed to a setter is an updater. Store a function with `set(() => fn)`.
- **`Store<T>` is `T`.** A store passes anywhere the plain type is expected. `createStore(seed)` seeds must be a complete `T`.
- **`createStore(async () => ...)`** is typed by the function's return value and takes object roots only.
- **Context**: type the default, or use `createContext<T>()` and throw in a `useX` helper when the provider is missing, so consumers get `T`, not `T | undefined`.

## Routes

Use the `RouteProps` witness, not hand-written `params` types.

```tsx
// src/routes/search/[id].tsx
import { type RouteProps } from '@solidjs/router';
import { defineFileRoute } from '@solidjs/router/fs';
import * as v from 'valibot';

export const route = defineFileRoute('/search/:id', {
  search: v.object({ page: v.optional(v.pipe(v.unknown(), v.transform(Number)), 1) }),
  preload: ({ params }) => getResults(params.id),
});

export default function Results(props: RouteProps<typeof route>) {
  return <h1>{props.params.id}</h1>;
}
```

- **`defineFileRoute(pattern, config)`** takes the pattern string because the filename holds the real path. It types `params` in `preload` and validates `matchFilters`.
- **`RouteProps<typeof route>`** types `params`, and `data` from the `preload` return type. With a router instance in scope, use `RouteProps<typeof Router.paths.x>`.
- **`fileRoutes({ types: true })`** generates the declaration for `virtual:file-routes`. Without it `paths` is untyped. Keep the generated file in `include`.
- **Search** is a Standard Schema on the route (Valibot, Zod, ArkType). Read it with `useSearchParams(paths.x)`. Types flow into `paths.x({ q })` too. Do not cast raw strings.
- **Hand-written trees** wrap extracted arrays in `defineRoutes([...])`. A bare array widens paths to `string`.
- **`matchFilters: { id: int }`** types the param as `number` at `paths` call sites (`paths.posts(2)`). In `params`, in `preload` and at runtime the value is still a `string`.
- **Always build URLs with `paths`.** A wrong param type is a compile error.

## Related

- `router-setup` covers the router, file routes and `paths`.
- `app-setup` covers `env.ts`, boundary modules and start mode.
- `images` covers `@solidjs/image` imports.
- `async-boundaries` covers where async memos must sit.
