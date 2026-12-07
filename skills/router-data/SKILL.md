---
name: router-data
description: Load and change data in a Solid 2.0 app with @solidjs/router 2.x. Wrap every read in query, start reads from route preload functions, use liveQuery for server-pushed state, mutate through formAction or a direct server function call, name revalidation keys on every mutation, mark non-mutating POST calls, and show optimistic state with createOptimisticStore. Use this skill whenever fetching data for a route, writing a query, a preload function, a form, a mutation, a redirect, optimistic UI or revalidation in a Solid 2.0 app, even if the user does not mention the router.
---

# Router data

The router adds a data layer on top of Solid's async memos and server functions. Reads go through `query`. Writes go through server functions, and the router applies their revalidation and redirects.

## Reads: `query`

Wrap every read in `query` with a key.

```ts
import { query } from '@solidjs/router';

export const getPost = query(async (id: string) => {
  'use server';
  const postId = Number(check(POST_ID, id));
  return db.posts.get(postId);
}, 'posts');
```

Route params arrive as strings, even with `matchFilters: { id: int }`. Take the param as a `string`, validate its pattern, then convert it (`POST_ID = v.pipe(v.string(), v.regex(/^[1-9][0-9]{0,9}$/))`).

A query:

- runs once per set of arguments within a server request,
- keeps a 5-second preload cache in the browser, so a link preload and the route share one fetch,
- serves back and forward navigation from cache for up to 5 minutes,
- refetches by key when a mutation revalidates it,
- turns a `"use server"` function into a GET request, so it is never treated as a mutation.

Read a query with Solid primitives, inside the `Errored` and `Loading` boundaries `async-boundaries` requires:

```tsx
const post = createMemo(() => getPost(props.params.id));
const comments = createProjection(() => getComments(props.params.id), [], { key: 'id' });
```

- Use `createMemo` for a value, and `createProjection` for a list or tree whose items should keep their identity across refetches.
- Do not call a query in an effect or store its result in a signal. See `derived-state`.
- A server function read that cannot be a `query` is wrapped in `GET(fn)` from `@solidjs/web/server-functions`.

## Start reads in `preload`

A route's `preload` function calls the queries the page reads, so data loads in parallel with the page's code instead of after it renders.

```tsx
export const route = defineFileRoute('/posts/:id', {
  matchFilters: { id: int },
  preload: ({ params }) => {
    void getPost(params.id);
    void getComments(params.id);
  },
});
```

- Call every query the page and its layouts read on first render.
- `intent` tells why it ran: `"initial"`, `"navigate"`, `"native"` (back or forward) or `"preload"` (a link preload). Skip expensive work when `intent === "preload"` if the route should only warm code.

## Server-pushed state: `liveQuery`

Use `liveQuery` for state the server pushes: chat, feeds, presence, progress. The function is an async generator that yields the full current state, first right away and then on every change. It does not yield events.

```ts
export const getMessages = liveQuery(async function* (room: string) {
  'use server';
  const id = check(ROOM_ID, room);
  yield await db.messages.list(id);
  for await (const _ of db.messages.watch(id)) yield await db.messages.list(id);
}, 'messages');
```

Read it like a query. Show connection state with `getMessages.status(room)`.

## Writes

Every POST server function call counts as a mutation. With no `revalidate` keys, the server reloads the current page's data and the client refetches every query on screen.

- **Name the keys a mutation changed.** Return `respond(value, { revalidate: getPost.keyFor(id) })`, or `getPost.key` for every entry of that query.
- **Mark POST calls that change nothing.** Logging and search-as-you-type return `respond(value, { revalidate: '' })`.
- **Redirect** with `throw redirect(paths.posts(id))`. `redirect` and `respond` come from `@solidjs/web`.

### Forms: `formAction`

Use `formAction` for every form that submits data.

```tsx
import { formAction } from '@solidjs/router';

export const deletePost = formAction(async (id: string) => {
  'use server';
  const postId = Number(check(POST_ID, id));
  await db.posts.delete(postId);
  throw redirect(paths.posts());
});

<form action={deletePost.with(props.params.id)} method="post">
  <button type="submit">Delete</button>
</form>;
```

- Always set `method="post"`.
- Pass typed arguments with `.with(...)` instead of hidden inputs.
- The form also posts when scripts are off. The result reaches submission state through a one-time cookie.
- The form gets `aria-busy="true"` until the result is on screen. Style the busy state with CSS on `form[aria-busy]`.
- A `formAction` that is not a server function needs a stable name: `formAction(fn, 'save-draft')`.

### Writes outside a form

Call the server function directly, or wrap it in `action` from `solid-js` when the write has optimistic state or several steps. The router applies its revalidation and redirect either way. Do not use `useAction`, and do not import `action` from `@solidjs/router`.

## Optimistic state and results

- **Optimistic UI**: `createOptimisticStore(() => getTodos(), [])` from `solid-js`, written from `.onSubmit(...)` on the form action. The optimistic value is dropped when the submission settles.
- **Results and errors**: `useSubmissions(action)` lists settled submissions with `result`, `error`, `retry()` and `clear()`. Return values for expected outcomes, such as validation messages. Reserve thrown errors for failures.
- **In-progress state**: read `isPending` or the optimistic store. `useSubmissions` holds only finished submissions.

## Single-flight mutations

Register the flight data collector so a mutation's response also carries the refreshed route data in the same round trip:

```ts
// src/server-functions-setup.ts, named by serverFunctions.serverSetup
import { configureServerFunctionsServer } from '@solidjs/web/server-functions/server';
import { createFlightDataCollector } from '@solidjs/router/server';
import { Router } from './router';

configureServerFunctionsServer({ collectFlightData: createFlightDataCollector(Router) });
```

## Related

- `server-functions` requires validating every argument, as the examples above do with `check`.
- `router-setup` covers route files, `paths` and preload strategies.
- `async-boundaries` covers the boundaries around query reads.
