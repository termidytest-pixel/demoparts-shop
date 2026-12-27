"""After Claude edits a Python file: a style check and a type check of that file only.

The edit stays. Exit code 2 shows the errors to Claude. The settings are in pyproject.toml.
"""
import json
import subprocess
import sys
from pathlib import Path

TOOLS = Path(sys.executable).parent  # .venv/bin

path = Path(json.load(sys.stdin)["tool_input"]["file_path"]).resolve()
root = next((folder for folder in path.parents if (folder / "pyproject.toml").exists()), None)
if path.suffix != ".py" or root is None or "migrations" in path.parts:
    sys.exit(0)

errors = ""
for command in (["ruff", "check", "--quiet", "--output-format=concise"], ["mypy", "--no-error-summary"]):
    done = subprocess.run([TOOLS / command[0], *command[1:], path.relative_to(root)],
                          cwd=root, capture_output=True, text=True)
    if done.returncode:
        errors += done.stdout + done.stderr

if errors:
    print(errors, file=sys.stderr)
    sys.exit(2)
