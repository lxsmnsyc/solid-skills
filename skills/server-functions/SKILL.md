---
name: server-functions
description: Rules for Solid 2.0 server functions ("use server") with @solidjs/vite-plugin. Validate every argument with a schema before anything else, keep authorization a separate check, register server runtime setup through serverFunctions.serverSetup, keep the same-origin CSRF check, and use server components only as an experimental feature. Use this skill whenever writing, reviewing or fixing a "use server" function, a mutation or action that calls the server, or server function configuration, even if the user does not mention validation or security.
---

# Server functions

A `"use server"` function compiles to an HTTP endpoint (`/_server` by default). The client calls it with serialized arguments. TypeScript types do not exist at runtime, and anyone can send a request to that endpoint with any body.

## Validate every argument first

1. **Treat every argument as untrusted input.** The parameter types describe what your client sends, not what arrives.
2. **Check every argument before anything else.** The first statements of the function validate each argument against a schema. Auth, database calls and other side effects come after.
3. **Use a Standard Schema library**, such as Valibot, Zod or ArkType. Keep the schemas and the check helper in a module that imports `server-only`.
4. **Bound every value.** Strings get a maximum length. Numbers are integers or finite and within a range. Arrays get a maximum length. Ids and enum-like values match a known pattern or list. An unbounded input lets a caller request unbounded work.
5. **Check the decoded values.** Arguments are decoded with seroval, so they can arrive as `Date`, `Map`, `Set`, typed arrays or other non-JSON types. The schema must reject types the function does not expect.
6. **Fail with a safe error.** On a failed check, throw an error whose message is safe to show the client. Do not echo the raw input.

```ts
// src/server/validate.ts
import 'server-only';
import * as v from 'valibot';

export const ID = v.pipe(v.string(), v.maxLength(64), v.regex(/^[\w-]+$/));
export const QUANTITY = v.pipe(v.number(), v.integer(), v.minValue(1), v.maxValue(99));

export function check<T>(schema: v.GenericSchema<unknown, T>, value: unknown): T {
  const result = v.safeParse(schema, value);
  if (!result.success) throw new Error(`Invalid input: ${result.issues[0].message}`);
  return result.output;
}
```

```ts
export async function addToCart(productId: string, quantity: number) {
  'use server';
  const id = check(ID, productId);
  const count = check(QUANTITY, quantity);
  const user = await requireUser();
  return db.cart.add(user.id, id, count);
}
```

## Validation and authorization are separate

Validation says the input has the right shape. It does not say the caller may do the action. Check the session and the caller's rights after validation, in the same function. One check never replaces the other.

## Configuration

- **Runtime setup.** Register server-side runtime configuration, such as the router's single-flight collector, in the module named by `serverFunctions.serverSetup`. The handler loads it before the first call. Registration that lives in the app graph loads only with the first page render, so the first mutation after a restart can run without it.

  ```ts
  // vite.config.ts
  solid({ start: true, ssr: true, serverFunctions: { serverSetup: './src/server-functions-setup.ts' } });
  ```

- **CSRF.** `@solidjs/web` accepts server function requests from the same origin only. To accept another trusted origin, list it in the setup module. Never turn the check off.

  ```ts
  // src/server-functions-setup.ts
  import { configureServerFunctionsServer } from '@solidjs/web/server-functions/server';

  configureServerFunctionsServer({ csrf: { origin: ['https://app.example.com'] } });
  ```

- **Server components (experimental).** `serverFunctions: { components: true }` lets a `"use server"` function return a component. Follow `node_modules/@solidjs/web/skills/server-components/SKILL.md` when writing one.

## Related

- `app-setup` covers when an app needs server functions and how it deploys.
- `derived-state` covers calling server functions from an `action` instead of an effect.
