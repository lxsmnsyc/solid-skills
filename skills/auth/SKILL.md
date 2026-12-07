---
name: auth
description: Rules for authentication and authorization in a Solid 2.0 app. Check access in three places, because each covers a gap the others leave. Server functions read identity from the request event and refuse without it, start.middleware authenticates once and redirects whole sections, and a pathless layout route guards client navigation. Covers signed cookie sessions, sign in and sign out, redirecting back after sign-in, and the header for signed-in state. Use this skill whenever adding login, sessions, cookies, protected pages, a user account area, sign-out or an authorization check to a Solid 2.0 app, even if the user does not say "auth".
---

# Auth

Authentication says who the caller is. Authorization says what that caller may do. Solid supplies the request event, `locals` and response headers. It does not supply a session store, so pick a cookie or session library.

## Check access in three places

Each layer covers a way in that the others do not see. Keep all three.

| Layer | Covers | Does not cover |
| --- | --- | --- |
| Server function | Every call: page render, navigation, form post, `curl` | Which page renders |
| `start.middleware` | Full page requests, with a real redirect status | Client navigation and `/_server` calls |
| Pathless layout route | Client navigation | Direct calls to server functions |

1. **Read identity in every server function.** Take the user from `getRequestEvent()?.locals`, and refuse when it is missing. Never accept a user id as an argument. A caller controls every argument and no `locals` field.
2. **Authenticate once in middleware.** Read the session, set `locals`, and redirect whole sections on full page requests. A path prefix in middleware is not a permission. The function checks stay.
3. **Guard client navigation with a pathless layout route.** A navigation inside the router makes no page request, so middleware never sees it.

`server-functions` holds argument validation. Validate first, then authorize the specific record.

```ts
// Avoid: the browser names the user
export async function getOrders(userId: string) {
  'use server';
  return db.orders.forUser(userId);
}

// Prefer: the request event names the user
export async function getOrders() {
  'use server';
  const userId = getRequestEvent()?.locals.userId;
  if (!userId) throw redirect(paths['sign-in']());
  return db.orders.forUser(userId);
}
```

## Session cookie

- **Use a signed cookie library**, such as `@remix-run/cookie`, in a `server-only` module. `@solidjs/web` exports `parseCookieHeader` and `serializeCookie` for unsigned encoding only. They do not sign, rotate or revoke.
- **Store an id.** A signed cookie is readable by the browser. Keep `userId` in it and look up the rest on the server.
- **Set the attributes explicitly**: `httpOnly`, `secure`, `sameSite` and `maxAge`. Put an expiry in the payload too, because a client can replay an old cookie.
- **Take the secret from typed env** (`virtual:solid-env/server`). A list of secrets rotates: the first signs, all verify.
- **Write through the response.** Call `getRequestEvent().response.headers.append('set-cookie', ...)` before the response head commits. A later write throws in development and is reported and ignored in production.
- **A write does not change the read.** `getSession()` reads the request cookie, so it returns the old session after `setSession()` in the same request. Redirect, and the next request carries the new cookie.

## Middleware

Register the module with `start.middleware` (see `app-setup`). Order is array order, so the session reader comes first.

```ts
// src/middleware.ts
import type { StartMiddleware } from '@solidjs/vite-plugin';
import { createAPIHandler } from 'filesystem-routing/api';
import routes from 'virtual:file-routes';
import { getSession } from './server/session';
import { paths } from './router';

const attachUser: StartMiddleware = async (event, next) => {
  const session = await getSession();
  event.locals.userId = session?.userId;
  return next();
};

const requireAccount: StartMiddleware = (event, next) => {
  const url = new URL(event.request.url);
  if (url.pathname.startsWith('/account') && !event.locals.userId) {
    const target = paths['sign-in']({ next: url.pathname + url.search });
    return Response.redirect(new URL(target, event.request.url), 302);
  }
  return next();
};

export default [attachUser, requireAccount, createAPIHandler(routes)];
```

Each middleware receives `(event, next)`. The request is `event.request`, and `next()` takes no arguments.

Type the field by augmenting `RequestEventLocals` from `@solidjs/web`.

## Guard client navigation

Put the protected routes under a pathless layout. With file routes, pair a group file with its folder: `(account).tsx` and `(account)/orders.tsx`. Keep `sign-in.tsx` outside the group, or the guard redirects to itself.

The guard is a `query` over a server function that throws `redirect`. The layout reads it in a memo, so the navigation waits and the redirect replaces its target before anything paints.

```tsx
export const requireUser = query(async (next: string) => {
  'use server';
  const userId = getRequestEvent()?.locals.userId;
  if (!userId) throw redirect(paths['sign-in']({ next }));
  return db.users.find(userId);
}, 'require-user');

// src/routes/(account).tsx
export default function RequireUser(props: RouteSectionProps) {
  const user = createMemo(() => requireUser(props.location.pathname + props.location.search));
  return <Show when={user()}>{props.children}</Show>;
}
```

Do not navigate from an effect after the data arrives. The page paints first.

## Sign in and sign out

1. **Write both as form actions** (see `forms`). Sign-in checks credentials, calls `setSession`, then throws `redirect`. Sign-out clears the cookie and throws `redirect`. A mutation with no `revalidate` keys refetches every query, so the header updates.
2. **Return a bad login as a value**, or throw it through `markSafeError(new Error(...))` from `@solidjs/web`. Production replaces any other thrown `Error` with `Internal Server Error`.
3. **Redirect back with `next`.** The sign-in route declares it in its `search` schema (`next: v.optional(v.string(), '')`), so `paths['sign-in']({ next })` type-checks. The page reads `next` with `useSearchParams` and posts it in a hidden input.
4. **Validate `next` inside the server function.** The form value is caller-controlled. Accept one leading `/` only. Reject `//`, `/\` and `/sign-in`, and fall back to the account home.
5. **Show the right navigation** from one `query` that returns the user or `null`. Read it in a memo inside `Loading`, and render `Show` with a Sign in link as the fallback. A signed-out visitor is a normal state, so this query does not throw.

## Related

- `server-functions` validates every argument before the checks here.
- `forms` covers the sign-in form, inline errors and pending state.
- `router-data` covers `query`, revalidation and `redirect`.
- `router-setup` covers file routes, `paths` and typed search params.
- `app-setup` covers `start.middleware` and typed env.
