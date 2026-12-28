"""Before every commit, by Claude or by a person: no key, no changed test of main, no changed Oscar.

Started by .githooks/pre-commit in the top folder of the repository. Any error stops the commit.
"""
import base64
import csv
import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

from locked_tests import changed_tests, is_test_file

KEY_SHAPES = re.compile(
    r"ATATT[\w=-]{20,}"  # Atlassian
    r"|sk-ant-[\w-]{20,}"  # Anthropic
    r"|gh[pousr]_\w{30,}|github_pat_\w{30,}"
    r"|AKIA[0-9A-Z]{16}"  # AWS
    r"|-----BEGIN [A-Z ]*PRIVATE KEY"
    r"|django-insecure-\S{20,}")
KEY_NAME = re.compile(r"key|token|secret", re.IGNORECASE)
KEY_IN_QUOTES = re.compile(r"""(key|token|secret)\w*['"]?\s*[:=]\s*['"][^'"\s]{20,}['"]""", re.IGNORECASE)


def git(*args):
    done = subprocess.run(["git", *args], capture_output=True, check=True)
    return done.stdout.decode(errors="replace")


def our_real_keys():
    """The values in .env whose names say that they are keys.

    Claude's sandbox keeps .env closed and sets SANDBOX_RUNTIME. Only there the commit goes on without them.
    """
    try:
        text = Path(".env").read_text()
    except FileNotFoundError:
        return []
    except PermissionError:
        if os.environ.get("SANDBOX_RUNTIME") != "1":
            sys.exit("Commit stopped: .env does not open, so the added lines cannot be compared with our real keys")
        print("Not compared with our real keys: the sandbox keeps .env closed. All other checks run.", file=sys.stderr)
        return []
    pairs = [line.split("=", 1) for line in text.splitlines() if "=" in line]
    values = [value.strip().strip("'\"") for name, value in pairs if KEY_NAME.search(name)]
    return [value for value in values if len(value) >= 8]


def find_keys():
    """Look at the added lines only. Say where a key is, never what it is."""
    real_keys = our_real_keys()
    for name in git("diff", "--cached", "--name-only", "--no-renames", "--diff-filter=d", "-z").split("\0")[:-1]:
        if Path(name).name == ".env":
            yield f"{name}: this file holds our keys and stays out of git"
        number = 0
        for line in git("diff", "--cached", "-U0", "--no-renames", "--no-color", "--no-ext-diff", "--", name).split("\n"):
            if start := re.match(r"@@ -\S+ \+(\d+)", line):
                number = int(start[1])
            elif number and line.startswith("+"):
                if KEY_SHAPES.search(line) or KEY_IN_QUOTES.search(line) or any(key in line for key in real_keys):
                    yield f"{name}:{number}: this looks like a key. Read it from the environment"
                number += 1


def find_changed_tests():
    start = git("merge-base", "HEAD", "main").strip()
    for name in git("diff", "--cached", "--name-only", "--no-renames", "-z", start).split("\0")[:-1]:
        if is_test_file(name):
            staged = subprocess.run(["git", "show", f":{name}"], capture_output=True, text=True)
            for test in changed_tests(".", name, staged.stdout):  # a deleted file is empty
                yield f"{name}: {test} is already on main and stays as it is. Add a new test"


def find_changed_oscar():
    """Compare Oscar with the checksums that pip saved when it installed it."""
    for record in Path(".venv/lib").glob("python*/site-packages/django_oscar-*.dist-info/RECORD"):
        packages = record.parents[1]
        for name, checksum, _ in csv.reader(record.open()):
            if checksum:
                file = packages / name
                digest = hashlib.sha256(file.read_bytes()).digest() if file.exists() else b""
                if "sha256=" + base64.urlsafe_b64encode(digest).decode().rstrip("=") != checksum:
                    yield f"{name}: Oscar in .venv was changed. Install it again with pip"


problems = [*find_keys(), *find_changed_oscar()]
if os.environ.get("TESTS_MAY_CHANGE") != "1":
    problems += find_changed_tests()
if problems:
    sys.exit("Commit stopped:\n" + "\n".join(problems))
