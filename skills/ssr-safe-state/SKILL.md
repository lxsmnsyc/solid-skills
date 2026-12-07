---
name: ssr-safe-state
description: Keep shared state safe on a server-rendered Solid 2.0 app. Create app state in a provider function and share it with createContext, never in module scope, keep per-request identity on getRequestEvent().locals, keep constants at module level, and move state that belongs in the URL or on the server out of Solid state. Use this skill whenever adding shared or global state, a store, a signal, a context, a cart, a session or a current user to a Solid 2.0 app with ssr true, or when one visitor sees another visitor's data or a SERVER_WRITE warning appears, even if the user does not mention SSR.
---

# SSR-safe state

With `ssr: true`, the server loads each module once and every request renders with the same imported modules. A reactive object created at module scope is therefore one object for every visitor. The eslint rule `no-module-scope-reactive-primitive` (in `eslint-plugin-solid/configs/v2-strict`) catches part of this. The rules below cover what it cannot: providers, context design and request scoping.

## Where state lives

1. **Local state stays in the component** that renders it, as a signal or store.
2. **State shared by a subtree or the app lives in a provider.** It is created when the provider runs: once per browser tab, and once per request on the server.
3. **State that belongs in the URL** (search query, filter, sort, page) is read and written with `useSearchParams`. See the `router-setup` skill.
4. **State that belongs on the server** (catalog, orders, the session) stays behind a `query` or server function. The client holds a view, not a copy. See `router-data`.

## Never at module scope

On the server, `createStore(value)` returns the object itself and its setter mutates it in place. A write during one request is what the next request reads. Dev warns `[SERVER_WRITE]`.

```ts
// Avoid: one store for every request the server handles
export const [cart, setCart] = createStore({ items: [] as CartItem[] });

// Prefer: one store per provider instance
function createCart() {
  const [cart, setCart] = createStore({ items: [] as CartItem[] });
  return { cart, setCart };
}
```

A derivation that calls a server function fails sooner. It runs while the module loads, with no request in scope, and throws `Cannot call server function outside of a request`.

```ts
// Avoid: runs at module load
export const [cart] = createStore(() => getCart(), { items: [] as CartItem[] });
```

Inside `createCart()` the same line runs during a request, so it works.

A project without `ssr: true` has one module copy per tab, so module state looks safe there. It breaks when `ssr: true` is added. Use a provider from the start.

## Provider and context

1. **Create the state inside a function the provider calls.** Return the signals, store and actions together.
2. **In 2.0 the context object is the provider.** Write `<Ctx value={v}>`, not `Ctx.Provider`.
3. **Pass the store, the accessor or a function, not a snapshot.** `value={{ count: cart.items.length }}` is read once and never updates.
4. **Call the hook during component setup** and keep the result in a variable.
5. **Place the provider at the root of `App`** for app-wide state, or lower for a subtree.

```tsx
import { createContext, createStore, useContext, type ParentProps } from 'solid-js';

function createCart() {
  const [cart] = createStore(() => getCart(), { items: [] as CartItem[] });
  return { cart };
}

const CartContext = createContext<ReturnType<typeof createCart>>();

export function CartProvider(props: ParentProps) {
  return <CartContext value={createCart()}>{props.children}</CartContext>;
}

export function useCart() {
  return useContext(CartContext);
}
```

`useContext` throws `ContextNotFoundError` when no provider is above the caller and the context has no default.

## Per-request identity

The current user, session and tenant are never held in a module variable. Middleware sets them on the request event, and server code reads them there.

```ts
import { getRequestEvent } from '@solidjs/web';

export async function getCart() {
  'use server';
  const userId = getRequestEvent()?.locals.userId;
  return userId ? db.carts.forUser(userId) : { items: [] };
}
```

- Call `getRequestEvent()` while the request is in scope. It returns `undefined` outside one.
- Cookies come from `event.request.headers`, parsed with `parseCookieHeader`.
- A `query` that reads `locals` is correct for each customer because it runs per request.

## Constants

Constants are fine at module level. A category list, an `Intl.NumberFormat`, a validation schema and a `createContext` call hold no per-visitor state. Sharing one copy is the intent.

## Related

- `router-setup` covers typed search params for state in the URL.
- `router-data` covers `query`, server functions and revalidation for state on the server.
- `hydration-safe-code` covers values that differ between server and client.
- `derived-state` covers editable copies that reset with their source.
- `node_modules/solid-js/skills/solid-2.0/SKILL.md` is the official Solid 2.0 reference.
