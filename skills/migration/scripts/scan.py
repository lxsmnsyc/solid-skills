#!/usr/bin/env python3
"""List Solid 1.x code that must change for Solid 2.0, grouped by migration phase.

Usage:
    python3 scan.py [ROOT] [--json]

ROOT defaults to the current directory. Each finding is either "fix" (the API
or syntax is gone in Solid 2.0) or "check" (the code may be fine, but its
behavior changed or the pattern often hides a 1.x idiom). The exit code is 1
when any "fix" finding remains, so the script doubles as a done check.
"""

import json
import os
import re
import sys

SKIP_DIRS = {
    "node_modules", ".git", "dist", "build", ".output", ".vinxi", ".nitro",
    ".solid", ".vercel", ".netlify", "coverage", ".turbo", ".cache",
}
SOURCE_EXTS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts"}

PHASES = {
    1: "dependencies and config",
    2: "imports and JSX types",
    3: "reactivity, effects and lifecycle",
    4: "stores and props helpers",
    5: "async data and transitions",
    6: "JSX, DOM and control flow",
    7: "router",
    8: "meta, SSR and SolidStart",
}

# (module, imported name) -> (phase, kind, message, reference)
IMPORT_RULES = {
    ("solid-js", "onMount"): (3, "fix", "onMount is gone; use onSettled (it can return cleanup)", "core.md#effects-and-lifecycle"),
    ("solid-js", "batch"): (3, "fix", "batch is gone; writes batch per microtask. Delete it, do not swap in flush", "core.md#writes-and-reads"),
    ("solid-js", "createComputed"): (3, "fix", "createComputed is gone; createMemo, split createEffect, or createSignal(fn)", "core.md#effects-and-lifecycle"),
    ("solid-js", "on"): (3, "fix", "on is gone; the effect compute function declares the dependencies", "core.md#effects-and-lifecycle"),
    ("solid-js", "onError"): (3, "fix", "onError is gone; use Errored or the effect error option", "core.md#errors"),
    ("solid-js", "catchError"): (3, "fix", "catchError is gone; use Errored or the effect error option", "core.md#errors"),
    ("solid-js", "observable"): (3, "fix", "observable is gone; push values out from a split createEffect", "core.md#external-sources"),
    ("solid-js", "from"): (3, "check", "from now returns an async iterable: createMemo(() => from(source))", "core.md#external-sources"),
    ("solid-js", "createDeferred"): (3, "check", "createDeferred now means an async memo that keeps its last answer; idle deferral and timeoutMs are gone", "core.md#removed-apis"),
    ("solid-js", "enableScheduling"): (3, "fix", "enableScheduling is gone; remove it", "core.md#removed-apis"),
    ("solid-js", "writeSignal"): (3, "fix", "writeSignal is gone; remove it", "core.md#removed-apis"),
    ("solid-js", "equalFn"): (3, "fix", "equalFn is renamed isEqual", "core.md#renames"),
    ("solid-js", "getListener"): (3, "fix", "getListener is renamed getObserver", "core.md#renames"),
    ("solid-js", "indexArray"): (6, "fix", "indexArray is gone; mapArray with { keyed: false }", "core.md#control-flow"),
    ("solid-js", "mergeProps"): (4, "fix", "mergeProps is renamed merge; undefined now overrides", "core.md#props-helpers"),
    ("solid-js", "splitProps"): (4, "fix", "splitProps is replaced by omit(props, ...keys)", "core.md#props-helpers"),
    ("solid-js", "createSelector"): (4, "fix", "createSelector is gone; createProjection or createStore(fn)", "core.md#stores"),
    ("solid-js", "createResource"): (5, "fix", "createResource is gone; async createMemo or createStore(fn) under Loading", "core.md#async-data"),
    ("solid-js", "startTransition"): (5, "fix", "startTransition is gone; holding the old page is the default now", "core.md#async-data"),
    ("solid-js", "useTransition"): (5, "fix", "useTransition is gone; isPending replaces its pending flag", "core.md#async-data"),
    ("solid-js", "resetErrorBoundaries"): (5, "fix", "resetErrorBoundaries is gone; Errored heals on its own or through reset", "core.md#errors"),
    ("solid-js", "Suspense"): (5, "fix", "Suspense is renamed Loading", "core.md#async-data"),
    ("solid-js", "SuspenseList"): (5, "fix", "SuspenseList is replaced by Reveal", "core.md#async-data"),
    ("solid-js", "ErrorBoundary"): (5, "fix", "ErrorBoundary is renamed Errored; the fallback gets an error accessor", "core.md#errors"),
    ("solid-js", "Index"): (6, "fix", "Index is gone; <For keyed={false}>", "core.md#control-flow"),
    ("solid-js", "createDynamic"): (6, "fix", "createDynamic is gone; dynamic(source) from @solidjs/web", "core.md#control-flow"),
    ("solid-js", "JSX"): (2, "fix", "solid-js has no JSX namespace; import JSX from @solidjs/web, or use Element from solid-js", "core.md#imports-and-jsx-types"),
    ("solid-js", "sharedConfig"): (8, "fix", "sharedConfig is not public; it lives in solid-js/internal for renderers only", "core.md#removed-apis"),
    ("solid-js", "$DEVCOMP"): (8, "fix", "$DEVCOMP is not public; it lives in solid-js/internal for tooling only", "core.md#removed-apis"),
    ("solid-js/store", "produce"): (4, "fix", "produce is gone; pass the draft function straight to the setter", "core.md#stores"),
    ("solid-js/store", "unwrap"): (4, "fix", "unwrap is renamed snapshot", "core.md#stores"),
    ("solid-js/store", "createMutable"): (4, "fix", "createMutable is gone; createStore with draft setters", "core.md#stores"),
    ("solid-js/store", "modifyMutable"): (4, "fix", "modifyMutable is gone; createStore with draft setters", "core.md#stores"),
    ("solid-js/web", "Dynamic"): (6, "check", "<Dynamic> is deprecated; hoist const C = dynamic(() => source)", "core.md#control-flow"),
    ("solid-js/web", "renderToStringAsync"): (8, "fix", "renderToStringAsync is gone; await renderToStream(() => <App />)", "core.md#ssr"),
    ("solid-js/web", "clearDelegatedEvents"): (6, "fix", "clearDelegatedEvents is gone; dispose the render root", "core.md#dom-and-events"),
    ("@solidjs/web", "Dynamic"): (6, "check", "<Dynamic> is deprecated; hoist const C = dynamic(() => source)", "core.md#control-flow"),
    ("@solidjs/router", "Route"): (7, "fix", "<Route> is gone; route objects in createRouter({ routes })", "router.md#create-the-router"),
    ("@solidjs/router", "Router"): (7, "check", "Router is now the instance createRouter returns, not a component with <Route> children", "router.md#create-the-router"),
    ("@solidjs/router", "HashRouter"): (7, "fix", "HashRouter is gone; createRouter({ history: hashHistory() })", "router.md#create-the-router"),
    ("@solidjs/router", "MemoryRouter"): (7, "fix", "MemoryRouter is gone; createRouter({ history: memoryHistory(url) })", "router.md#create-the-router"),
    ("@solidjs/router", "createMemoryHistory"): (7, "fix", "createMemoryHistory is gone; memoryHistory(url)", "router.md#create-the-router"),
    ("@solidjs/router", "A"): (7, "fix", "<A> is gone; plain <a> with Router.paths and state attributes", "router.md#links-and-navigation"),
    ("@solidjs/router", "Navigate"): (7, "fix", "<Navigate> is gone; useNavigate at setup or redirect from a query or action", "router.md#links-and-navigation"),
    ("@solidjs/router", "useCurrentMatches"): (7, "fix", "useCurrentMatches is renamed useRouteMatches", "router.md#links-and-navigation"),
    ("@solidjs/router", "createAsync"): (7, "fix", "createAsync is gone; createMemo(() => query(...))", "router.md#data"),
    ("@solidjs/router", "createAsyncStore"): (7, "fix", "createAsyncStore is gone; createProjection or createStore(fn)", "router.md#data"),
    ("@solidjs/router", "cache"): (7, "fix", "cache is renamed query", "router.md#data"),
    ("@solidjs/router", "action"): (7, "fix", "the router's action is renamed formAction", "router.md#mutations"),
    ("@solidjs/router", "Action"): (7, "fix", "the router's Action type is renamed FormAction", "router.md#mutations"),
    ("@solidjs/router", "useAction"): (7, "fix", "useAction is deprecated; call the server function directly", "router.md#mutations"),
    ("@solidjs/router", "useSubmission"): (7, "fix", "useSubmission is gone; aria-busy, an optimistic store and useSubmissions", "router.md#mutations"),
    ("@solidjs/router", "json"): (7, "fix", "json is gone; respond(data, init) from @solidjs/web", "router.md#mutations"),
    ("@solidjs/router", "redirect"): (7, "fix", "redirect moved to @solidjs/web", "router.md#mutations"),
    ("@solidjs/router", "reload"): (7, "fix", "reload moved to @solidjs/web", "router.md#mutations"),
    ("@solidjs/router", "RouteDefinition"): (7, "check", "a RouteDefinition[] annotation erases literal paths; use defineRoutes", "router.md#types"),
    ("@solidjs/meta", "MetaProvider"): (8, "fix", "MetaProvider is gone; delete the wrapper", "tooling.md#solid-meta"),
    ("@solidjs/meta", "MetaContext"): (8, "fix", "MetaContext is gone", "tooling.md#solid-meta"),
    ("@solidjs/meta", "renderTags"): (8, "fix", "renderTags is gone; the renderer writes head tags into <head>", "tooling.md#solid-meta"),
    ("@solidjs/meta", "useHead"): (8, "fix", "useHead moved to @solidjs/web and takes { tag, props, key? }", "tooling.md#solid-meta"),
}

# Store helpers and web runtime names keep their 1.x module key, so look them up
# again when the old import path was already rewritten.
for (_mod, _name), _rule in list(IMPORT_RULES.items()):
    if _mod == "solid-js/store":
        IMPORT_RULES[("solid-js", _name)] = _rule
    if _mod == "solid-js/web" and _name != "Dynamic":
        IMPORT_RULES[("@solidjs/web", _name)] = _rule

# Module specifiers that are gone. Matched as the whole specifier or a prefix.
MODULE_RULES = [
    ("solid-js/web", 2, "fix", "import from @solidjs/web", "core.md#imports-and-jsx-types"),
    ("solid-js/store", 2, "fix", "store APIs are exported from solid-js", "core.md#imports-and-jsx-types"),
    ("solid-js/h", 2, "fix", "import from @solidjs/h", "core.md#imports-and-jsx-types"),
    ("solid-js/html", 2, "fix", "import from @solidjs/html", "core.md#imports-and-jsx-types"),
    ("solid-js/universal", 2, "fix", "import from @solidjs/universal", "core.md#imports-and-jsx-types"),
    ("solid-js/jsx-runtime", 2, "fix", "JSX runtime belongs to the renderer: @solidjs/web/jsx-runtime", "core.md#imports-and-jsx-types"),
    ("solid-js/jsx-dev-runtime", 2, "fix", "JSX runtime belongs to the renderer: @solidjs/web/jsx-dev-runtime", "core.md#imports-and-jsx-types"),
    ("vite-plugin-solid", 1, "fix", "import solid from '@solidjs/vite-plugin'", "tooling.md#vite-plugin"),
    ("@solidjs/start", 8, "fix", "SolidStart does not run on Solid 2; move code into a start-mode target", "start.md"),
    ("vinxi", 8, "fix", "Vinxi is not part of a Solid 2 app; rewrite against Request and Response", "start.md"),
    ("nitropack", 8, "check", "SolidStart's Nitro runtime does not carry over; redesign this feature for the new host", "start.md#removed-framework-features"),
    ("h3", 8, "check", "H3 helpers from SolidStart do not carry over; use Request, Response and getRequestEvent", "start.md#middleware-and-api-routes"),
]

# Line patterns in source files: (id, regex, phase, kind, message, reference)
LINE_RULES = [
    ("jsx-suspense", r"<Suspense[\s>]", 5, "fix", "<Suspense> is <Loading>", "core.md#async-data"),
    ("jsx-suspense-list", r"<SuspenseList[\s>]", 5, "fix", "<SuspenseList> is <Reveal order=...>", "core.md#async-data"),
    ("jsx-error-boundary", r"<ErrorBoundary[\s>]", 5, "fix", "<ErrorBoundary> is <Errored>; read the error as err()", "core.md#errors"),
    ("jsx-index", r"<Index[\s>]", 6, "fix", "<Index> is <For keyed={false}>", "core.md#control-flow"),
    ("jsx-provider", r"<[A-Za-z_$][\w$]*\.Provider[\s>]", 6, "fix", "Ctx.Provider is gone; render <Ctx value={...}>", "core.md#context"),
    ("jsx-classlist", r"\bclassList\s*=", 6, "fix", "classList is gone; class={['base', { active: on() }]}", "core.md#dom-and-events"),
    ("jsx-use-directive", r"\suse:[A-Za-z_$][\w$]*", 6, "fix", "use: directives are gone; ref={directive(arg)}", "core.md#dom-and-events"),
    ("jsx-on-namespace", r"\s(?:on|oncapture):[A-Za-z]+\s*=", 6, "fix", "on: and oncapture: are gone; onClick, or a ref that calls addEventListener", "core.md#dom-and-events"),
    ("jsx-attr-namespace", r"\s(?:attr|bool):[A-Za-z-]+\s*=", 6, "fix", "attr: and bool: are gone; plain attributes, booleans by presence", "core.md#dom-and-events"),
    ("jsx-lowercase-handler", r"\son[a-z]+\s*=\s*\{", 6, "fix", "lowercase on* is a plain attribute now; rename to camelCase (onclick to onClick)", "core.md#dom-and-events"),
    ("jsx-once", r"/\*\s*@once\s*\*/", 6, "fix", "/*@once*/ is gone; keep the read reactive, use defaultValue, or untrack in JavaScript", "core.md#dom-and-events"),
    ("jsx-dynamic", r"<Dynamic[\s>]", 6, "check", "<Dynamic> is deprecated; hoist const C = dynamic(() => source)", "core.md#control-flow"),
    ("jsx-reveal-order", r"\brevealOrder\s*=", 5, "fix", "revealOrder is now Reveal's order prop: sequential, together or natural", "core.md#async-data"),
    ("effect-on", r"\bcreate(?:Effect|Memo|RenderEffect)\(\s*on\(", 3, "fix", "on() is gone; createEffect(() => dep(), value => ...)", "core.md#effects-and-lifecycle"),
    ("effect-single-block", r"\bcreate(?:Effect|RenderEffect)\(\s*(?:async\s*)?\(\s*\w*\s*\)\s*=>\s*\{", 3, "check", "a block-bodied first argument is usually a 1.x one-function effect; split into compute and apply", "core.md#effects-and-lifecycle"),
    ("store-path-setter", r"(?<![.\w$])set[A-Z][\w$]*\(\s*[\"'`][\w$.-]+[\"'`]\s*,", 4, "check", "a path-argument store setter is gone; write through the draft: setStore(s => { s.a.b = v })", "core.md#stores"),
    ("props-destructure", r"\bfunction\s+[A-Z][\w$]*\s*\(\s*\{|\bconst\s+[A-Z][\w$]*\s*(?::[^=]+)?=\s*\(\s*\{", 3, "check", "destructured props lose reactivity; keep props and read props.x where used", "core.md#effects-and-lifecycle"),
    ("decode-params", r"decodeURIComponent\(\s*(?:params|props\.params|useParams)", 7, "fix", "router params are decoded now; remove decodeURIComponent", "router.md#params-and-search"),
    ("router-root-prop", r"<Router\b[^>]*\b(?:root|rootPreload)\s*=", 7, "fix", "root becomes the instance's function child; rootPreload becomes createRouter({ preload })", "router.md#create-the-router"),
    ("file-routes", r"<FileRoutes\b", 7, "fix", "<FileRoutes /> is gone; createRouter({ routes: fileRoutes(pageRoutes) })", "router.md#file-routes"),
    ("start-entry", r"\b(?:StartClient|StartServer|createHandler)\b", 8, "fix", "SolidStart entries are gone; start mode generates entries", "start.md#entries-app-and-document"),
    ("vinxi-session", r"\b(?:useSession|getSession|updateSession|clearSession)\s*\(", 8, "check", "if this is a SolidStart or Vinxi session helper, rewrite it over getRequestEvent", "start.md#sessions"),
]

# Line patterns that only apply in a file importing one of the named APIs,
# because the pattern alone is too common.
RESOURCE_APIS = {"createResource", "createAsync", "createAsyncStore"}
GATED_LINE_RULES = [
    ("resource-latest", r"\.latest\b", RESOURCE_APIS, 5, "check", "if this reads resource.latest, a plain read now does the same", "core.md#async-data"),
    ("resource-loading", r"\.loading\b", RESOURCE_APIS, 5, "check", "if this reads resource.loading, use Loading for the first load and isPending for reloads", "core.md#async-data"),
    ("resource-error", r"\.error\b", RESOURCE_APIS, 5, "check", "if this reads resource.error, cover it with an Errored boundary", "core.md#errors"),
    ("resource-refetch", r"\b(?:refetch|mutate)\s*\(", RESOURCE_APIS, 5, "check", "if this is a resource refetch or mutate, use refresh(source) or an action with createOptimistic", "core.md#async-data"),
]

# Patterns in config files (package.json, tsconfig*.json, vite and vitest configs).
CONFIG_RULES = [
    ("pkg-vite-plugin-solid", r"\"vite-plugin-solid\"\s*:", 1, "fix", "replace with @solidjs/vite-plugin (needs Vite 8 or 9, Node >=22.12.0)", "tooling.md#vite-plugin"),
    ("pkg-solid-start", r"\"@solidjs/start\"\s*:", 1, "fix", "SolidStart does not run on Solid 2; build a start-mode target", "start.md"),
    ("pkg-vinxi", r"\"vinxi\"\s*:", 1, "fix", "Vinxi is not part of a Solid 2 app", "start.md"),
    ("pkg-solid-js-1", r"\"solid-js\"\s*:\s*\"[\^~>=]*1\.", 1, "fix", "upgrade solid-js to 2.x and add @solidjs/web", "core.md#dependencies"),
    ("pkg-router-old", r"\"@solidjs/router\"\s*:\s*\"[\^~>=]*0\.", 1, "fix", "upgrade @solidjs/router to 2.x together with solid-js", "router.md"),
    ("pkg-meta-old", r"\"@solidjs/meta\"\s*:\s*\"[\^~>=]*0\.", 1, "fix", "upgrade @solidjs/meta to 1.x (needs Solid 2)", "tooling.md#solid-meta"),
    ("tsconfig-jsx-source", r"\"jsxImportSource\"\s*:\s*\"solid-js\"", 2, "fix", "jsxImportSource is @solidjs/web", "core.md#imports-and-jsx-types"),
    ("vite-hot", r"\bhot\s*:\s*false", 1, "fix", "hot is a config error; use refresh: false", "tooling.md#vite-plugin"),
    ("vite-module-name", r"moduleName\s*:\s*[\"']solid-js/web[\"']", 1, "fix", "remove moduleName; both compilers default to @solidjs/web", "tooling.md#vite-plugin"),
    ("vite-ssr-test", r"ssr\s*:\s*mode\s*!==?\s*[\"']test[\"']", 1, "fix", "remove the ssr test workaround; set test.environment instead", "tooling.md#tests"),
]

# Files whose presence marks a SolidStart app.
FILE_RULES = [
    (re.compile(r"^app\.config\.[cm]?[jt]s$"), 8, "fix", "SolidStart app.config: record its options as a checklist, do not copy it", "start.md#record-the-source"),
    (re.compile(r"^entry-(?:client|server)\.[jt]sx?$"), 8, "check", "if this is a SolidStart entry, move custom code out, then delete it so start mode generates entries", "start.md#entries-app-and-document"),
]

IMPORT_RE = re.compile(
    r"\bimport\s+(?:type\s+)?(?P<clause>[^;\"'`]*?)\s*\bfrom\s*[\"'](?P<mod>[^\"']+)[\"']"
    r"|\bexport\s+(?:type\s+)?\{(?P<reclause>[^}]*)\}\s*from\s*[\"'](?P<remod>[^\"']+)[\"']"
    r"|\bimport\s*\(\s*[\"'](?P<dynmod>[^\"']+)[\"']\s*\)"
    r"|\brequire\s*\(\s*[\"'](?P<reqmod>[^\"']+)[\"']\s*\)"
    r"|\bimport\s*[\"'](?P<baremod>[^\"']+)[\"']"
)
CONFIG_NAME_RE = re.compile(r"^(?:package\.json|tsconfig[\w.-]*\.json|jsconfig[\w.-]*\.json|(?:vite|vitest)\.config\.[cm]?[jt]s)$")

COMPILED_LINE_RULES = [(rid, re.compile(rx), ph, k, m, ref) for rid, rx, ph, k, m, ref in LINE_RULES]
COMPILED_GATED_RULES = [(rid, re.compile(rx), req, ph, k, m, ref) for rid, rx, req, ph, k, m, ref in GATED_LINE_RULES]
COMPILED_CONFIG_RULES = [(rid, re.compile(rx), ph, k, m, ref) for rid, rx, ph, k, m, ref in CONFIG_RULES]


def strip_comments(text):
    """Blank out // and /* */ comments, keeping newlines so line numbers hold."""
    out = []
    i, n = 0, len(text)
    quote = None
    while i < n:
        c = text[i]
        if quote:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == quote or (c == "\n" and quote != "`"):
                quote = None
            i += 1
            continue
        if c in "\"'`":
            quote = c
            out.append(c)
            i += 1
            continue
        if text.startswith("//", i):
            end = text.find("\n", i)
            end = n if end == -1 else end
            out.append(" " * (end - i))
            i = end
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = n if end == -1 else end + 2
            chunk = text[i:end]
            # Keep the once marker visible to its own rule.
            if re.fullmatch(r"/\*\s*@once\s*\*/", chunk):
                out.append(chunk)
            else:
                out.append(re.sub(r"[^\n]", " ", chunk))
            i = end
            continue
        out.append(c)
        i += 1
    return "".join(out)


def line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def module_rule(mod):
    for prefix, phase, kind, msg, ref in MODULE_RULES:
        if mod == prefix or mod.startswith(prefix + "/"):
            return phase, kind, msg, ref
    return None


def imported_names(clause):
    """Return the names a clause imports from the module, before any `as`."""
    names = []
    brace = re.search(r"\{([^}]*)\}", clause)
    if brace:
        for part in brace.group(1).split(","):
            part = part.strip()
            if not part:
                continue
            part = re.sub(r"^type\s+", "", part)
            names.append(part.split(" as ")[0].strip())
    return names


def scan_source(rel, text, findings):
    code = strip_comments(text)

    # Imports and re-exports: removed modules, then removed names.
    names_seen = set()
    for m in IMPORT_RE.finditer(code):
        mod = m.group("mod") or m.group("remod") or m.group("dynmod") or m.group("reqmod") or m.group("baremod")
        clause = m.group("clause") if m.group("mod") else ("{" + m.group("reclause") + "}" if m.group("remod") else "")
        line = line_of(code, m.start())
        rule = module_rule(mod)
        if rule:
            phase, kind, msg, ref = rule
            findings.append(make(rel, line, phase, kind, "module:" + mod, f"{mod}: {msg}", ref))
        for name in imported_names(clause or ""):
            names_seen.add(name)
            key = (mod, name)
            if key in IMPORT_RULES:
                phase, kind, msg, ref = IMPORT_RULES[key]
                findings.append(make(rel, line, phase, kind, f"import:{name}", msg, ref))

    # Line patterns.
    lines = code.split("\n")
    for idx, line in enumerate(lines, 1):
        for rid, rx, phase, kind, msg, ref in COMPILED_LINE_RULES:
            if rx.search(line):
                findings.append(make(rel, idx, phase, kind, rid, msg, ref))
        for rid, rx, needs, phase, kind, msg, ref in COMPILED_GATED_RULES:
            if names_seen & needs and rx.search(line):
                findings.append(make(rel, idx, phase, kind, rid, msg, ref))


def scan_config(rel, text, findings):
    for idx, line in enumerate(text.split("\n"), 1):
        for rid, rx, phase, kind, msg, ref in COMPILED_CONFIG_RULES:
            if rx.search(line):
                findings.append(make(rel, idx, phase, kind, rid, msg, ref))


def make(path, line, phase, kind, rule, message, ref):
    return {"path": path, "line": line, "phase": phase, "kind": kind, "rule": rule, "message": message, "reference": ref}


def scan(root):
    findings = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.startswith("."))
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            ext = os.path.splitext(name)[1]
            for rx, phase, kind, msg, ref in FILE_RULES:
                if rx.match(name):
                    findings.append(make(rel, 1, phase, kind, "file:" + name, msg, ref))
            is_config = bool(CONFIG_NAME_RE.match(name))
            if ext not in SOURCE_EXTS and not is_config:
                continue
            try:
                with open(full, encoding="utf-8") as fh:
                    text = fh.read()
            except (OSError, UnicodeDecodeError):
                continue
            if is_config:
                scan_config(rel, text, findings)
            if ext in SOURCE_EXTS:
                scan_source(rel, text, findings)
    # One finding per path, line and rule.
    seen = set()
    unique = []
    for f in findings:
        key = (f["path"], f["line"], f["rule"])
        if key not in seen:
            seen.add(key)
            unique.append(f)
    unique.sort(key=lambda f: (f["phase"], f["path"], f["line"], f["rule"]))
    return unique


def report(findings):
    if not findings:
        return "No Solid 1.x patterns found."
    out = []
    for phase in sorted(PHASES):
        group = [f for f in findings if f["phase"] == phase]
        if not group:
            continue
        out.append(f"Phase {phase}: {PHASES[phase]} ({len(group)})")
        for f in group:
            out.append(f"  {f['path']}:{f['line']}  [{f['kind']}] {f['message']}  (references/{f['reference']})")
        out.append("")
    fixes = sum(1 for f in findings if f["kind"] == "fix")
    checks = len(findings) - fixes
    out.append(f"{fixes} fix, {checks} check.")
    return "\n".join(out)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    as_json = "--json" in argv
    root = args[0] if args else "."
    if not os.path.isdir(root):
        print(f"not a directory: {root}", file=sys.stderr)
        return 2
    findings = scan(root)
    if as_json:
        print(json.dumps(findings, indent=2))
    else:
        print(report(findings))
    return 1 if any(f["kind"] == "fix" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
