---
name: forms
description: Rules for forms in a Solid 2.0 app with @solidjs/router 2.x. Post a formAction to a validated server function, return expected errors as values and show them per field, show pending state with aria-busy, show the saved value optimistically, validate live as a derivation, edit existing records with a writable derived store, and handle uncommitted inputs. Forms keep working without scripts. Use this skill whenever writing or reviewing a form, an input, field validation, an error message, a submit button state or an edit screen in a Solid 2.0 app, even if the user does not mention formAction.
---

# Forms

A form is a `<form method="post">` that posts to a server function through `formAction`. Build it in layers. Each layer sits on the same markup, and the form still posts without scripts. `router-data` holds the `formAction` basics, `.with(...)` and revalidation. This skill holds the form specifics.

## Post to a server function

1. **Take `FormData`.** A server function with one `FormData` argument receives a plain browser post. Pass `formAction(saveAddress)` to `action`, and set `method="post"`.
2. **Name every field.** An input with no `name` does not reach the server.
3. **Keep the function out of `src/routes`.** A file there that exports an uppercase method name becomes an API route. Use `src/data`.
4. **Validate on the server.** Browser attributes such as `required` are a convenience. Parse `Object.fromEntries(form)` with a schema, as `server-functions` requires, before anything else.
5. **Use `formAction` from `@solidjs/router`.** The `action` from `solid-js` has no URL and fails as a form attribute.

## Errors

1. **Return expected errors as values.** A failed field check is a normal result. Return `{ issues }` from the function and show it inline. The docs guide throws `respond({ issues }, { status: 400 })` for the same case, which arrives as `error`.
2. **Throw failures.** Throw a structured failure with `respond(value, { status })`, or throw `markSafeError(new Error(...))`. Production replaces any other thrown `Error` with `Internal Server Error`.
3. **Read the result with `useSubmissions`.** The latest settled record holds `result` or `error`. Read both, since a thrown `respond` value arrives as `error`.
4. **Show each message next to its field.** Set `aria-invalid` on the input and render the message in an element with `role="alert"`.
5. **Clear old records on a new submit**: `action.onSubmit(() => submissions.forEach(s => s.clear()))`.

```tsx
const submitAddress = formAction(saveAddress);

export default function AddressPage() {
  const submissions = useSubmissions(submitAddress);
  const issues = () => {
    const last = submissions.at(-1);
    const value = (last?.result ?? last?.error) as { issues?: AddressIssues } | undefined;
    return value?.issues ?? {};
  };
  return (
    <form method="post" action={submitAddress}>
      <label>
        Postal code
        <input name="postalCode" aria-invalid={issues().postalCode ? 'true' : undefined} />
      </label>
      <Show when={issues().postalCode}>{message => <p role="alert">{message()}</p>}</Show>
      <button type="submit">Save</button>
    </form>
  );
}
```

Without scripts, the runtime stores the thrown value in a one-time cookie and redirects back. The router records the same submission on the next render, so the messages still show.

## Pending and optimistic state

- **Pending.** The router sets `aria-busy="true"` on the form until the result is on screen. Style it in CSS and write no component code: `form[aria-busy] button[type='submit'] { opacity: 0.6; pointer-events: none; }`.
- **Optimistic value.** Read the list with `createOptimisticStore(() => getAddresses(), [])` and push the submitted fields from `submitAddress.onSubmit(form => ...)`. The overlay is dropped when the action settles. A failed save removes the row, so the inline error must explain why.
- **Revalidate** with `reload({ revalidate: getAddresses.key })` from `@solidjs/web` when the action should stay on the page.

## Live validation

Derive the message from the value. Do not set it from an effect.

```tsx
const [code, setCode] = createSignal('');
const message = createMemo(() => (code() === '' || /^[0-9]{5}$/.test(code()) ? undefined : 'Enter five digits'));

<input name="postalCode" value={code()} onInput={e => setCode(e.currentTarget.value)} aria-invalid={message() ? 'true' : undefined} />
```

Control only the fields that need feedback while typing. The rest stay uncontrolled, and the browser builds the `FormData` on submit. The server schema still runs on every field.

## Inputs are not strictly controlled

A bound `value` is written again whenever its binding re-runs: when another binding in the same template changes, when a spread re-runs, or when the source fires with an equal value. An edit the signal never saw is lost, and dev builds warn with `UNCOMMITTED_INPUT_OVERWRITTEN`.

1. **Type into a draft signal on `onInput`**, and commit it on `onChange` or submit.
2. **Write back a rejected edit.** When a handler refuses the input, set `e.currentTarget.value = accepted`. Do not use `equals: false`.
3. **Use `defaultValue` or `defaultChecked`** for an element that should stay uncontrolled.

## Edit an existing record

Give `createStore` a function and a seed. The draft follows the source and resets when the source changes, such as after a save and revalidation.

```tsx
function AddressForm(props: { address: Address }) {
  const [draft, setDraft] = createStore(() => props.address, { name: '', street: '', postalCode: '' });
  return <input name="name" value={draft.name} onInput={e => setDraft(d => { d.name = e.currentTarget.value; })} />;
}
```

Do not copy `props.address` into state from an effect. See `derived-state`.

## Related

- `router-data` covers `formAction`, `.with(...)`, revalidation and `createOptimisticStore`.
- `server-functions` covers argument validation.
- `auth` covers the sign-in form, `next` redirects and session checks.
- `derived-state` covers derivations and writable copies.
