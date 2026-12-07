---
name: router-setup
description: Set up routing in a Solid 2.0 app with @solidjs/router 2.x and file routes from filesystem-routing. Covers the one router instance, route files and layouts, typed paths, plain anchor links styled with aria-current and data-active, typed search params, API routes, and choosing a preload strategy per route. Use this skill whenever adding routing, a page, a layout, a link, navigation, search params, preloading or an API route to a Solid 2.0 app, even if the user does not mention the router.
---

# Router setup

Routing uses `@solidjs/router` 2.x with file routes from `filesystem-routing`. Always use file routes. Do not write a route config tree by hand.

## Configure

```ts
// vite.config.ts
import solid from '@solidjs/vite-plugin';
import { fileRoutes } from 'filesystem-routing/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [
    // `extensions` makes the plugin compile the `?pick=` route modules fileRoutes emits
    solid({ start: true, ssr: true, extensions: ['.jsx', '.tsx'] }),
    fileRoutes({ types: true }),
  ],
});
```

```tsx
// src/router.ts
import { createRouter, intentPreload } from '@solidjs/router';
import { fileRoutes } from '@solidjs/router/fs';
import { pageRoutes } from 'virtual:file-routes';

export const Router = createRouter({
  routes: fileRoutes(pageRoutes),
  preloadLinks: intentPreload(),
});

export const { paths } = Router;
```

```tsx
// src/App.tsx
import { Router } from './router';

export default function App() {
  return <Router>{props => <Layout>{props.children}</Layout>}</Router>;
}
```

- **One router per app**, created at module level. The same instance serves the client, every server request and tests. Never render a router inside another router.
- **`types: true`** generates a declaration that keeps route paths typed, so `paths` and the typed hooks work.
- The render-prop child is the root layout. It stays mounted. Put top-level navigation and context providers there.

## Route files

Route modules live in `src/routes`. A module with a default export is a page.

| File | Path |
| --- | --- |
| `index.tsx` | `/` |
| `about.tsx` | `/about` |
| `blog/[id].tsx` | `/blog/:id` |
| `blog/[[page]].tsx` | `/blog/:page?` |
| `docs/[...path].tsx` | `/docs/*path` |
| `(marketing)/about.tsx` | `/about`, inside the `(marketing)` group |
| `blog.tsx` | Layout for every route in `blog/`. It renders `props.children` |

Type each route with `defineFileRoute`. Its pattern string types `params` and `preload`, and `RouteProps<typeof route>` types the component's props.

```tsx
// src/routes/blog/[id].tsx
import { int, type RouteProps } from '@solidjs/router';
import { defineFileRoute } from '@solidjs/router/fs';

export const route = defineFileRoute('/blog/:id', {
  matchFilters: { id: int },
  preload: ({ params }) => getPost(params.id),
});

export default function Post(props: RouteProps<typeof route>) {
  const post = createMemo(() => getPost(props.params.id));
  return <h1>{post().title}</h1>;
}
```

- Page components are code-split automatically. Do not wrap them in `lazy` yourself.
- Use `matchFilters` (`int` and others) to reject URLs whose params have the wrong shape before the page runs.

## Hooks and the instance

- **Components use hooks**: `useParams`, `useLocation`, `useNavigate`, `useSearchParams`, `useIsRouting`. Hooks read the current session.
- **Import the instance only for `paths` or `Router.match(url)`.** Components that only need hooks never import `src/router.ts`, which keeps import cycles out.

## Links and paths

- **Use plain `<a>`.** There is no link component. The router handles same-origin clicks on anchors.
- **Build every URL with `paths`**: `<a href={paths.blog(post.id)}>`, `navigate(paths.about)`, `redirect(paths.login)`. A wrong segment or param type is a compile error, and `paths` adds the router's `base`. Never concatenate URL strings.
- **Style link state with CSS.** The router sets `aria-current="page"` on the exact match and `data-active` on exact or prefix matches. Add `links: pendingLinks` to the router only when the UI marks the link whose navigation is loading (`data-pending`). Use `useLinkState` only for a component that needs the state in code.
- **Link attributes**: `replace`, `noscroll`, `state`, `preload`, and `target` to opt out of router handling.

## Search params

Give the route a `search` Standard Schema. Read and write through `useSearchParams(paths.x)`, which returns parsed, typed values. Do not parse raw strings in the component.

```tsx
export const route = defineFileRoute('/search', {
  search: v.object({
    q: v.optional(v.string(), ''),
    page: v.optional(v.pipe(v.unknown(), v.transform(Number)), 1),
  }),
});
```

## Preloading per route

Nothing preloads unless the router or a link opts in. Decide per route from what a visit costs:

| Route | Choice |
| --- | --- |
| Has a `preload` function with cheap reads, likely to be clicked next | `intentPreload()` on the router (code and data on hover, focus or touch) |
| Heavy code, light data, often visited from on-screen links | `preload="viewport"` on those links, with `viewportPreload()` on the router (code only) |
| Main next step of a flow, such as the checkout from a cart | `preload="eager"` on that link, with `eagerPreload()` on the router |
| Expensive or side-effecting data, rarely visited | `preload="false"` on the link |

Combine strategies in an array: `preloadLinks: [viewportPreload(), intentPreload()]`. Use `usePreloadRoute` to preload from code, such as before opening a route in a dialog.

## API routes

With `fileRoutes({ httpMethods: true })`, uppercase exports (`GET`, `POST`, `PUT`, `DELETE`, `PATCH`) in a route module answer requests. Dispatch them from `start.middleware`:

```ts
// src/middleware.ts
import { createAPIHandler } from 'filesystem-routing/api';
import routes from 'virtual:file-routes';

export default [createAPIHandler(routes)];
```

Prefer server functions for calls from the app. Use API routes for callers outside the app: webhooks, auth providers, feeds and other public endpoints. Validate their input the same way `server-functions` requires.

## Related

- `router-data` covers `query`, `preload` functions, mutations and revalidation.
- `app-setup` covers start mode and the middleware option.
