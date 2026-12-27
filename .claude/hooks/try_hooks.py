"""Try every hook by hand, with one bad action and one good one.

    .venv/bin/python .claude/hooks/try_hooks.py          all of them
    .venv/bin/python .claude/hooks/try_hooks.py key      only one

Everything happens in a temporary folder: a small git repository with a copy of Oscar.
The edit hooks are started exactly as .claude/settings.json says.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
PACKAGES = Path(".venv/lib/python3.12/site-packages")
OSCAR_FILE = PACKAGES / "oscar/defaults.py"
SHOP_FILE = Path("demoparts/shop.py")
TEST_FILE = Path("demoparts/tests/test_shop.py")
OLD_TEST = "def test_price():\n    assert 1 + 1 == 2\n"
WEAK_TEST = "def test_price():\n    assert True\n"
NEW_TEST = "\n\ndef test_stock():\n    assert 2 + 2 == 4\n"
INVENTED_KEY = 'API_TOKEN = "' + "a1b2" * 8 + '"\n'


def run(repo, *command, text=""):
    env = {name: value for name, value in os.environ.items() if name != "TESTS_MAY_CHANGE"}
    done = subprocess.run(command, cwd=repo, input=text, capture_output=True, text=True, env=env)
    return done.returncode, done.stdout + done.stderr


def make_repo(repo):
    """A main with one shop file and one test, a copy of Oscar, and a branch for the ticket."""
    for name in (".claude/hooks", ".githooks", "pyproject.toml"):
        if (PROJECT / name).is_dir():
            shutil.copytree(PROJECT / name, repo / name)
        elif (PROJECT / name).exists():
            shutil.copy(PROJECT / name, repo / name)
    for source in (PROJECT / PACKAGES).glob("*oscar*"):
        shutil.copytree(source, repo / PACKAGES / source.name)
    (repo / ".venv/bin").mkdir()
    (repo / ".venv/bin/python").symlink_to(sys.executable)
    (repo / ".gitignore").write_text(".venv/\n__pycache__/\n")
    (repo / TEST_FILE).parent.mkdir(parents=True)
    (repo / TEST_FILE).write_text(OLD_TEST)
    (repo / SHOP_FILE).write_text("PARTS = 6\n")
    for command in ("init -q -b main", "config user.name Try", "config user.email try@example.com",
                    "add .", "commit -q -m start", "switch -q -c ticket", "config core.hooksPath .githooks"):
        code, output = run(repo, "git", *command.split())
        assert code == 0, output


def hook(repo, event, tool, **tool_input):
    """Start the hooks of this event as Claude Code does. Without settings there are none."""
    settings = PROJECT / ".claude/settings.json"
    groups = json.loads(settings.read_text()).get("hooks", {}).get(event, []) if settings.exists() else []
    for group in groups:
        if tool not in group["matcher"].split("|"):
            continue
        for item in group["hooks"]:
            command = [part.replace("${CLAUDE_PROJECT_DIR}", str(PROJECT)) for part in [item["command"], *item["args"]]]
            code, output = run(repo, *command, text=json.dumps({"tool_name": tool, "tool_input": tool_input}))
            if code:
                return code, output
    return 0, ""


def after_edit(repo, content):
    (repo / SHOP_FILE).write_text(content)
    return hook(repo, "PostToolUse", "Edit", file_path=str(repo / SHOP_FILE))


def before_edit(repo, file, old, new):
    return hook(repo, "PreToolUse", "Edit", file_path=str(repo / file), old_string=old, new_string=new)


def commit(repo, file, content):
    (repo / file).write_text(content)
    run(repo, "git", "add", ".")
    return run(repo, "git", "commit", "-q", "--allow-empty", "-m", "try")


# name: (bad action, good action, a word that the answer to the bad one must have)
CHECKS = {
    "style": (lambda repo: after_edit(repo, "import os\n"),
              lambda repo: after_edit(repo, "PARTS = 7\n"), "F401"),
    "types": (lambda repo: after_edit(repo, 'parts: int = "six"\n'),
              lambda repo: after_edit(repo, "parts: int = 6\n"), "[assignment]"),
    "oscar-edit": (lambda repo: before_edit(repo, OSCAR_FILE, "OSCAR", "OTHER"),
                   lambda repo: before_edit(repo, SHOP_FILE, "6", "7"), ".venv"),
    "test-edit": (lambda repo: before_edit(repo, TEST_FILE, OLD_TEST, WEAK_TEST),
                  lambda repo: before_edit(repo, TEST_FILE, OLD_TEST, OLD_TEST + NEW_TEST), "test_price"),
    "key": (lambda repo: commit(repo, SHOP_FILE, INVENTED_KEY),
            lambda repo: commit(repo, SHOP_FILE, 'import os\n\nAPI_TOKEN = os.environ["API_TOKEN"]\n'), "key"),
    "test-commit": (lambda repo: commit(repo, TEST_FILE, WEAK_TEST),
                    lambda repo: commit(repo, TEST_FILE, OLD_TEST + NEW_TEST), "test_price"),
    "oscar-commit": (lambda repo: commit(repo, OSCAR_FILE, "# changed\n"),
                     lambda repo: commit(repo, SHOP_FILE, "PARTS = 7\n"), "oscar/defaults.py"),
}


def main():
    names = sys.argv[1:] or list(CHECKS)
    if unknown := set(names) - set(CHECKS):
        sys.exit(f"No check named {', '.join(unknown)}. There are: {', '.join(CHECKS)}")
    wrong = 0
    for name in names:
        bad, good, word = CHECKS[name]
        for kind, action in (("bad", bad), ("good", good)):
            with tempfile.TemporaryDirectory() as folder:
                repo = Path(folder).resolve()
                make_repo(repo)
                code, output = action(repo)
            right = (code != 0 and word in output) if kind == "bad" else code == 0
            wrong += not right
            answer = "stopped or reported" if code else "passed"
            print(f"{'ok   ' if right else 'WRONG'} {name:13} {kind:5} {answer}")
            if not right and output:
                print(output)
    sys.exit(f"{wrong} wrong answers" if wrong else 0)


if __name__ == "__main__":
    main()
