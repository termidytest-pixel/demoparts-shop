# SHOP-35 R-00: Hooks that hold the rules when we are in a hurry

## Context
CLAUDE.md is advice, and yesterday it was broken in a hurry. Four rules become scripts: Python errors are shown at once, Oscar and the tests on `main` stay as they are, no key gets into a commit, and each hook can be tried by hand. No shop code changes.

Ticket (created after the yes, number from Jira): "Hooks that hold the rules when we are in a hurry", label R-00. `Reason: advice in CLAUDE.md was broken in a hurry, so a script must stop it.`

## Decisions

1. **Two layers.** Claude Code hooks answer at the moment of the edit. A git pre-commit hook checks again, because Claude Code's edit hooks do not see a file changed by a shell command (`sed`), or by a person in an editor.

   | Rule | At the edit (Claude) | At the commit (everybody) |
   |---|---|---|
   | Style and types | shows the errors | - |
   | Oscar in `.venv` | stopped | stopped |
   | Test already on `main` | stopped | stopped |
   | Key in the code | - | stopped |

2. **Style: ruff. Types: mypy.** Both pinned in `tools/requirements.txt`, installed only into `.venv`. mypy reports only the edited file and treats Django and Oscar as unknown types: fewer findings, but no extra packages and no false alarms from Oscar. The hook does not undo or reformat the edit. Copied migrations are skipped.

3. **What "a test on main" means.** Every `test_*` function that exists where the branch left `main` must still be there, once, with the same code and decorators, and its class with the same bases and decorators. The scripts compare parsed code, so comments, blank lines and new tests in the same file are free.
   - Helpers, constants and `base.py` stay editable. So a weaker helper can still weaken a test; that remains for the review.
   - **Cost, measured on our history:** 7 earlier merges changed existing tests, mostly to add a rule number to a name or because a new rule changed the result. From now on such a ticket adds a new test.
   - **When a rule really changes**, you edit the test yourself and commit with `TESTS_MAY_CHANGE=1 git commit ...`. Only the test check is skipped. Claude is denied this.

4. **Oscar at the commit** is compared with the checksums pip saved at installation. Today: 1072 files, 0 differ, 0.2 seconds. Installing another Oscar version with pip still works.

5. **Keys: our own short script**, not gitleaks, which pip does not install. It reads only the added lines and stops:
   - known shapes: Atlassian, Anthropic, GitHub, AWS, private key, `django-insecure-`
   - a quoted text of 20+ characters given to a name with `key`, `token` or `secret`
   - the real values of such names in our `.env`, whatever their shape
   - the file `.env` itself

   It prints file, line and reason, never the key. Tried on all of `main`'s history, the shapes and names found one thing: the real `SECRET_KEY`. That old line does not block commits; replacing it stays in SHOP-1.

6. **If a hook itself breaks, it stops the action** for the two "stopped" hooks (`onFailure: "block"`; a missing `.venv` stops the commit). The style and type hook only reports.

## Steps

1. **`tools/requirements.txt`**: add `ruff==0.17.8`, `mypy==2.5.0`; install into `.venv`.
2. **`pyproject.toml`** (new): settings for ruff and mypy only. `.gitignore`: their two cache folders.
   Run both over all files first and report the number of old findings. If a test on `main` has one, the setting is loosened, not the test.
3. **`.claude/hooks/try_hooks.py`**, written first, so that every bad action is seen to go through before its hook exists.
4. **`.claude/hooks/`**, about 20 to 50 lines each:
   - `after_edit.py`: ruff and mypy on the edited file
   - `before_edit.py`: refuses `.venv` and changed tests
   - `before_commit.py`: keys, tests, Oscar
   - `locked_tests.py`: the comparison that the last two share
5. **`.githooks/pre-commit`**: starts `before_commit.py`. Turned on once per clone with `git config core.hooksPath .githooks`; all worktrees share that setting.
6. **`.claude/settings.json`** (new on `main`): `PreToolUse` and `PostToolUse` for `Edit|Write`, and deny rules for Claude on `git commit --no-verify` / `-n`, `hooksPath` and `TESTS_MAY_CHANGE`.
7. **`CLAUDE.md`**: the setup lines, "No linter is configured" corrected, and one short paragraph on the hooks. `docs/plans/<ticket>/plan.md`: this plan.

## Checks by hand

`.venv/bin/python .claude/hooks/try_hooks.py`, or with one name, such as `key`. It works in a temporary folder with its own small git repository and a copy of Oscar, and runs the commands that stand in `settings.json`, so the wiring is tested too.

| Name | Bad action, must be stopped or reported | Good action, must pass |
|---|---|---|
| `style` | unused import | clean file |
| `types` | text given to an `int` | right type |
| `oscar-edit` | edit a file of Oscar | edit a file in `demoparts/` |
| `test-edit` | change a test on `main` | add a test to the same file |
| `key` | commit an invented key | commit `os.environ[...]` |
| `test-commit` | commit a test changed with a shell command | commit a new test |
| `oscar-commit` | commit with a changed Oscar copy | commit with a clean copy |

It prints one line for each action and ends with an error if any answer is wrong.

## Verification
- `try_hooks.py`: 14 right answers, after the bad ones were seen to go through without hooks.
- Live, in this session: an edit with an unused import shows the error, and an attempt to edit an Oscar file is refused.
- `python manage.py check` and `python manage.py test` pass, with no file under `demoparts/` changed.
- One commit on the ticket's branch, through the new hook. No merge, no push.

## Limits
- These hooks stop haste, not intent: a person can use `--no-verify`, the deny rules match only the usual spellings, and Claude can still edit the hooks, which shows in the diff.
- An Oscar file changed by a shell command is found at the next commit, not at once.
- Branches made before this ticket have no hooks until they take in `main`.
- `work-s8` has its own `.claude/settings.json`. Merging it will conflict; both parts must be kept.

## Not in this ticket
SHOP-1 (the new Django key), "Plan first" as a hook, tests on every commit, checks on a server.
