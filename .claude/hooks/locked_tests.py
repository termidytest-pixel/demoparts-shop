"""Which tests that are already on main does a new version of a test file change?

Used by before_edit.py and before_commit.py. It compares parsed code, so comments,
blank lines and new tests are free. Helpers and constants are not locked.
"""
import ast
import subprocess
from pathlib import Path

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def is_test_file(name):
    return Path(name).name.startswith("test") and name.endswith(".py")


def read_tests(source):
    """Every test by its name. A class with tests counts too, by its bases and decorators."""
    found = {}
    for node in ast.parse(source).body:
        if isinstance(node, FUNCTIONS) and node.name.startswith("test"):
            found.setdefault(node.name, []).append(ast.dump(node))
        if isinstance(node, ast.ClassDef):
            tests = [item for item in node.body if isinstance(item, FUNCTIONS) and item.name.startswith("test")]
            for test in tests:
                found.setdefault(f"{node.name}.{test.name}", []).append(ast.dump(test))
            if tests:
                node.body = []
                found.setdefault(f"class {node.name}", []).append(ast.dump(node))
    return found


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def tests_at(root, revision, name):
    shown = git(root, "show", f"{revision}:{name}")
    return read_tests(shown.stdout) if shown.returncode == 0 else {}


def changed_tests(root, name, new_source):
    """The locked tests that new_source changes or loses.

    Locked is what stood on main when the branch left it. A version that is on main now,
    or that the architect already committed on this branch, is fine too.
    """
    start = git(root, "merge-base", "HEAD", "main")
    start.check_returncode()
    allowed = [tests_at(root, revision, name) for revision in (start.stdout.strip(), "main", "HEAD")]
    if not allowed[0]:
        return []
    try:
        new = read_tests(new_source)
    except SyntaxError as error:
        return [f"(cannot read the file: {error})"]
    return [test for test in allowed[0] if all(new.get(test) != version.get(test) for version in allowed)]
