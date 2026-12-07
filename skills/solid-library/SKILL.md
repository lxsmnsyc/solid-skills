---
name: solid-library
description: Publish a Solid 2.0 component library to npm so apps compile it for their own target (client, server or hydratable). Ship JSX source under a solid export condition built with tsc, list solid-js and @solidjs/web as peer dependencies, and add a compiled fallback with Vite library mode. Use this skill whenever creating, building, packaging or reviewing a Solid 2.0 library, its package.json exports, tsconfig or build script, or when a library fails during SSR or hydration, even if the user does not say "export condition".
---

# Solid library

Solid compiles JSX at build time, and the output differs for client, server and hydratable code. A library that ships only compiled code works in one of those targets. Ship the JSX source instead, and let each app compile it with its own settings.

## package.json

```json
{
  "name": "my-solid-lib",
  "type": "module",
  "files": ["dist"],
  "sideEffects": ["**/*.css"],
  "exports": {
    ".": {
      "types": "./dist/source/index.d.ts",
      "solid": "./dist/source/index.jsx",
      "import": "./dist/index.js"
    }
  },
  "scripts": {
    "build": "vite build && tsc -p tsconfig.build.json && cp src/*.css dist/source/"
  },
  "peerDependencies": {
    "@solidjs/web": "^2.0.0",
    "solid-js": "^2.0.0"
  }
}
```

- Put `solid` before `import`, so bundlers that know the condition pick the source.
- Give every subpath export, such as `"./button"`, its own `solid` entry.
- List `solid-js` and `@solidjs/web` as peer dependencies, never as dependencies. Two copies of Solid in one app break reactivity and context.
- Mark CSS files in `sideEffects` so bundlers keep them.

## Source build

`tsc` writes the JSX source and the type declarations in one step.

```jsonc
// tsconfig.build.json
{
  "compilerOptions": {
    "target": "ESNext",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "preserve",
    "jsxImportSource": "@solidjs/web",
    "declaration": true,
    "outDir": "dist/source",
    "rootDir": "src",
    "strict": true,
    "skipLibCheck": true
  },
  "include": ["src"]
}
```

- `jsx: "preserve"` keeps the JSX in the output.
- `tsc` does not copy CSS. Copy it next to the output in the build script. Compile Sass and other preprocessors to plain CSS first.

## Compiled fallback

Vite library mode builds the `import` entry for tools that do not know the `solid` condition.

```js
// vite.config.js
import solid from '@solidjs/vite-plugin';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [solid()],
  build: {
    lib: { entry: 'src/index.tsx', formats: ['es'], fileName: 'index' },
    rolldownOptions: { external: [/^solid-js(\/|$)/, /^@solidjs\/web(\/|$)/] },
  },
});
```

- Keep `solid-js` and `@solidjs/web` external so they are not bundled.
- This output is client DOM code. It cannot render on the server or hydrate.
- Library mode writes imported CSS to `dist/index.css` and does not import it from the code. Document that users must import it.

## Using the library

An app with `@solidjs/vite-plugin` needs no configuration. The plugin adds the `solid` condition and excludes packages with a `solid` export from dependency pre-bundling. This also works for a workspace package in a monorepo.

## Related

- `components-jsx` covers `lazy` and `clientOnly`, which a library may export.
