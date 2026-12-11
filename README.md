# solid-skills

Skills for Claude Code and other agents that support the Agent Skills format, for writing SolidJS 2.0 code.

## Skills

- [`derived-state`](skills/derived-state/SKILL.md): never write state from an effect. Use a function, memo, async memo, writable derivation, action or `onSettled` before `createEffect`.
- [`reactivity`](skills/reactivity/SKILL.md): rules the linter and dev diagnostics cannot check, such as reading inputs before the first `await`, avoiding waterfalls and cancelling superseded work.
- [`async-boundaries`](skills/async-boundaries/SKILL.md): treat every derived value as able to suspend, and wrap the output of each component that declares async state in `Errored` and `Loading`.
- [`streaming`](skills/streaming/SKILL.md): send the layout first and stream slow regions, order reveals with `Reveal`, stream data from async generator server functions, and follow the cancellation contract.
- [`ssr-safe-state`](skills/ssr-safe-state/SKILL.md): create shared state in providers and keep per-request identity on the request event, so server renders never share state between visitors.
- [`hydration-safe-code`](skills/hydration-safe-code/SKILL.md): keep browser APIs and per-run values out of the server render, avoid markup the browser rewrites, and read hydration warnings.
- [`app-setup`](skills/app-setup/SKILL.md): set up an app with `@solidjs/vite-plugin` start mode, `@solidjs/router` and Nitro, and pick between SSR with a server, prerendered static pages and a client-rendered app.
- [`server-functions`](skills/server-functions/SKILL.md): validate every argument of a `"use server"` function before anything else, keep authorization separate, and keep the CSRF check.
- [`auth`](skills/auth/SKILL.md): check access in server functions, middleware and a pathless layout route, with signed cookie sessions and safe redirects back after sign-in.
- [`forms`](skills/forms/SKILL.md): post forms to validated server functions, show errors per field, show pending and optimistic state, and handle uncommitted inputs.
- [`router-setup`](skills/router-setup/SKILL.md): route with file routes and `@solidjs/router`, link with plain anchors and typed `paths`, and pick a preload strategy per route.
- [`router-data`](skills/router-data/SKILL.md): read through `query` and route `preload` functions, mutate through `formAction` or direct calls, and name the revalidation keys of every mutation.
- [`components-jsx`](skills/components-jsx/SKILL.md): code-split hidden components with `lazy`, render browser-only widgets with `clientOnly`, and write JSX the compiler can inline.
- [`images`](skills/images/SKILL.md): render raster images with `@solidjs/image`, with one eager image per page, `sizes` on narrow images and `?image-url` for single files.
- [`og-images`](skills/og-images/SKILL.md): generate Open Graph images from JSX with `@solidjs/ogp`, with small URL arguments, an absolute origin and satori-compatible layout.
- [`solid-library`](skills/solid-library/SKILL.md): publish a library as JSX source under a `solid` export condition, with Solid as a peer dependency.
- [`community-primitives`](skills/community-primitives/SKILL.md): use `@solid-primitives/*` packages on their Solid 2.0 line for browser APIs, with refs passed as accessors, server fallbacks and persisted state cleaned up.
- [`typescript`](skills/typescript/SKILL.md): tsconfig for `@solidjs/web`, typing props, routes, async memos and context, and the ambient references other skills need.
- [`observability`](skills/observability/SKILL.md): monitor production with `observe` builds, the client and server error hooks, records and OpenTelemetry, with redaction.
- [`testing`](skills/testing/SKILL.md): test with Vitest, flush before asserting, split client and server projects, and assert on re-runs with `@solidjs/diagnostics`.
- [`migration`](skills/migration/SKILL.md): move a Solid 1.x app to 2.0 in order, with a scan script for 1.x patterns and guides for the router, meta, Vite plugin and SolidStart.

Solid also ships skills inside its packages: `solid-2.0`, `solid-2.0-cheatsheet` and `reactivity-diagnostics` in `solid-js`, `server-components` in `@solidjs/web`, and `agent-loops` in `@solidjs/diagnostics`. The skills here point to them instead of repeating them.

## Install

As a Claude Code plugin:

```
/plugin marketplace add lxsmnsyc/solid-skills
/plugin install solid-skills@lxsmnsyc-solid-skills
```

Or copy a skill folder into `~/.claude/skills/` (all projects) or `.claude/skills/` (one project).

## Scope

The skills cover Solid 2.0 and hold rules for writing new code. The `migration` skill is the exception. It is the only one that names 1.x APIs.

## License

MIT
