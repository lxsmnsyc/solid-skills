---
name: images
description: Render images in a Solid 2.0 app with @solidjs/image. Import local images with ?image, map remote images through image: and a CDN transformURL, render them with SolidImage, mark only the above-the-fold image eager, pass sizes for images narrower than the viewport, pick a preview type, and use ?image-url where one file URL is needed. Use this skill whenever adding, rendering, optimizing or reviewing images, photos, thumbnails, hero images, galleries, avatars or CSS background images in a Solid 2.0 app, even if the user does not mention @solidjs/image.
---

# Images

Use `@solidjs/image` for every raster image in the app: photos, screenshots, thumbnails, hero images. `SolidImage` renders a responsive `<picture>` that reserves the aspect ratio, loads when the image nears the viewport, and shows a preview until it loads. The Vite plugin resizes and converts local images at build time.

Plain `<img>` stays fine for SVG icons and logos.

## Setup

```ts
// vite.config.ts
import solid from '@solidjs/vite-plugin';
import { imagePlugin } from '@solidjs/image/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [
    solid({ start: true, ssr: true }),
    imagePlugin({
      local: { sizes: [480, 800, 1200], output: ['avif', 'webp', 'jpeg'] },
    }),
  ],
});
```

```ts
// src/env.d.ts (a root env.d.ts is skipped when env.ts exists)
/// <reference types="@solidjs/image/env" />
```

```ts
// imported once, in the app root
import '@solidjs/image/style.css';
```

- The plugin needs Node 24 or newer. It uses `sharp`.
- Add `.image` to `.gitignore`. The dev server writes encoded files to `<publicDir>/.image`.
- Keep a widely supported format, such as `jpeg`, in `output`. The `<img>` falls back to it for browsers that read none of the others.

## Local images

Import with `?image` and spread the result into `SolidImage`.

```tsx
import { SolidImage } from '@solidjs/image';
import hero from '../assets/hero.jpg?image';

<SolidImage {...hero} alt="A team reviewing a dashboard on a wall screen" />;
```

## Remote images

Import `image:` followed by a key, and map the key to CDN URLs in the plugin's `remote.transformURL`. The function may be async.

```ts
imagePlugin({
  remote: {
    transformURL(key) {
      return {
        src: { source: `https://cdn.example.com/${key}/1200.webp`, width: 1200, height: 800 },
        variants: [
          { path: `https://cdn.example.com/${key}/800.webp`, width: 800, type: 'image/webp' },
          { path: `https://cdn.example.com/${key}/400.webp`, width: 400, type: 'image/webp' },
        ],
      };
    },
  },
});
```

```tsx
import banner from 'image:home/banner';

<SolidImage {...banner} alt="..." />;
```

For URLs only known at runtime, such as user uploads, pass `src` and a `transformer` to `SolidImage` without the plugin. `width` and `height` only set the aspect ratio, so store them with the upload.

## Rules

- **`alt` on every image.** Describe what the image shows. Use `alt=""` only for decoration that adds no information.
- **One eager image per page.** Mark the largest image above the fold with `eager`. The server renders it in full and preloads it from the head. Leave every other image lazy. An eager image below the fold competes with the one that matters.
- **`sizes` for every image narrower than the viewport.** Without it the browser assumes full width and downloads a larger file than it needs: `sizes="(max-width: 600px) 100vw, 50vw"`.
- **`errorFallback` for images that can fail**: remote images, user uploads, anything behind a CDN key that can be deleted.
- **`fallback` must call its second argument.** The callback receives `(visible, onLoad)`. Call `onLoad` once the placeholder has mounted, for example from `onSettled`. The image is revealed only after both the image and the placeholder are ready. Leave `fallback` out when the preview is enough.
- **`rootMargin`** controls how early a lazy image loads (default `500px`). Raise it for long, fast-scrolling lists.

## Previews

| `placeholder` | Use |
| --- | --- |
| `true` (default) | A 20px image inlined as a data URL. Good for most photos |
| `{ type: 'blurhash' }` | A short string decoded in the browser. Smaller HTML for pages with many images. Install `blurhash` |
| `{ type: 'thumbhash' }` | Like BlurHash, and keeps transparency. Use for PNGs with alpha. Install `thumbhash` |

## One file URL: `?image-url`

Use `?image-url` where a single file is needed instead of a responsive image: a CSS background, a canvas, a static `og:image`.

```ts
import cover from './cover.jpg?width=1200&format=jpeg&image-url';
```

Put `image-url` last in the query, so the shipped types match.

## Related

- `og-images` covers generated Open Graph images.
- `components-jsx` covers relative asset URLs for files that do not go through this plugin.
