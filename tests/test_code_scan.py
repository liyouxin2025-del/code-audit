"""Regression tests for scripts/code_scan.py. Run: python -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import code_scan  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


class MultiPackageDependencies(unittest.TestCase):
    """A declares a dependency, B uses it without declaring it: scanning from the root must flag B."""

    def test_javascript(self):
        with tempfile.TemporaryDirectory() as root:
            write(root, "packages/a/package.json", json.dumps({"dependencies": {"lodash": "^4"}}))
            write(root, "packages/a/index.js", 'import _ from "lodash";\n')
            write(root, "packages/b/package.json", json.dumps({"dependencies": {}}))
            write(root, "packages/b/index.js", 'const _ = require("lodash");\n')
            deps = code_scan.scan(root, 25)["dependencies"]["javascript"]
            missing = {d["name"]: d["files"] for d in deps["imported_not_declared"]}
            self.assertEqual(missing, {"lodash": ["packages/b/index.js"]})
            self.assertEqual(deps["declared_not_imported"], [])

    def test_javascript_root_declaration_covers_workspaces(self):
        with tempfile.TemporaryDirectory() as root:
            write(root, "package.json", json.dumps({"dependencies": {"lodash": "^4"}}))
            write(root, "packages/b/package.json", json.dumps({}))
            write(root, "packages/b/index.js", 'import _ from "lodash";\n')
            deps = code_scan.scan(root, 25)["dependencies"]["javascript"]
            self.assertEqual(deps["imported_not_declared"], [])

    def test_python(self):
        with tempfile.TemporaryDirectory() as root:
            write(root, "svc_a/requirements.txt", "requests\n")
            write(root, "svc_a/main.py", "import requests\n")
            write(root, "svc_b/requirements.txt", "flask\n")
            write(root, "svc_b/main.py", "import requests\nimport flask\n")
            deps = code_scan.scan(root, 25)["dependencies"]["python"]
            missing = {d["name"]: d["files"] for d in deps["imported_not_declared"]}
            self.assertEqual(missing, {"requests": ["svc_b/main.py"]})

    def test_single_package_unchanged(self):
        with tempfile.TemporaryDirectory() as root:
            write(root, "package.json", json.dumps({"dependencies": {"lodash": "^4", "zod": "^3"}}))
            write(root, "src/app.js", 'import _ from "lodash";\nimport express from "express";\n')
            deps = code_scan.scan(root, 25)["dependencies"]["javascript"]
            self.assertEqual([d["name"] for d in deps["imported_not_declared"]], ["express"])
            self.assertEqual(deps["declared_not_imported"], ["zod"])


if __name__ == "__main__":
    unittest.main()


def scan_files(files, **kwargs):
    with tempfile.TemporaryDirectory() as root:
        for rel, text in files.items():
            write(root, rel, text)
        return code_scan.scan(root, 25)


def kinds(items, prefix=""):
    return [(i["file"], i["line"]) for i in items if i["kind"].startswith(prefix)]


class SqlConcatenation(unittest.TestCase):
    CASES = {
        'q = "SELECT * " + "FROM users WHERE id = " + uid\n': True,
        'q = "SELECT a FROM t WHERE x = " + str(v) + " AND y = " + w\n': True,
        'cur.execute("SELECT * FROM t WHERE id = %s" % uid)\n': True,
        'cur.execute(f"DELETE FROM t WHERE id = {uid}")\n': True,
        'q = "UPDATE t SET a = {} WHERE id = 1".format(v)\n': True,
        'cur.execute("SELECT * FROM t WHERE id = ?", (uid,))\n': False,
        'q = "SELECT * " + "FROM t"\n': False,
        'msg = "selected " + str(n) + " items from the list"\n': False,
    }

    def test_cases(self):
        for source, expected in self.CASES.items():
            with self.subTest(source=source.strip()):
                found = kinds(scan_files({"app.py": source})["risks"], "SQL")
                self.assertEqual(bool(found), expected)


class TestAssertions(unittest.TestCase):
    def test_python_tests_without_assertions(self):
        result = scan_files({"tests/test_x.py": (
            "def test_nothing():\n    x = 1 + 1\n"
            "def test_helper():\n    check(1 == 1, 'ok')\n"
            "def test_unittest(self):\n    self.assertEqual(add(1, 1), 2)\n"
            "def test_raises():\n    with pytest.raises(ValueError):\n        int('x')\n"
            "def test_true():\n    assert True\n")})
        self.assertEqual([t["name"] for t in result["tests"]["no_assert"]], ["test_nothing"])
        self.assertEqual([t["line"] for t in result["tests"]["tautologies"]], [11])

    def test_javascript_thin_test_file(self):
        result = scan_files({"test/a.test.js": (
            'test("one", () => { run(); });\n'
            'test("two", () => { expect(f()).toBe(2); });\n')})
        self.assertEqual(result["tests"]["thin_files"], [{"file": "test/a.test.js", "tests": 2, "assertions": 1}])


class Secrets(unittest.TestCase):
    def test_values_are_masked_and_placeholders_ignored(self):
        result = scan_files({
            "config.py": ('API_KEY = "sk-abcdefghijklmnopqrstuvwxyz123456"\n'
                          'SECRET_KEY = "n0tes-s3cret-2024"\n'
                          'PASSWORD = os.environ.get("PASSWORD", "")\n'
                          'TOKEN = "your-token-here"\n'),
            "tests/test_config.py": 'password = "hunter22"\n'})
        texts = [s["text"] for s in result["secrets"]]
        self.assertEqual([s["line"] for s in result["secrets"]], [1, 2])
        for text in texts:
            self.assertNotIn("abcdefghijklmnop", text)
            self.assertNotIn("s3cret", text)

    def test_env_file_is_never_opened(self):
        result = scan_files({".env": "API_TOKEN=supersecretvalue\n", "app.py": "x = 1\n"})
        self.assertEqual([e["file"] for e in result["env_files"]], [".env"])
        self.assertNotIn("supersecretvalue", json.dumps(result))


class ImportAliases(unittest.TestCase):
    def test_distribution_names_that_differ_from_import_names(self):
        deps = scan_files({
            "requirements.txt": "beautifulsoup4\nPyYAML\npython-dotenv\nPillow\n",
            "app.py": "import bs4\nimport yaml\nfrom dotenv import load_dotenv\nfrom PIL import Image\n",
        })["dependencies"]["python"]
        self.assertEqual(deps["imported_not_declared"], [])
        self.assertEqual(deps["declared_not_imported"], [])


class SwallowedErrors(unittest.TestCase):
    def test_python(self):
        result = scan_files({"app.py": (
            "try:\n    run()\nexcept Exception:\n    pass\n"
            "try:\n    run()\nexcept Exception as exc:\n    log.error(exc)\n    raise\n"
            "try:\n    run()\nexcept FileNotFoundError:\n    pass\n")})
        self.assertEqual(kinds(result["swallowed"]), [("app.py", 3)])

    def test_javascript(self):
        result = scan_files({"app.js": (
            "try { a(); } catch (e) {\n}\n"
            "try { b(); } catch (err) { console.error(err); throw err; }\n"
            "items.forEach(async (i) => { await save(i); });\n")})
        self.assertEqual(kinds(result["swallowed"]), [("app.js", 1)])
        self.assertEqual(kinds(result["risks"], "async callback"), [("app.js", 4)])


class ReadOnly(unittest.TestCase):
    def test_scan_writes_nothing(self):
        with tempfile.TemporaryDirectory() as root:
            write(root, "app.py", "import os\n")
            write(root, "package.json", "{}")
            before = sorted(os.listdir(root))
            code_scan.scan(root, 25)
            self.assertEqual(sorted(os.listdir(root)), before)
