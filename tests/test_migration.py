import importlib.util
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "skills", "migration", "scripts", "scan.py")
REFERENCES = os.path.join(ROOT, "skills", "migration", "references")

spec = importlib.util.spec_from_file_location("scan", SCRIPT)
scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scan)


class ScanTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)

    def rules(self):
        return {(f["path"], f["line"], f["rule"]) for f in scan.scan(self.root)}

    def rule_ids(self):
        return {f["rule"] for f in scan.scan(self.root)}


class ImportTests(ScanTestCase):
    def test_removed_modules(self):
        self.write("src/a.ts", 'import { render } from "solid-js/web";\nimport { createStore } from "solid-js/store";\n')
        ids = self.rule_ids()
        self.assertIn("module:solid-js/web", ids)
        self.assertIn("module:solid-js/store", ids)

    def test_new_modules_are_clean(self):
        self.write("src/a.ts", 'import { render } from "@solidjs/web";\nimport { createStore, onSettled } from "solid-js";\n')
        self.assertEqual(scan.scan(self.root), [])

    def test_multiline_import_reports_its_first_line(self):
        self.write("src/a.ts", 'const x = 1;\nimport {\n  createSignal,\n  onMount,\n} from "solid-js";\n')
        self.assertIn(("src/a.ts", 2, "import:onMount"), self.rules())

    def test_alias_and_type_imports(self):
        self.write("src/a.ts", 'import { createResource as cr, type JSX } from "solid-js";\n')
        ids = self.rule_ids()
        self.assertIn("import:createResource", ids)
        self.assertIn("import:JSX", ids)

    def test_store_helpers_under_either_path(self):
        self.write("src/a.ts", 'import { produce } from "solid-js/store";\n')
        self.write("src/b.ts", 'import { unwrap } from "solid-js";\n')
        rules = self.rules()
        self.assertIn(("src/a.ts", 1, "import:produce"), rules)
        self.assertIn(("src/b.ts", 1, "import:unwrap"), rules)

    def test_router_names(self):
        self.write("src/a.tsx", 'import { A, createAsync, cache, action, useSubmission } from "@solidjs/router";\n')
        ids = self.rule_ids()
        for name in ("A", "createAsync", "cache", "action", "useSubmission"):
            self.assertIn("import:" + name, ids)

    def test_router_2_names_are_clean(self):
        self.write("src/a.tsx", 'import { createRouter, formAction, useSubmissions, query } from "@solidjs/router";\n')
        self.assertEqual(scan.scan(self.root), [])

    def test_core_action_is_not_the_router_action(self):
        self.write("src/a.ts", 'import { action } from "solid-js";\n')
        self.assertEqual(scan.scan(self.root), [])

    def test_reexport_dynamic_import_and_require(self):
        self.write("src/a.ts", 'export { onMount } from "solid-js";\nconst w = import("solid-js/web");\nconst s = require("solid-js/store");\n')
        rules = self.rules()
        self.assertIn(("src/a.ts", 1, "import:onMount"), rules)
        self.assertIn(("src/a.ts", 2, "module:solid-js/web"), rules)
        self.assertIn(("src/a.ts", 3, "module:solid-js/store"), rules)

    def test_bare_import_does_not_swallow_the_next_one(self):
        self.write("src/a.ts", 'import "./app.css";\nimport { onMount } from "solid-js";\n')
        self.assertIn(("src/a.ts", 2, "import:onMount"), self.rules())

    def test_solidstart_imports(self):
        self.write("src/a.ts", 'import { useSession } from "vinxi/http";\nimport { StartClient } from "@solidjs/start/client";\n')
        ids = self.rule_ids()
        self.assertIn("module:vinxi/http", ids)
        self.assertIn("module:@solidjs/start/client", ids)


class LineRuleTests(ScanTestCase):
    def test_jsx_removed_forms(self):
        self.write(
            "src/a.tsx",
            "<Suspense fallback={x}>\n"
            "<Index each={xs()}>{x => x()}</Index>\n"
            '<div classList={{ a: true }} onclick={go} use:tip={1} on:click={f} attr:x="1" />\n'
            '<Theme.Provider value="d">c</Theme.Provider>\n'
            "<i>{/*@once*/ props.v}</i>\n",
        )
        ids = self.rule_ids()
        for rid in ("jsx-suspense", "jsx-index", "jsx-classlist", "jsx-lowercase-handler",
                    "jsx-use-directive", "jsx-on-namespace", "jsx-attr-namespace", "jsx-provider", "jsx-once"):
            self.assertIn(rid, ids)

    def test_similar_names_do_not_match(self):
        self.write(
            "src/a.tsx",
            "<IndexPage />\n<SuspenseFallback />\n<button onClick={go} class={{ a: true }} />\n"
            "onSettled(() => {});\n",
        )
        self.assertEqual(scan.scan(self.root), [])

    def test_comments_are_ignored(self):
        self.write("src/a.tsx", "// <Suspense> was here\n/* import { onMount } from 'solid-js' */\nconst x = 1;\n")
        self.assertEqual(scan.scan(self.root), [])

    def test_urls_in_strings_are_not_comments(self):
        self.write("src/a.tsx", 'const u = "http://x.dev"; <Index each={xs()} />\n')
        self.assertIn("jsx-index", self.rule_ids())

    def test_apostrophe_in_jsx_text_does_not_hide_later_lines(self):
        self.write("src/a.tsx", "<p>Don't wait</p>\nconst u = 'http://x.dev'; <Index each={xs()} />\n")
        self.assertIn(("src/a.tsx", 2, "jsx-index"), self.rules())

    def test_effect_with_on_and_one_function_effect(self):
        self.write("src/a.ts", "createEffect(on(count, v => log(v)));\ncreateEffect(() => {\n  el.title = name();\n});\n")
        rules = self.rules()
        self.assertIn(("src/a.ts", 1, "effect-on"), rules)
        self.assertIn(("src/a.ts", 2, "effect-single-block"), rules)

    def test_split_effect_is_clean(self):
        self.write("src/a.ts", "createEffect(() => name(), v => { el.title = v; });\n")
        self.assertEqual(scan.scan(self.root), [])

    def test_store_path_setter_but_not_dom_setters(self):
        self.write("src/a.ts", 'setStore("user", "name", "B");\nel.setAttribute("class", "x");\nlocalStorage.setItem("k", v);\n')
        rules = self.rules()
        self.assertIn(("src/a.ts", 1, "store-path-setter"), rules)
        self.assertEqual([r for r in rules if r[1] != 1], [])

    def test_destructured_props(self):
        self.write("src/a.tsx", "function Card({ title }) { return title; }\nconst Row = ({ id }) => id;\n")
        rules = self.rules()
        self.assertIn(("src/a.tsx", 1, "props-destructure"), rules)
        self.assertIn(("src/a.tsx", 2, "props-destructure"), rules)

    def test_resource_members_only_with_a_resource_import(self):
        self.write("src/a.ts", "const busy = state.loading;\n")
        self.write("src/b.ts", 'import { createResource } from "solid-js";\nconst busy = user.loading;\nrefetch();\n')
        rules = self.rules()
        self.assertNotIn(("src/a.ts", 1, "resource-loading"), rules)
        self.assertIn(("src/b.ts", 2, "resource-loading"), rules)
        self.assertIn(("src/b.ts", 3, "resource-refetch"), rules)

    def test_router_params_decode(self):
        self.write("src/a.ts", "const id = decodeURIComponent(params.id);\n")
        self.assertIn("decode-params", self.rule_ids())


class ConfigTests(ScanTestCase):
    def test_package_json(self):
        self.write("package.json", json.dumps({
            "dependencies": {"solid-js": "^1.9.3", "@solidjs/router": "^0.15.0", "@solidjs/start": "^1.1.0"},
            "devDependencies": {"vite-plugin-solid": "^2.11.0", "vinxi": "^0.5.0"},
        }, indent=2))
        ids = self.rule_ids()
        for rid in ("pkg-solid-js-1", "pkg-router-old", "pkg-solid-start", "pkg-vite-plugin-solid", "pkg-vinxi"):
            self.assertIn(rid, ids)

    def test_solid_2_package_json_is_clean(self):
        self.write("package.json", json.dumps({
            "dependencies": {"solid-js": "^2.0.5", "@solidjs/web": "^2.0.5", "@solidjs/router": "^2.0.1"},
            "devDependencies": {"@solidjs/vite-plugin": "^3.0.1"},
        }, indent=2))
        self.assertEqual(scan.scan(self.root), [])

    def test_tsconfig_and_vite_config(self):
        self.write("tsconfig.app.json", '{ "compilerOptions": { "jsxImportSource": "solid-js" } }\n')
        self.write("vite.config.ts", 'import solid from "vite-plugin-solid";\nsolid({ hot: false, ssr: mode !== "test" });\n')
        ids = self.rule_ids()
        for rid in ("tsconfig-jsx-source", "module:vite-plugin-solid", "vite-hot", "vite-ssr-test"):
            self.assertIn(rid, ids)

    def test_solidstart_files(self):
        self.write("app.config.ts", "export default {};\n")
        self.write("src/entry-server.tsx", "export default 1;\n")
        ids = self.rule_ids()
        self.assertIn("file:app.config.ts", ids)
        self.assertIn("file:entry-server.tsx", ids)


class WalkAndOutputTests(ScanTestCase):
    def test_skips_dependency_and_build_dirs(self):
        for d in ("node_modules/x", "dist", ".output", ".git"):
            self.write(d + "/a.js", 'import "solid-js/web";\n')
        self.assertEqual(scan.scan(self.root), [])

    def test_exit_code_and_json(self):
        self.write("src/a.tsx", "<Dynamic component={C} />\n")
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = scan.main([self.root, "--json"])
        self.assertEqual(code, 0, "check findings alone do not fail")
        data = json.loads(buf.getvalue())
        self.assertEqual(data[0]["rule"], "jsx-dynamic")

        self.write("src/b.tsx", "<Suspense />\n")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(scan.main([self.root]), 1)

    def test_clean_report(self):
        self.assertEqual(scan.report([]), "No Solid 1.x patterns found.")

    def test_missing_root(self):
        with redirect_stdout(io.StringIO()):
            import contextlib
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(scan.main([os.path.join(self.root, "nope")]), 2)


class ReferenceTests(unittest.TestCase):
    """Every reference a finding points to names a file and heading that exist."""

    def anchors(self, filename):
        with open(os.path.join(REFERENCES, filename), encoding="utf-8") as fh:
            heads = [line.lstrip("#").strip() for line in fh if line.startswith("#")]
        out = set()
        for h in heads:
            slug = h.lower().replace("`", "")
            slug = "".join(c for c in slug if c.isalnum() or c in " -")
            out.add(slug.replace(" ", "-"))
        return out

    def test_references_resolve(self):
        refs = set()
        for rule in scan.IMPORT_RULES.values():
            refs.add(rule[3])
        for rule in scan.MODULE_RULES:
            refs.add(rule[4])
        for rule in scan.LINE_RULES + scan.CONFIG_RULES:
            refs.add(rule[5])
        for rule in scan.GATED_LINE_RULES:
            refs.add(rule[6])
        for rule in scan.FILE_RULES:
            refs.add(rule[4])
        for ref in sorted(refs):
            filename, _, anchor = ref.partition("#")
            self.assertTrue(os.path.exists(os.path.join(REFERENCES, filename)), ref)
            if anchor:
                self.assertIn(anchor, self.anchors(filename), ref)


class SkillTableTests(unittest.TestCase):
    """Every skill the "Skills per step" table names exists in this plugin."""

    def test_named_skills_exist(self):
        with open(os.path.join(ROOT, "skills", "migration", "SKILL.md"), encoding="utf-8") as fh:
            text = fh.read()
        section = text.split("### Skills per step", 1)[1].split("\n#", 1)[0]
        rows = [line for line in section.splitlines() if line.startswith("| ") and not line.startswith("| ---")][1:]
        named = set()
        for row in rows:
            load = row.split("|")[2]
            named.update(scan.re.findall(r"`([a-z][a-z-]*)`", load))
        self.assertGreater(len(named), 10)
        for name in sorted(named):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "skills", name, "SKILL.md")), name)


if __name__ == "__main__":
    unittest.main()
