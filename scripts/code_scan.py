#!/usr/bin/env python3
"""Code scan: a quick, read-only overview of a code project before a quality review.

Usage:
    python code_scan.py <project directory or single file> [--json] [--max-items N]

What it reports: languages and size, manifests and run/test commands, entry
points, which checking tools are installed, test files and tests that assert
nothing, long or deeply nested functions, dependency mismatches, and leads for
security-sensitive patterns, swallowed errors, unfinished code and duplicated
blocks.

Standard library only. Modifies nothing. It never opens .env files and it masks
anything that looks like a secret value.

Everything printed here is a LEAD to check by reading the code, not a finding.
The checks are regular expressions and syntax-tree heuristics: they raise false
alarms and they miss things.
"""
import argparse
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from collections import defaultdict

SKIP_DIRS = {
    ".git", ".hg", ".svn", "node_modules", "bower_components", ".venv", "venv", "env",
    "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".tox", ".nox",
    "dist", "build", "target", "out", ".next", ".nuxt", ".svelte-kit", ".output",
    "coverage", "htmlcov", ".coverage", "vendor", "third_party", "site-packages",
    ".idea", ".vscode", ".gradle", "obj", ".godot", ".import", "Library", "Temp",
    "review-evidence", "审核证据", ".eggs", ".cache", ".parcel-cache", ".turbo",
}
LANG_BY_EXT = {
    ".py": "Python", ".pyw": "Python",
    ".js": "JavaScript", ".mjs": "JavaScript", ".cjs": "JavaScript", ".jsx": "JavaScript",
    ".ts": "TypeScript", ".tsx": "TypeScript", ".mts": "TypeScript", ".cts": "TypeScript",
    ".vue": "Vue", ".svelte": "Svelte",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".kt": "Kotlin", ".kts": "Kotlin",
    ".cs": "C#", ".c": "C", ".h": "C/C++ header", ".cpp": "C++", ".cc": "C++", ".hpp": "C++",
    ".rb": "Ruby", ".php": "PHP", ".swift": "Swift", ".dart": "Dart", ".lua": "Lua",
    ".gd": "GDScript", ".sh": "Shell", ".bash": "Shell", ".ps1": "PowerShell",
    ".sql": "SQL", ".html": "HTML", ".htm": "HTML", ".css": "CSS", ".scss": "CSS",
}
BRACE_LANGS = {"JavaScript", "TypeScript", "Vue", "Svelte", "Go", "Rust", "Java", "Kotlin",
               "C#", "C", "C++", "C/C++ header", "PHP", "Swift", "Dart"}
JS_LANGS = {"JavaScript", "TypeScript", "Vue", "Svelte"}
HASH_COMMENT = {"Python", "Shell", "Ruby", "PowerShell", "GDScript"}
MAX_FILE_BYTES = 1_500_000
LONG_FUNCTION = 60
DEEP_NESTING = 4
MANY_PARAMS = 6
MANY_BRANCHES = 12
DUP_WINDOW = 8

MANIFESTS = [
    "package.json", "pyproject.toml", "requirements.txt", "setup.py", "setup.cfg", "Pipfile",
    "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "Gemfile",
    "composer.json", "Makefile", "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "compose.yaml", "tox.ini", "pytest.ini", "tsconfig.json", ".pre-commit-config.yaml",
    "ruff.toml", ".ruff.toml", "mypy.ini", ".flake8", ".pylintrc", ".eslintrc", ".eslintrc.js",
    ".eslintrc.json", ".eslintrc.cjs", "eslint.config.js", "eslint.config.mjs", "biome.json",
    ".prettierrc", ".editorconfig", "project.godot",
]
LOCKFILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", "poetry.lock", "uv.lock",
             "Pipfile.lock", "Cargo.lock", "go.sum", "composer.lock", "Gemfile.lock"}
TOOLS = {
    "any": ["git", "semgrep", "gitleaks", "trufflehog", "osv-scanner", "trivy", "scc", "cloc"],
    "Python": ["python", "pip", "uv", "pytest", "ruff", "flake8", "pylint", "mypy", "pyright",
               "bandit", "pip-audit", "vulture", "radon"],
    "JavaScript": ["node", "npm", "npx", "pnpm", "yarn", "tsc", "eslint", "biome", "deno", "bun"],
    "Go": ["go", "staticcheck", "golangci-lint", "govulncheck"],
    "Rust": ["cargo"],
    "Java": ["java", "mvn", "gradle"],
    "C#": ["dotnet"],
    "C": ["gcc", "clang", "clang-tidy", "cppcheck"],
    "Shell": ["shellcheck"],
    "PHP": ["php", "composer"],
    "Ruby": ["ruby", "bundle"],
}
PY_MODULE_TOOLS = ["pytest", "ruff", "mypy", "flake8", "pylint", "bandit", "coverage", "pip_audit"]
NODE_BUILTINS = {
    "assert", "async_hooks", "buffer", "child_process", "cluster", "console", "constants",
    "crypto", "dgram", "diagnostics_channel", "dns", "domain", "events", "fs", "http", "http2",
    "https", "inspector", "module", "net", "os", "path", "perf_hooks", "process", "punycode",
    "querystring", "readline", "repl", "stream", "string_decoder", "sys", "timers", "tls",
    "trace_events", "tty", "url", "util", "v8", "vm", "wasi", "worker_threads", "zlib", "test",
    "sqlite", "sea",
}
# distribution name -> import name, for the common cases where they differ
PY_IMPORT_ALIAS = {
    "beautifulsoup4": "bs4", "pillow": "PIL", "pyyaml": "yaml", "python-dotenv": "dotenv",
    "opencv-python": "cv2", "opencv-python-headless": "cv2", "opencv-contrib-python": "cv2",
    "scikit-learn": "sklearn", "scikit-image": "skimage", "python-dateutil": "dateutil",
    "psycopg2-binary": "psycopg2", "attrs": "attr", "pyjwt": "jwt", "python-jose": "jose",
    "protobuf": "google", "pyserial": "serial", "python-multipart": "multipart",
    "pycryptodome": "Crypto", "pycryptodomex": "Cryptodome", "python-docx": "docx",
    "python-pptx": "pptx", "faiss-cpu": "faiss", "faiss-gpu": "faiss",
    "websocket-client": "websocket", "dnspython": "dns", "pyzmq": "zmq", "pywin32": "win32api",
    "python-telegram-bot": "telegram", "discord.py": "discord", "openai-whisper": "whisper",
    "mysqlclient": "MySQLdb", "mysql-connector-python": "mysql", "pymupdf": "fitz",
    "python-magic": "magic", "python-slugify": "slugify", "google-generativeai": "google",
    "google-api-python-client": "googleapiclient", "grpcio": "grpc", "msgpack-python": "msgpack",
    "ruamel.yaml": "ruamel", "pytest-asyncio": "pytest_asyncio", "gitpython": "git",
    "python-socketio": "socketio", "flask-cors": "flask_cors", "flask-sqlalchemy": "flask_sqlalchemy",
}

MARKER = re.compile(
    # explicit markers anywhere on the line
    r"\b(TODO|FIXME|XXX|HACK|TBD)\b|NotImplementedError|\bunimplemented!?\(|\btodo!\(|"
    # plain-language admissions, only inside a comment
    r"(?:#|//|/\*|^\s*\*|<!--|^\s*\"\"\").*?(?:not\s+(?:yet\s+)?implemented|\bplaceholder\b|\bstub(?:bed)?\b|"
    r"mock(?:ed)?\s+(?:data|response|result)|fake\s+(?:data|response|result)|hard-?coded|\bfor\s+now\b|"
    r"temporar(?:y|ily)|占位|待实现|未实现|写死|临时|以后再|待补|假数据|模拟数据)",
    re.IGNORECASE)
DEBUG_LEFTOVER = re.compile(
    r"""\bprint\(\s*f?["']\s*(DEBUG|debug|>>>|###|!!!)|console\.log\(\s*["'`]\s*(DEBUG|debug|here|test)|"""
    r"""^\s*debugger\s*;?\s*$|\bbreakpoint\(\)|pdb\.set_trace\(\)|\bdd\(|\bvar_dump\(""")
SECRET_ASSIGN = re.compile(
    r"""(?ix)\b([\w.\-]*(?:api[_\-]?key|secret|token|passwd|password|access[_\-]?key|
        private[_\-]?key|client[_\-]?secret|auth[_\-]?key)[\w.\-]*)["']?\s*[:=]\s*
        (["'`])([^"'`\n]{8,})\2""")
SECRET_FORMAT = re.compile(
    r"AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{36,}|sk-[A-Za-z0-9_\-]{20,}|"
    r"xox[baprs]-[A-Za-z0-9\-]{10,}|AIza[0-9A-Za-z_\-]{35}|"
    r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")
SECRET_PLACEHOLDER = re.compile(
    r"(?i)^(x{3,}|\*{3,}|<.*>|your[_\- ].*|.*example.*|change[_\- ]?me.*|todo.*|none|null|"
    r"undefined|dummy.*|placeholder.*|\$\{.*\}|\{\{.*\}\}|%\(.*\)s|\.\.\.+|test[_\-]?(key|token|secret).*)$")
ENV_READ = re.compile(r"os\.environ|getenv|process\.env|import\.meta\.env|Environment\.GetEnvironmentVariable|"
                      r"System\.getenv|ENV\[|config\(|settings\.|secrets\.")
RISK_PATTERNS = [
    ("code execution from a string", re.compile(r"(?<![\w.])(eval|exec)\s*\(|new\s+Function\s*\(|\bsetTimeout\(\s*[\"'`]")),
    ("shell command", re.compile(r"os\.system\(|os\.popen\(|shell\s*=\s*True|child_process|\bexecSync\(|Runtime\.getRuntime\(\)\.exec|"
                                 r"subprocess\.(?:call|run|Popen|check_output|check_call)\(\s*f?[\"']")),
    ("unsafe deserialisation", re.compile(r"pickle\.loads?\(|yaml\.load\((?![^)]*Loader)|marshal\.loads?\(|\bunserialize\(")),
    ("raw HTML injection point", re.compile(r"\.(?:inner|outer)HTML\s*[+]?=(?!\s*[\"'][^\"'$]*[\"']\s*;?\s*$)|"
                                            r"document\.write\(|dangerouslySetInnerHTML|"
                                            r"\|\s*safe\b|v-html=|mark_safe\(|Markup\(")),
    ("TLS verification or security check disabled", re.compile(r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|"
                                                               r"NODE_TLS_REJECT_UNAUTHORIZED|InsecureSkipVerify\s*:\s*true|"
                                                               r"check_hostname\s*=\s*False|csrf_exempt|@CrossOrigin\(\s*\"\*\"")),
    ("debug mode or wide-open binding", re.compile(r"debug\s*=\s*True|DEBUG\s*=\s*True|[\"']0\.0\.0\.0[\"']|"
                                                   r"Access-Control-Allow-Origin[\"']?\s*[:,]\s*[\"']\*|origin\s*:\s*[\"']\*[\"']|"
                                                   r"allow_origins\s*=\s*\[\s*[\"']\*")),
    ("weak hash or non-cryptographic randomness", re.compile(r"\bmd5\(|\bsha1\(|hashlib\.(md5|sha1)\(|createHash\(\s*[\"'](md5|sha1)[\"']|"
                                                             r"(?i:token|secret|password|session|otp|nonce)\w*\s*=\s*.*(Math\.random\(|random\.(random|randint|choice)\()")),
    ("SQL text built with interpolated values", re.compile(
        r"""(?ix)(f["'][^"'\n]*\b(select|insert\s+into|update|delete\s+from)\b[^"'\n]*\{ |
            ["'][^"'\n]*\b(select|insert\s+into|update|delete\s+from)\b[^"'\n]*["']\s*(%|\+|\.format\() |
            `[^`\n]*\b(select|insert\s+into|update|delete\s+from)\b[^`\n]*\$\{ |
            \.(execute|executemany|query|raw)\(\s*f["'] )""")),
    ("async callback whose promise is dropped", re.compile(r"\.forEach\(\s*async\b")),
    ("path built from input", re.compile(r"(?i)(open|readFile|readFileSync|sendFile|send_file|createReadStream)\([^)\n]*"
                                         r"(req\.|request\.|params|query|argv|input\()")),
]
JS_IMPORT = re.compile(
    r"""(?:^|[^\w.])(?:import\s+(?:[^"'`;]*?\sfrom\s+)?|export\s+[^"'`;]*?\sfrom\s+|require\(\s*|import\(\s*)["']([^"']+)["']""",
    re.MULTILINE)
JS_TEST_CALL = re.compile(r"(?<![\w.])(?:test|it)(?:\.only|\.each\([^)]*\))?\s*\(\s*[\"'`]")
JS_ASSERT = re.compile(r"\bexpect\s*\(|\bassert(?:\.\w+)?\s*\(|\.should\.|\bt\.(?:is|true|deepEqual|equal|ok)\(")
TAUTOLOGY = re.compile(
    r"expect\(\s*(true|1)\s*\)\.(toBe|toEqual|toBeTruthy)\(\s*(true|1)?\s*\)|assert\.ok\(\s*true\s*\)|"
    r"assert\(\s*true\s*\)|assert\.(strict)?[eE]qual\(\s*(true|1)\s*,\s*(true|1)\s*\)|"
    r"self\.assertTrue\(\s*True\s*\)|self\.assertEqual\(\s*(True|1)\s*,\s*(True|1)\s*\)|"
    r"^\s*assert\s+(True|1)\s*(,.*)?$|^\s*assert\s+1\s*==\s*1")
FUNC_HEADER = re.compile(
    r"""(?x)^\s*(?:export\s+)?(?:default\s+)?(?:(?:public|private|protected|internal|static|async|
        override|final|abstract|virtual|inline|pub|unsafe|extern|synchronized)\s+)*
        (?: function\s*\*?\s*(?P<a>[\w$]+)?\s*\(
          | (?:const|let|var)\s+(?P<b>[\w$]+)\s*(?::[^=]+)?=\s*(?:async\s*)?(?:function\b|\(?[^=;]*\)?\s*=>)
          | (?:func|fn|fun)\s+(?:\([^)]*\)\s*)?(?P<c>\w+)\s*[(<]
          | (?:[\w<>\[\],.?*&\s]+\s+)?(?P<d>[\w$]+)\s*\([^;{}]*\)\s*(?::\s*[^{;=]+|throws\s+[\w.,\s]+|->\s*[^{;]+)?\s*\{\s*$
        )""")
NOT_A_FUNCTION = {"if", "for", "while", "switch", "catch", "else", "do", "try", "return", "with",
                  "foreach", "using", "lock", "when", "match", "elif", "new", "throw", "await"}


def human(n):
    return f"{n:,}"


def mask(value):
    value = value.strip()
    return f"{value[:3]}***({len(value)} chars)"


def read_text(path):
    try:
        if os.path.getsize(path) > MAX_FILE_BYTES:
            return None
        with open(path, "rb") as handle:
            raw = handle.read()
    except OSError:
        return None
    if b"\x00" in raw[:4096]:
        return None
    return raw.decode("utf-8", errors="replace")


def walk(root, only_file=None):
    if only_file:
        yield only_file, os.path.basename(only_file)
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and not d.endswith(".egg-info"))
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            yield full, os.path.relpath(full, root).replace(os.sep, "/")


def is_test_file(rel):
    low = rel.lower()
    base = os.path.basename(low)
    parts = low.split("/")[:-1]
    return (base.startswith("test_") or re.search(r"(_test|\.test|\.spec|_spec|tests?)\.[a-z]+$", base) is not None
            or any(p in ("test", "tests", "__tests__", "spec", "specs") for p in parts))


def is_env_file(name):
    low = name.lower()
    return (low == ".env" or low.startswith(".env.")) and not re.search(r"(example|sample|template|dist)$", low)


def count_lines(text, lang):
    total = code = 0
    in_block = False
    for line in text.splitlines():
        total += 1
        s = line.strip()
        if not s:
            continue
        if lang in HASH_COMMENT:
            if s.startswith("#"):
                continue
        elif lang in BRACE_LANGS or lang in ("CSS", "SQL"):
            if in_block:
                if "*/" in s:
                    in_block = False
                continue
            if s.startswith("/*"):
                in_block = "*/" not in s
                continue
            if s.startswith("//") or s.startswith("*") or (lang == "SQL" and s.startswith("--")):
                continue
        code += 1
    return total, code


# ------------------------------------------------------------------ Python (syntax tree)

def dotted(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return ".".join(reversed(parts)) if parts else ""


def nesting_depth(node, depth=0):
    nested = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
    if hasattr(ast, "Match"):
        nested = nested + (ast.Match,)
    best = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(child, nested):
            # an elif is an If inside orelse: do not count it as deeper
            is_elif = isinstance(node, ast.If) and isinstance(child, ast.If) and child in node.orelse and len(node.orelse) == 1
            best = max(best, nesting_depth(child, depth if is_elif else depth + 1))
        else:
            best = max(best, nesting_depth(child, depth))
    return best


def branch_count(func):
    count = 1
    for node in ast.walk(func):
        if isinstance(node, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)):
            count += 1
        elif isinstance(node, ast.BoolOp):
            count += len(node.values) - 1
        elif isinstance(node, ast.comprehension):
            count += 1 + len(node.ifs)
        elif node.__class__.__name__ == "match_case":
            count += 1
    return count


def is_quiet_statement(stmt):
    if isinstance(stmt, (ast.Pass, ast.Continue, ast.Break)):
        return True
    if isinstance(stmt, ast.Return):
        return True
    if isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Constant):
        return True
    if isinstance(stmt, ast.Assign):
        return True
    return False


LOGGING_HINT = ("log", "logger", "logging", "print", "warn", "warnings", "traceback", "sentry",
                "capture_exception", "echo", "abort", "exit", "fail", "report", "notify", "alert")


def handler_is_silent(handler):
    """True when a handler neither re-raises nor reports the error."""
    for node in ast.walk(handler):
        if isinstance(node, ast.Raise):
            return False
        if isinstance(node, ast.Call):
            name = dotted(node.func).lower()
            if any(hint in name for hint in LOGGING_HINT):
                return False
    return True


def handler_is_broad(handler):
    if handler.type is None:
        return True
    types = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return any(dotted(t) in ("Exception", "BaseException") for t in types)


SQL_SHAPE = re.compile(r"(?is)\b(select\b.+\bfrom|insert\s+into|update\b.+\bset|delete\s+from)\b")


def string_parts(node, pieces):
    """Collect the literal text of a string expression into `pieces`.

    Returns True when part of the expression is not a literal (a variable, a call, an f-string
    field, the right-hand side of %), however deeply the + and % operations are nested.
    """
    if isinstance(node, ast.Constant):
        if isinstance(node.value, str):
            pieces.append(node.value)
            return False
        return True
    if isinstance(node, ast.JoinedStr):
        interpolated = False
        for value in node.values:
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                pieces.append(value.value)
            else:
                interpolated = True
        return interpolated
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = string_parts(node.left, pieces)
        right = string_parts(node.right, pieces)
        return left or right
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod):
        string_parts(node.left, pieces)
        return True  # the values substituted for %s
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "format":
        string_parts(node.func.value, pieces)
        return True
    return True


def sql_text(node):
    """Return True when a string expression holds SQL keywords and interpolated values."""
    if not isinstance(node, (ast.JoinedStr, ast.BinOp, ast.Call)):
        return False
    pieces = []
    interpolated = string_parts(node, pieces)
    return interpolated and SQL_SHAPE.search(" ".join(pieces)) is not None


ASSERTION_CALL = re.compile(r"(assert|check|expect|verify|ensure|require|should|must|raises|warns|fail|"
                            r"approx|ok$|eq$|equal)", re.I)
SQL_CALLS = ("execute", "executemany", "executescript", "raw", "text", "query")


class PythonFile:
    """Findings for one Python file, collected from its syntax tree into `out`."""

    def __init__(self, rel, text, out, test_file):
        self.rel, self.out, self.test_file = rel, out, test_file
        self.lines = text.splitlines()

    def excerpt(self, lineno):
        return self.lines[lineno - 1].strip()[:140] if 0 < lineno <= len(self.lines) else ""

    def risk(self, lineno, kind):
        self.out["risks"].append({"file": self.rel, "line": lineno, "kind": kind, "text": self.excerpt(lineno)})

    def function(self, node):
        length = getattr(node, "end_lineno", node.lineno) - node.lineno + 1
        params = [a.arg for a in node.args.posonlyargs + node.args.args + node.args.kwonlyargs
                  if a.arg not in ("self", "cls")]
        depth, branches = nesting_depth(node), branch_count(node)
        reasons = [text for hit, text in (
            (length >= LONG_FUNCTION, f"{length} lines"),
            (depth >= DEEP_NESTING, f"nesting {depth}"),
            (len(params) >= MANY_PARAMS, f"{len(params)} parameters"),
            (branches >= MANY_BRANCHES, f"{branches} branches")) if hit]
        if reasons and not self.test_file:
            self.out["hotspots"].append({"file": self.rel, "line": node.lineno, "name": node.name,
                                         "length": length, "why": ", ".join(reasons)})
        for default in node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
            if isinstance(default, (ast.List, ast.Dict, ast.Set)) or (
                    isinstance(default, ast.Call) and dotted(default.func) in ("list", "dict", "set")):
                self.risk(node.lineno, "mutable default argument")
        if self.test_file and node.name.startswith("test"):
            self.test_function(node)

    def test_function(self, node):
        self.out["tests"]["functions"] += 1
        for sub in ast.walk(node):
            if isinstance(sub, ast.Assert):
                return
            # unittest/pytest calls, plus the usual names of home-made assertion helpers
            if isinstance(sub, ast.Call) and ASSERTION_CALL.match(dotted(sub.func).split(".")[-1]):
                return
        self.out["tests"]["no_assert"].append({"file": self.rel, "line": node.lineno, "name": node.name})

    def try_block(self, node):
        for handler in node.handlers:
            if handler_is_broad(handler) and handler_is_silent(handler):
                quiet = all(is_quiet_statement(s) for s in handler.body)
                kind = "broad except that swallows the error" if quiet else "broad except with no re-raise or logging"
                self.out["swallowed"].append({"file": self.rel, "line": handler.lineno, "kind": kind,
                                              "text": self.excerpt(handler.lineno)})

    def call(self, node):
        name = dotted(node.func)
        if re.match(r"requests\.(get|post|put|patch|delete|head|request)$", name) or \
                name in ("urllib.request.urlopen", "urlopen", "request.urlopen"):
            if not any(k.arg in ("timeout", None) for k in node.keywords):
                self.risk(node.lineno, "network call without a timeout")
        if name.split(".")[-1] in SQL_CALLS and node.args and sql_text(node.args[0]):
            self.risk(node.lineno, "SQL text built with interpolated values")


def analyse_python(rel, text, out, test_file):
    """Analyse one Python file's syntax tree. Returns the top-level names it imports."""
    try:
        tree = ast.parse(text)
    except SyntaxError as exc:
        out["parse_errors"].append({"file": rel, "line": exc.lineno or 0, "text": exc.msg})
        return set()
    except (ValueError, RecursionError):
        return set()
    f = PythonFile(rel, text, out, test_file)
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                imports.add(node.module.split(".")[0])
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            f.function(node)
        elif isinstance(node, ast.Try) and not test_file:
            f.try_block(node)
        elif isinstance(node, ast.Call):
            f.call(node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)) and getattr(node, "value", None) is not None:
            if sql_text(node.value):
                f.risk(node.lineno, "SQL text built with interpolated values")
    return imports


# ------------------------------------------------------------------ brace languages (heuristics)

def brace_depths(text):
    """Depth of curly braces at the start and end of each line, skipping strings and comments."""
    depths, depth = [], 0
    state = None  # None, "line", "block", or the quote character
    start = depth
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch == "\n":
            depths.append((start, depth))
            start = depth
            if state == "line" or state in ("'", '"'):
                state = None
        elif state is None:
            if ch == "/" and nxt == "/":
                state = "line"
                i += 1
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch in "'\"`":
                state = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth = max(0, depth - 1)
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = None
                i += 1
        elif state in ("'", '"', "`"):
            if ch == "\\":
                i += 1
                if i < n and text[i] == "\n":
                    depths.append((start, depth))
                    start = depth
            elif ch == state:
                state = None
        i += 1
    depths.append((start, depth))
    return depths


def block_body(text, open_pos, limit=4000):
    """Text between the brace at open_pos and its partner, skipping strings and comments."""
    depth, state = 0, None
    i, end = open_pos, min(len(text), open_pos + limit)
    while i < end:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if state is None:
            if ch == "/" and nxt == "/":
                state = "line"
            elif ch == "/" and nxt == "*":
                state = "block"
                i += 1
            elif ch in "'\"`":
                state = ch
            elif ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    return text[open_pos + 1:i]
        elif state == "line":
            if ch == "\n":
                state = None
        elif state == "block":
            if ch == "*" and nxt == "/":
                state = None
                i += 1
        elif ch == "\\":
            i += 1
        elif ch == state or (ch == "\n" and state != "`"):
            state = None
        i += 1
    return None


CATCH_OPEN = re.compile(r"\bcatch\b\s*(?:\([^)]*\))?\s*\{")
REPORTS_ERROR = re.compile(r"throw|console\.|\blog(ger|ging)?\b|\.error\(|\.warn\(|reject\(|next\(|exit|panic|"
                           r"fail|report|alert\(|toast|notify|printStackTrace|System\.err|Log\.|Sentry|capture")


def analyse_braces(rel, text, lang, out, test_file):
    lines = text.splitlines()
    depths = brace_depths(text)
    if len(depths) < len(lines):
        return
    if not test_file:
        for match in CATCH_OPEN.finditer(text):
            inner = block_body(text, match.end() - 1)
            if inner is None:
                continue
            inner = re.sub(r"//[^\n]*|/\*.*?\*/", "", inner, flags=re.S).strip()
            if not REPORTS_ERROR.search(inner) and len(inner.splitlines()) <= 3:
                lineno = text.count("\n", 0, match.start()) + 1
                kind = "empty catch block" if not inner else "catch with no rethrow or logging"
                out["swallowed"].append({"file": rel, "line": lineno, "kind": kind,
                                         "text": lines[lineno - 1].strip()[:140]})
    for index, line in enumerate(lines):
        start_depth, end_depth = depths[index]
        # long functions
        match = FUNC_HEADER.match(line)
        if match and not test_file:
            name = next((g for g in match.groups() if g), None) or "(anonymous)"
            if name not in NOT_A_FUNCTION:
                opened = index
                while opened < len(lines) and opened < index + 4 and depths[opened][1] <= start_depth:
                    opened += 1
                if opened < len(lines) and depths[opened][1] > start_depth:
                    end = opened
                    while end < len(lines) - 1 and depths[end][1] > start_depth:
                        end += 1
                    length = end - index + 1
                    if length >= LONG_FUNCTION:
                        out["hotspots"].append({"file": rel, "line": index + 1, "name": name,
                                                "length": length, "why": f"about {length} lines"})


# ------------------------------------------------------------------ dependencies

def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def manifest_dir(rel):
    return os.path.dirname(rel).replace(os.sep, "/")


def governs(directory, rel):
    """True when a manifest in `directory` applies to the file `rel` (same folder or below)."""
    return directory == "" or rel == directory or rel.startswith(directory + "/")


def python_declared(root, rels):
    """Return ({normalised name: set of manifest paths}, [manifest paths])."""
    found, sources = defaultdict(set), []

    class Recorder(dict):
        def __setitem__(self, key, value):
            found[key].add(value)

    declared = Recorder()
    for rel in rels:
        base = os.path.basename(rel).lower()
        if rel.count("/") > 3:
            continue
        text = None
        if re.match(r"requirements.*\.(txt|in)$", base):
            text = read_text(os.path.join(root, rel)) or ""
            sources.append(rel)
            for line in text.splitlines():
                line = line.split("#")[0].strip()
                if not line or line.startswith(("-", "git+", "http")):
                    continue
                name = re.split(r"[<>=!~\[; @]", line)[0].strip()
                if name:
                    declared[norm(name)] = rel
        elif base in ("pyproject.toml", "pipfile"):
            text = read_text(os.path.join(root, rel)) or ""
            data = None
            try:
                import tomllib
                data = tomllib.loads(text)
            except (ImportError, ValueError):
                # Python before 3.11 has no tomllib, and TOMLDecodeError is a ValueError:
                # fall back to picking quoted names out of the text below
                data = None
            names = []
            if data:
                project = data.get("project", {}) or {}
                names += project.get("dependencies", []) or []
                for group in (project.get("optional-dependencies", {}) or {}).values():
                    names += group or []
                for group in (data.get("dependency-groups", {}) or {}).values():
                    names += [g for g in (group or []) if isinstance(g, str)]
                poetry = ((data.get("tool", {}) or {}).get("poetry", {}) or {})
                names += [k for k in (poetry.get("dependencies", {}) or {}) if k.lower() != "python"]
                for group in (poetry.get("group", {}) or {}).values():
                    names += list((group or {}).get("dependencies", {}) or {})
                names += list(data.get("packages", {}) or {}) + list(data.get("dev-packages", {}) or {})
            else:
                names += re.findall(r"""^\s*["']([A-Za-z0-9_.\-]+)""", text, re.M)
            if names or "dependencies" in text:
                sources.append(rel)
            for item in names:
                name = re.split(r"[<>=!~\[; @]", str(item))[0].strip()
                if name:
                    declared[norm(name)] = rel
        elif base in ("setup.py", "setup.cfg"):
            text = read_text(os.path.join(root, rel)) or ""
            block = re.search(r"install_requires\s*=\s*\[(.*?)\]", text, re.S)
            if block:
                sources.append(rel)
                for item in re.findall(r"""["']([^"']+)["']""", block.group(1)):
                    declared[norm(re.split(r"[<>=!~\[; @]", item)[0].strip())] = rel
    return dict(found), sources


def stdlib_names():
    names = set(getattr(sys, "stdlib_module_names", ()))
    if not names:
        names = {"os", "sys", "re", "json", "math", "time", "datetime", "random", "typing", "pathlib",
                 "subprocess", "collections", "itertools", "functools", "logging", "unittest", "argparse",
                 "csv", "sqlite3", "hashlib", "hmac", "base64", "io", "shutil", "tempfile", "threading",
                 "asyncio", "urllib", "http", "socket", "ssl", "email", "abc", "enum", "dataclasses",
                 "contextlib", "copy", "traceback", "uuid", "decimal", "fractions", "statistics", "string",
                 "struct", "glob", "fnmatch", "pickle", "queue", "signal", "platform", "textwrap", "types",
                 "warnings", "weakref", "zipfile", "gzip", "html", "xml", "secrets", "operator", "inspect",
                 "importlib", "concurrent", "multiprocessing", "configparser", "getpass", "locale", "ast",
                 "tomllib", "zoneinfo", "wsgiref", "__future__"}
    return names


def check_python_deps(root, rels, imports_by_file):
    declared, sources = python_declared(root, rels)
    local = set()
    for rel in rels:
        if rel.endswith(".py"):
            parts = rel.split("/")
            local.add(parts[-1][:-3])
            local.update(parts[:-1])
    stdlib = stdlib_names()
    third = defaultdict(list)
    for rel, names in imports_by_file.items():
        for name in names:
            if name in stdlib or name in local or name.startswith("_"):
                continue
            third[name].append(rel)
    declared_imports = {}
    for dist in declared:
        alias = PY_IMPORT_ALIAS.get(dist, dist.replace("-", "_"))
        declared_imports[alias.lower()] = dist
        declared_imports[dist.replace("-", "_")] = dist
    # Each import is checked against the manifests that govern its own file (its folder or a parent
    # folder), so in a repository with several packages a dependency declared by one package does
    # not hide its use by another.
    undeclared = defaultdict(set)
    used = set()  # (dist, manifest path)
    for name, files in third.items():
        dist = declared_imports.get(name.lower())
        for rel in files:
            owners = [m for m in declared.get(dist, ()) if governs(manifest_dir(m), rel)] if dist else []
            if owners:
                used.update((dist, m) for m in owners)
            elif any(governs(manifest_dir(m), rel) for m in sources):
                undeclared[name].add(rel)
    tooling = {"pytest", "ruff", "black", "mypy", "flake8", "pylint", "isort", "coverage", "tox", "pip",
               "setuptools", "wheel", "build", "twine", "pre-commit", "bandit", "uvicorn", "gunicorn",
               "pytest-cov", "pytest-asyncio", "pytest-mock", "ipython", "jupyter", "notebook", "pyright",
               "types-requests", "hatchling", "poetry-core", "waitress", "hypercorn", "watchdog"}
    unused = sorted(f"{d} ({m})" if len(sources) > 1 else d
                    for d, manifests in declared.items() for m in manifests
                    if (d, m) not in used and d not in tooling and not d.startswith("types-"))
    return {
        "manifests": sources,
        "third_party_imports": {name: sorted(set(files))[:3] for name, files in sorted(third.items())},
        "imported_not_declared": [{"name": n, "files": sorted(f)[:3]} for n, f in sorted(undeclared.items())],
        "declared_not_imported": unused,
        "no_manifest": bool(third) and not sources,
    }


def check_js_deps(root, rels, imports_by_file):
    runtime, everything, manifests = {}, {}, []  # manifest path -> set of names
    for rel in rels:
        if os.path.basename(rel) != "package.json":
            continue
        try:
            data = json.loads(read_text(os.path.join(root, rel)) or "{}")
        except ValueError:
            continue
        if not isinstance(data, dict):
            continue
        manifests.append(rel)
        names = set()
        for key in ("dependencies", "peerDependencies", "optionalDependencies"):
            names.update(data.get(key) or {})
        runtime[rel] = names
        everything[rel] = names | set(data.get("devDependencies") or {})
    used = defaultdict(list)
    for rel, specs in imports_by_file.items():
        for spec in specs:
            if spec.startswith((".", "/", "node:", "#", "~", "@/", "http:", "https:", "bun:", "npm:", "jsr:", "data:")):
                continue
            parts = spec.split("/")
            name = "/".join(parts[:2]) if spec.startswith("@") and len(parts) > 1 else parts[0]
            if name in NODE_BUILTINS or not re.match(r"^(@[\w.\-]+/)?[\w.\-]+$", name):
                continue
            used[name].append(rel)
    # Check each import against the package.json files that govern its own file (its folder or a
    # parent folder: Node resolves upwards), so one package's declaration does not hide another's gap.
    undeclared, used_in = defaultdict(set), set()
    for name, files in used.items():
        for rel in files:
            owners = [m for m in manifests if governs(manifest_dir(m), rel)]
            declaring = [m for m in owners if name in everything[m]]
            if declaring:
                used_in.update((name, m) for m in declaring)
            elif owners:
                undeclared[name].add(rel)
    unused = sorted(f"{n} ({m})" if len(manifests) > 1 else n
                    for m in manifests for n in runtime[m]
                    if (n, m) not in used_in and not n.startswith("@types/"))
    return {
        "manifests": manifests,
        "imported_not_declared": [{"name": n, "files": sorted(f)[:3]} for n, f in sorted(undeclared.items())],
        "declared_not_imported": unused,
        "no_manifest": bool(used) and not manifests,
        "node_modules_missing": [m for m in manifests
                                 if not os.path.isdir(os.path.join(root, manifest_dir(m), "node_modules"))
                                 and not os.path.isdir(os.path.join(root, "node_modules"))],
    }


# ------------------------------------------------------------------ everything else

def find_duplicates(sources, limit):
    """Blocks of DUP_WINDOW or more identical significant lines that appear in two places."""
    index = defaultdict(list)
    prepared = {}
    for rel, text in sources.items():
        kept = []
        for lineno, line in enumerate(text.splitlines(), 1):
            s = re.sub(r"\s+", " ", line.strip())
            if len(s) < 12 or s.startswith(("import ", "from ", "#", "//", "*", "/*", "using ", "package ")):
                continue
            kept.append((lineno, s))
        prepared[rel] = kept
        for i in range(len(kept) - DUP_WINDOW + 1):
            key = hash("\n".join(s for _, s in kept[i:i + DUP_WINDOW]))
            index[key].append((rel, i))
    runs = defaultdict(list)
    for places in index.values():
        if len(places) < 2 or len(places) > 6:
            continue
        first = places[0]
        for other in places[1:]:
            if other[0] == first[0] and abs(other[1] - first[1]) < DUP_WINDOW:
                continue
            runs[(first[0], other[0], other[1] - first[1])].append(first[1])
    found = []
    for (file_a, file_b, offset), starts in runs.items():
        starts.sort()
        begin = prev = starts[0]
        for s in starts[1:] + [None]:
            if s is not None and s == prev + 1:
                prev = s
                continue
            length = prev - begin + DUP_WINDOW
            a_line = prepared[file_a][begin][0]
            b_line = prepared[file_b][begin + offset][0]
            found.append({"lines": length, "a": f"{file_a}:{a_line}", "b": f"{file_b}:{b_line}"})
            if s is not None:
                begin = prev = s
    found.sort(key=lambda d: -d["lines"])
    return found[:limit]


def git_info(root):
    if not shutil.which("git"):
        return None

    def run(*args):
        try:
            result = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True,
                                    timeout=15, encoding="utf-8", errors="replace")
        except (OSError, subprocess.SubprocessError):
            return None
        return result.stdout.strip() if result.returncode == 0 else None

    if run("rev-parse", "--is-inside-work-tree") != "true":
        return None
    status = run("status", "--porcelain") or ""
    tracked = (run("ls-files") or "").splitlines()
    sensitive = [f for f in tracked if is_env_file(os.path.basename(f)) or re.search(
        r"(\.pem|\.key|\.p12|\.pfx|id_rsa|id_ed25519|credentials\.json|secrets?\.(json|ya?ml|toml))$", f, re.I)]
    return {
        "branch": run("branch", "--show-current") or "(detached)",
        "last_commit": run("log", "-1", "--format=%cs %s") or "(no commits)",
        "commits": run("rev-list", "--count", "HEAD") or "0",
        "uncommitted_files": len([l for l in status.splitlines() if l.strip()]),
        "tracked_sensitive_files": sensitive[:10],
    }


def find_tools(root, languages):
    wanted = list(TOOLS["any"])
    for lang in languages:
        key = "JavaScript" if lang in JS_LANGS else "C" if lang.startswith("C") and lang != "C#" else lang
        wanted += TOOLS.get(key, [])
    available, missing = [], []
    for tool in dict.fromkeys(wanted):
        (available if shutil.which(tool) else missing).append(tool)
    extra = []
    if "Python" in languages:
        import importlib.util
        for module in PY_MODULE_TOOLS:
            cli = module.replace("_", "-")
            if cli in available:
                continue
            try:
                spec = importlib.util.find_spec(module)
            except (ImportError, ValueError):
                spec = None
            if spec is not None:
                extra.append(f"python -m {module}")
                if cli in missing:
                    missing.remove(cli)
    local_bin = os.path.join(root, "node_modules", ".bin")
    if os.path.isdir(local_bin):
        names = {os.path.splitext(n)[0] for n in os.listdir(local_bin)}
        for tool in ("eslint", "tsc", "jest", "vitest", "mocha", "prettier", "biome", "playwright"):
            if tool in names:
                extra.append(f"npx {tool} (project-local)")
                if tool in missing:
                    missing.remove(tool)
    return {"available": available + extra, "not_found": missing}


def new_report(target):
    return {
        "root": target, "languages": {}, "manifests": [], "lockfiles": [], "commands": [],
        "entry_points": [], "docs": {}, "env_files": [], "largest_files": [],
        "tests": {"files": [], "functions": 0, "assertions": 0, "no_assert": [], "tautologies": [],
                  "thin_files": []},
        "hotspots": [], "risks": [], "swallowed": [], "secrets": [], "markers": [], "debug": [],
        "parse_errors": [], "skipped_large": [],
    }


def note_project_file(out, rel, single_file):
    """Record manifests, lockfiles, docs, CI and env files. Returns True when the file must not be read."""
    base = os.path.basename(rel)
    low = base.lower()
    depth = rel.count("/")
    if is_env_file(base):
        out["env_files"].append(rel)
        return True
    if base in MANIFESTS or re.match(r"requirements.*\.(txt|in)$", low) or low.endswith((".csproj", ".sln")):
        if depth <= 2:
            out["manifests"].append(rel)
    if base in LOCKFILES:
        out["lockfiles"].append(rel)
        return True
    if depth <= 1 and not single_file:
        if low.startswith("readme"):
            out["docs"].setdefault("readmes", []).append(rel)
        elif low.startswith(("license", "licence", "copying")):
            out["docs"]["license"] = rel
        elif low.startswith("changelog"):
            out["docs"]["changelog"] = rel
        elif low in ("claude.md", "agents.md", "contributing.md"):
            out["docs"].setdefault("guides", []).append(rel)
    if rel.startswith(".github/workflows/") or low in (".gitlab-ci.yml", "jenkinsfile", "azure-pipelines.yml"):
        out["docs"].setdefault("ci", []).append(rel)
    return False


def count_js_tests(out, rel, text):
    tests = len(JS_TEST_CALL.findall(text))
    asserts = len(JS_ASSERT.findall(text))
    out["tests"]["functions"] += tests
    out["tests"]["assertions"] += asserts
    if tests and asserts < tests:
        out["tests"]["thin_files"].append({"file": rel, "tests": tests, "assertions": asserts})


def scan_lines(out, rel, text, lang, test_file):
    """Line-by-line patterns: markers, debug output, secrets, risky calls, constant assertions."""
    for lineno, line in enumerate(text.splitlines(), 1):
        if len(line) > 1000:
            continue
        stripped = line.strip()
        if test_file and TAUTOLOGY.search(line):
            out["tests"]["tautologies"].append({"file": rel, "line": lineno, "text": stripped[:140]})
        if MARKER.search(line):
            out["markers"].append({"file": rel, "line": lineno, "text": stripped[:140]})
        if DEBUG_LEFTOVER.search(line):
            out["debug"].append({"file": rel, "line": lineno, "text": stripped[:140]})
        secret = SECRET_FORMAT.search(line)
        if secret:
            out["secrets"].append({"file": rel, "line": lineno, "kind": "looks like a real credential format",
                                   "text": mask(secret.group(0))})
        else:
            assign = None if test_file else SECRET_ASSIGN.search(line)
            if assign and not ENV_READ.search(line) and not SECRET_PLACEHOLDER.match(assign.group(3).strip()) \
                    and " " not in assign.group(3).strip():
                out["secrets"].append({"file": rel, "line": lineno,
                                       "kind": "literal assigned to a secret-like name",
                                       "text": f"{assign.group(1)} = {mask(assign.group(3))}"})
        if lang == "Python" and stripped.startswith("#"):
            continue
        if stripped.startswith(("//", "*", "/*")):
            continue
        for kind, pattern in RISK_PATTERNS:
            if kind.startswith("SQL") and lang == "Python":
                continue  # handled on the syntax tree
            if pattern.search(line):
                out["risks"].append({"file": rel, "line": lineno, "kind": kind + (" (test file)" if test_file else ""),
                                     "text": stripped[:140]})


def commands_and_entry_points(root, out, rels):
    """Run commands and entry points declared in package.json, Makefile, pyproject.toml and scripts."""
    for rel in out["manifests"]:
        base = os.path.basename(rel)
        if base == "package.json":
            try:
                data = json.loads(read_text(os.path.join(root, rel)) or "{}")
            except ValueError:
                data = {}
            if isinstance(data, dict):
                for name, command in (data.get("scripts") or {}).items():
                    out["commands"].append(f"npm run {name}  ->  {command}  ({rel})")
                for key in ("main", "module"):
                    if isinstance(data.get(key), str):
                        out["entry_points"].append(f"{data[key]} (package.json {key})")
                bins = data.get("bin")
                if isinstance(bins, str):
                    out["entry_points"].append(f"{bins} (package.json bin)")
                elif isinstance(bins, dict):
                    out["entry_points"] += [f"{v} (package.json bin: {k})" for k, v in bins.items()]
        elif base == "Makefile":
            text = read_text(os.path.join(root, rel)) or ""
            targets = re.findall(r"^([A-Za-z][\w\-]*)\s*:(?!=)", text, re.M)
            if targets:
                out["commands"].append("make targets: " + ", ".join(dict.fromkeys(targets)) + f"  ({rel})")
        elif base == "pyproject.toml":
            text = read_text(os.path.join(root, rel)) or ""
            tools = sorted(set(re.findall(r"^\[tool\.([\w\-]+)", text, re.M)))
            if tools:
                out["commands"].append("pyproject tool sections: " + ", ".join(tools) + f"  ({rel})")
            scripts = re.search(r"^\[project\.scripts\]\s*\n(.*?)(?:\n\[|\Z)", text, re.M | re.S)
            if scripts:
                out["entry_points"] += [f"{l.strip()} (pyproject script)" for l in scripts.group(1).splitlines() if "=" in l]
    for rel in rels:
        if rel.lower().endswith((".bat", ".cmd", ".sh", ".ps1")) and rel.count("/") <= 1:
            out["commands"].append(f"script: {rel}")


def dedupe_findings(out):
    for key in ("risks", "swallowed", "secrets"):
        seen, unique = set(), []
        for item in sorted(out[key], key=lambda i: (i["file"], i["line"], i["kind"])):
            if (item["file"], item["line"], item["kind"]) not in seen:
                seen.add((item["file"], item["line"], item["kind"]))
                unique.append(item)
        out[key] = unique


def is_generated(text):
    head = text[:400].lower()
    return "do not edit" in head or "@generated" in head or "auto-generated" in head or "autogenerated" in head


def scan(target, max_items):
    target = os.path.abspath(target)
    only_file = target if os.path.isfile(target) else None
    root = os.path.dirname(target) if only_file else target

    out = new_report(target)
    rels, sources, sizes = [], {}, []
    py_imports, js_imports = {}, {}
    gitignore = ""

    for full, rel in walk(root, only_file):
        rels.append(rel)
        if rel == ".gitignore":
            gitignore = read_text(full) or ""
        if note_project_file(out, rel, bool(only_file)):
            continue
        low = os.path.basename(rel).lower()
        lang = LANG_BY_EXT.get(os.path.splitext(low)[1])
        if not lang or low.endswith((".min.js", ".min.css", ".bundle.js", ".d.ts")):
            continue
        text = read_text(full)
        if text is None:
            out["skipped_large"].append(rel)
            continue
        if is_generated(text):
            continue
        total, code = count_lines(text, lang)
        entry = out["languages"].setdefault(lang, {"files": 0, "lines": 0, "code_lines": 0})
        entry["files"] += 1
        entry["lines"] += total
        entry["code_lines"] += code
        if lang in ("CSS", "SQL"):
            continue
        sizes.append((code, rel))
        test_file = is_test_file(rel)
        if test_file:
            out["tests"]["files"].append(rel)
        else:
            sources[rel] = text

        if lang == "Python":
            py_imports[rel] = analyse_python(rel, text, out, test_file)
            if re.search(r"""^if\s+__name__\s*==\s*["']__main__["']""", text, re.M) and not test_file:
                out["entry_points"].append(rel)
        elif lang in BRACE_LANGS:
            analyse_braces(rel, text, lang, out, test_file)
        if lang in JS_LANGS:
            js_imports[rel] = set(JS_IMPORT.findall(text))
            if test_file:
                count_js_tests(out, rel, text)
        scan_lines(out, rel, text, lang, test_file)

    commands_and_entry_points(root, out, rels)
    out["env_files"] = [{"file": f, "git_ignored_by_name": bool(re.search(
        r"(?m)^\s*(\*?\.env\*?|\*\*/\.env\*?|" + re.escape(os.path.basename(f)) + r")\s*$", gitignore))}
        for f in out["env_files"]]
    out["largest_files"] = [{"file": rel, "code_lines": code} for code, rel in sorted(sizes, reverse=True)[:max_items]]
    out["hotspots"].sort(key=lambda h: -h["length"])
    out["single_file"] = bool(only_file)
    dedupe_findings(out)
    out["dependencies"] = {}
    if py_imports:
        out["dependencies"]["python"] = check_python_deps(root, rels, py_imports)
    if js_imports or any(os.path.basename(r) == "package.json" for r in rels):
        out["dependencies"]["javascript"] = check_js_deps(root, rels, js_imports)
    out["duplicates"] = find_duplicates(sources, max_items) if len(sources) <= 1500 else []
    out["git"] = None if only_file else git_info(root)
    languages = sorted(out["languages"], key=lambda l: -out["languages"][l]["code_lines"])
    out["tools"] = find_tools(root, languages)
    return out


def render_block(title, items, fmt, max_items, empty="- none found"):
    lines = ["", f"## {title} ({len(items)})"]
    shown = items[:max_items]
    lines += [fmt(i) for i in shown] or [empty]
    if len(items) > len(shown):
        lines.append(f"- ... and {len(items) - len(shown)} more")
    return lines


def render_overview(r):
    out = ["", "## Overview"]
    if r["languages"]:
        for lang, v in sorted(r["languages"].items(), key=lambda kv: -kv[1]["code_lines"]):
            out.append(f"- {lang}: {human(v['code_lines'])} code lines in {v['files']} files")
    else:
        out.append("- no source files recognised")
    out.append("- Manifests and config: " + (", ".join(r["manifests"]) or "none"))
    if r["lockfiles"]:
        out.append("- Lockfiles: " + ", ".join(r["lockfiles"]))
    docs = r["docs"]
    if not r["single_file"]:
        out.append(f"- README: {', '.join(docs.get('readmes', [])) or 'missing'}; "
                   f"licence: {docs.get('license', 'missing')}; CI: {', '.join(docs.get('ci', [])) or 'none'}"
                   + (f"; guides: {', '.join(docs['guides'])}" if docs.get("guides") else ""))
    out.append("- Entry points: " + ("; ".join(dict.fromkeys(r["entry_points"][:12])) or "none detected"))
    if r["commands"]:
        out.append("- Run and test commands found:")
        out += [f"  - {c}" for c in r["commands"][:15]]
    git = r["git"]
    if git:
        out.append(f"- Git: branch {git['branch']}, {git['commits']} commits, last: {git['last_commit']}; "
                   f"{git['uncommitted_files']} uncommitted files")
        if git["tracked_sensitive_files"]:
            out.append("  - sensitive-looking files TRACKED by git: " + ", ".join(git["tracked_sensitive_files"]))
    elif not r["single_file"]:
        out.append("- Git: not a git repository (or git not installed)")
    for env in r["env_files"]:
        out.append(f"- Environment file present: {env['file']} (not opened; "
                   f"{'named in .gitignore' if env['git_ignored_by_name'] else 'NOT named in the root .gitignore'})")
    if r["skipped_large"]:
        out.append("- Skipped (too large or binary): " + ", ".join(r["skipped_large"][:8]))
    out += ["", "## Checking tools"]
    out.append("- Installed: " + (", ".join(r["tools"]["available"]) or "none"))
    out.append("- Not installed: " + (", ".join(r["tools"]["not_found"]) or "none"))
    return out


def render_tests(r, max_items):
    tests = r["tests"]
    out = ["", "## Tests", f"- {len(tests['files'])} test files, about {tests['functions']} test functions"]
    if tests["files"]:
        out.append("  - " + ", ".join(tests["files"][:8]) + (" ..." if len(tests["files"]) > 8 else ""))
    for item in tests["no_assert"][:max_items]:
        out.append(f"- test with no assertion: {item['file']}:{item['line']} {item['name']}")
    for item in tests["thin_files"][:max_items]:
        out.append(f"- fewer assertions than tests: {item['file']} ({item['tests']} tests, {item['assertions']} assertions)")
    for item in tests["tautologies"][:max_items]:
        out.append(f"- assertion that cannot fail: {item['file']}:{item['line']} {item['text']}")
    return out


def render_dependencies(r, max_items):
    out = ["", "## Dependencies"]
    deps = r["dependencies"]
    if not deps:
        out.append("- no Python or JavaScript imports analysed")
    for label, d in deps.items():
        out.append(f"- {label}: manifests: {', '.join(d['manifests']) or 'none'}")
        if d.get("no_manifest"):
            names = ", ".join(d.get("third_party_imports", {})) if label == "python" else "see imports"
            out.append(f"  - third-party imports but no dependency manifest: {names}")
        for item in d["imported_not_declared"][:max_items]:
            out.append(f"  - imported but not declared: {item['name']} (in {', '.join(item['files'])})")
        if d["declared_not_imported"]:
            out.append("  - declared but never imported: " + ", ".join(d["declared_not_imported"][:max_items]))
        if label == "javascript" and d["node_modules_missing"]:
            out.append("  - node_modules is not installed for: " + ", ".join(d["node_modules_missing"]))
    return out


LEAD_SECTIONS = [
    ("Leads: possible hard-coded secrets (values masked)", "secrets",
     lambda s: f"- {s['file']}:{s['line']} {s['kind']}: {s['text']}"),
    ("Leads: security-sensitive patterns", "risks", lambda s: f"- {s['file']}:{s['line']} [{s['kind']}] {s['text']}"),
    ("Leads: errors that may be swallowed", "swallowed", lambda s: f"- {s['file']}:{s['line']} [{s['kind']}] {s['text']}"),
    ("Leads: unfinished or placeholder code", "markers", lambda s: f"- {s['file']}:{s['line']} {s['text']}"),
    ("Leads: debug leftovers", "debug", lambda s: f"- {s['file']}:{s['line']} {s['text']}"),
    ("Leads: duplicated blocks", "duplicates", lambda d: f"- about {d['lines']} matching lines: {d['a']} and {d['b']}"),
]


def render(r, max_items):
    out = [f"# Code scan: {r['root']}", "",
           "Everything below is a lead to check by reading the code. It is not a list of findings."]
    out += render_overview(r)
    out += render_tests(r, max_items)
    if "Python" in r["languages"]:
        out += render_block("Python files that do not parse", r["parse_errors"],
                            lambda e: f"- {e['file']}:{e['line']} {e['text']}", max_items, "- every Python file parses")
    out += ["", "## Largest source files"]
    out += [f"- {f['file']} ({human(f['code_lines'])} code lines)" for f in r["largest_files"]] or ["- none"]
    out += render_block("Long or complex functions", r["hotspots"],
                        lambda h: f"- {h['file']}:{h['line']} {h['name']} ({h['why']})", max_items)
    out += render_dependencies(r, max_items)
    for title, key, fmt in LEAD_SECTIONS:
        out += render_block(title, r[key], fmt, max_items)
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="Read-only overview of a code project for a quality review")
    parser.add_argument("path", help="project directory, or a single source file")
    parser.add_argument("--json", action="store_true", help="output JSON")
    parser.add_argument("--max-items", type=int, default=25, help="cap for each list (default 25)")
    args = parser.parse_args()
    if not os.path.exists(args.path):
        print(f"Not found: {args.path}", file=sys.stderr)
        return 2
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except AttributeError:
        pass
    result = scan(args.path, args.max_items)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else render(result, args.max_items))
    return 0


if __name__ == "__main__":
    sys.exit(main())
