"""Before Claude edits a file: nothing in .venv, and no change to a test that is on main.

Exit code 2 stops the edit, and Claude reads the reason.
"""
import json
import sys
from pathlib import Path

from locked_tests import changed_tests, git, is_test_file


def stop(reason):
    print(reason, file=sys.stderr)
    sys.exit(2)


tool_input = json.load(sys.stdin)["tool_input"]
path = Path(tool_input["file_path"]).resolve()

if ".venv" in [part.lower() for part in path.parts]:
    stop("Stopped: nobody edits Oscar or anything else in .venv. Our code goes into demoparts/.")

if is_test_file(path.name) and path.exists():
    root = git(path.parent, "rev-parse", "--show-toplevel").stdout.strip()
    if root:
        if "content" in tool_input:  # Write
            new = tool_input["content"]
        else:  # Edit
            count = -1 if tool_input.get("replace_all") else 1
            new = path.read_text().replace(tool_input["old_string"], tool_input["new_string"], count)
        if changed := changed_tests(root, path.relative_to(root).as_posix(), new):
            stop(f"Stopped: already on main, so it stays as it is: {', '.join(changed)}. "
                 "Add a new test instead. If the rule itself changed, ask the architect to change the test.")
