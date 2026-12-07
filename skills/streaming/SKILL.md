---
name: streaming
description: Use streaming in Solid 2.0 apps. Place Loading boundaries so the server sends the layout first and streams slow regions after, order reveals with Reveal, stream data from async generator server functions, collect chunks with createProjection, render growing text by keyed blocks, and follow the cancellation contract between the browser, the server and upstream calls. Use this skill whenever building server rendering, slow regions, skeletons, AI or chat responses, logs, progress, event feeds or any server function that returns a stream in a Solid 2.0 app, even if the user does not say "streaming".
---

# Streaming

Solid streams in two places. The server render sends the HTML shell first and each `Loading` region when its data settles. Server functions can return async iterables that the client reads as they are produced.

## Server rendering

`start.renderMode: 'stream'` is the default (see `app-setup`). The shell carries everything outside the `Loading` boundaries. Each boundary's content follows in a later chunk.

1. **Keep the layout out of the boundaries.** Header, navigation, footer and fast content render outside any `Loading`, so the first chunk carries them.
2. **Wrap each slow region in its own `Loading`**, with a skeleton of the same size. The top boundary from `async-boundaries` stays. These are the tighter boundaries below it.
3. **Order reveals with `Reveal`.** Regions otherwise appear in the order their data lands, and the layout shifts as each one does.

   | Order | Use |
   | --- | --- |
   | `sequential` (default), with `collapsed` | Stacked regions. A region shows only after the ones above it, and only one skeleton is visible |
   | `together` | Regions that only make sense as a set |
   | `natural`, nested | Independent cards that take one position in an outer order |

   ```tsx
   <Reveal collapsed>
     <Loading fallback={<DetailSkeleton />}>
       <ProductDetail id={props.id} />
     </Loading>
     <Reveal order="natural">
       <Loading fallback={<CardSkeleton />}><Reviews id={props.id} /></Loading>
       <Loading fallback={<CardSkeleton />}><Recommendations id={props.id} /></Loading>
     </Reveal>
   </Reveal>
   ```

   A `Loading` joins the nearest `Reveal` present when it is created. A `Loading` nested inside another `Loading` is not a slot of the outer group.

## Data streams

4. **Pick the stream shape by what each value means.**

   | Each value | Use |
   | --- | --- |
   | Adds to what came before: tokens, log lines, events | An async generator `"use server"` function |
   | Replaces what came before: current state of a record or list | `liveQuery` (see `router-data`) |

   ```ts
   export async function* answer(question: string) {
     'use server';
     const text = check(QUESTION, question);
     const signal = getRequestEvent()?.request.signal;
     for await (const chunk of await model.stream({ prompt: text, signal })) yield chunk.text;
   }
   ```

5. **Collect chunks with `createProjection` and an async generator.** Each `yield` commits the draft writes made since the previous one. Read every input before the first `await` or `yield`, so a new input supersedes the old stream and closes it.

   ```tsx
   const reply = createProjection(
     async function* (draft: { text: string; done: boolean }) {
       const asked = question();
       draft.text = '';
       draft.done = !asked;
       yield;
       if (!asked) return;
       for await (const chunk of await answer(asked)) {
         draft.text += chunk;
         yield;
       }
       draft.done = true;
     },
     { text: '', done: true },
     { seedLoadingValue: true },
   );
   ```

   `seedLoadingValue: true` renders the seed while the first chunk is on its way. Without it, a surrounding `Loading` shows its fallback until then.

6. **Render growing content by blocks.** Split the text into finished blocks and one trailing block. Render the finished blocks in a `For` keyed by id, so each is rendered once. Only the trailing block re-renders per chunk. Sanitize any HTML built from model output before passing it to `innerHTML`.

## Cancellation

7. **Follow the cancellation contract.**
   - The browser ends a stream by superseding the read, by a Stop control, or by closing the tab.
   - The server's `request.signal` then aborts, and the runtime calls `return()` on the generator, so its `finally` blocks run.
   - Forward the signal to the upstream call (a model, a database cursor) when the reader is the only consumer. Otherwise the upstream keeps working for nobody.
   - Do not forward it for a durable job, such as a report saved to the user's account. Start that job with an action, store its output on the server, expose progress as a live source, and make Stop a second action.
   - A hand-written Node server must abort the request when the socket closes. The plugin's dev server and Nitro do this already.
8. **Catch the abort.** For an explicit Stop, call the function through `invoke(fn, { signal }, ...args)` from `@solidjs/web/server-functions`. Catch the rejection and rethrow only when `!controller.signal.aborted`, so a Stop keeps the text so far instead of showing the `Errored` fallback.

## Related

- `async-boundaries` covers the required top boundary.
- `server-functions` covers argument validation, which applies to streaming functions too.
- `router-data` covers `liveQuery`.
