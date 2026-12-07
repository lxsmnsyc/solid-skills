---
name: og-images
description: Generate Open Graph and other dynamic images from JSX in a Solid 2.0 app with @solidjs/ogp. Wrap the image JSX in DynamicImage inside OpenGraph, Image or urlFromImage, pass an absolute origin, keep the arguments small and JSON-safe, write satori-compatible flexbox layout, and use a static image on sites without a runtime server. Use this skill whenever adding og:image tags, social share cards, link previews, generated banners or any image rendered from JSX on the server in a Solid 2.0 app, even if the user does not mention @solidjs/ogp.
---

# Open Graph images

`@solidjs/ogp` renders JSX to a PNG on the server. A compiler plugin moves the JSX inside `<DynamicImage>` into a GET server function. In the component, `<DynamicImage>` becomes the URL of that image, with the values the JSX reads sent as URL arguments.

## When it applies

The image is rendered on request, so the app needs a runtime server with server functions: the "server work" shape in `app-setup`. A prerendered static site has no server function endpoint. There, use a static share image imported with `?image-url` from `@solidjs/image`, written into the head with `useHead`.

## Setup

```ts
// vite.config.ts
import solid from '@solidjs/vite-plugin';
import { vitePlugin as ogp } from '@solidjs/ogp/unplugin';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [ogp(), solid({ start: true, ssr: true, serverFunctions: true })],
});
```

- Put `ogp()` before `solid()`. It rewrites `<DynamicImage>` before Solid compiles the JSX.
- The plugin only transforms files under `src/` by default. `<DynamicImage>` throws at runtime in a file it did not transform.

## Usage

```tsx
import { DynamicImage, OpenGraph } from '@solidjs/ogp';
import { env } from 'virtual:solid-env/client';

export default function Post(props: RouteProps<typeof route>) {
  const post = createMemo(() => getPost(props.params.id));
  return (
    <>
      <OpenGraph origin={env.VITE_SITE_URL}>
        <DynamicImage imageOptions={{ width: 1200, height: 630 }}>
          <div style={{ display: 'flex', width: '100%', height: '100%', 'align-items': 'center', padding: '64px', background: '#0f172a', color: 'white', 'font-size': '64px' }}>
            {post().title}
          </div>
        </DynamicImage>
      </OpenGraph>
      <article>{/* ... */}</article>
    </>
  );
}
```

| Wrapper | Output |
| --- | --- |
| `<OpenGraph origin={...}>` | An `og:image` meta tag in the head, through `useHead`. Renders nothing in the page |
| `<Image>` | An `<img>` showing the image |
| `urlFromImage(<DynamicImage>...</DynamicImage>)` | An accessor of the URL, for links, downloads or CSS |

## Rules

- **Absolute `origin`.** Crawlers need a full URL. Read the site URL from typed env (`virtual:solid-env/client`). Never hard-code `localhost`.
- **Size 1200 by 630** for Open Graph, set through `imageOptions`.
- **`imageOptions` is an inline object literal.** The compiler copies the literal into the server function. A variable is ignored and the defaults are used.
- **Small, JSON-safe arguments.** Every identifier, call and member expression in the JSX becomes a URL argument. Pass the title, a name or a count, never a whole record. Values must be strings, numbers, booleans, `null`, arrays or plain objects, and the whole URL must stay under 2000 characters.
- **No secrets in the JSX.** The arguments are visible in the page's HTML and in the image URL.
- **Synchronous content.** The JSX inside `<DynamicImage>` must render synchronously. Read async data in the component, where `async-boundaries` covers it, and pass the resolved value in.
- **Satori layout.** Images use satori, which supports a subset of CSS with flexbox only. Every element with more than one child needs `display: 'flex'`. `<DynamicImage>` needs at least one child element, not bare text.
- **Anyone can request any image.** The endpoint is public and takes its arguments from the URL. Keep the template so that any argument value renders an acceptable image, and keep the layout cheap to render.

## Without the compiler

For an API route or other server-only code, render directly with `createOpenGraphImage` from `@solidjs/ogp/server`. It returns a PNG `Response`.

```tsx
import { createOpenGraphImage } from '@solidjs/ogp/server';

export function GET() {
  return createOpenGraphImage(() => <div style={{ display: 'flex', 'font-size': '64px' }}>Hello</div>, {
    width: 1200,
    height: 630,
  });
}
```

Validate any input such a handler reads, as `server-functions` requires.

## Related

- `images` covers `?image-url` for static share images.
- `app-setup` covers typed env and which apps have a runtime server.
