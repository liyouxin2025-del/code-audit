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
