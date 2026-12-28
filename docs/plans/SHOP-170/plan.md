# SHOP-170: Claude can commit again: the key check and the sandbox lock each other

## Context
`before_commit.py` stops at `env.exists()` with `PermissionError: '.env'`, before it has looked at any line. The key check needs `.env` (SHOP-35), and the sandbox closes it (SHOP-40). `try_hooks.py` did not see it, because its temporary repository has no `.env`; that gap in the hook's own check closes too.

R-00 is right: no FSD rule applies, and `docs/fsd.md` does not change.

## Decisions

1. **The sandbox stays as it is.** `.claude/settings.json` does not change, and `.env` stays closed.
2. **Only the comparison with our real keys is skipped, and only in Claude's sandbox.** Both must be true: opening `.env` gives a `PermissionError`, and the sandbox's own marker `SANDBOX_RUNTIME` is in the environment.

   | Who commits | `.env` | Result |
   |---|---|---|
   | Claude, in the sandbox | closed | key shapes, quoted keys and the file `.env` are still checked; one line says that the real keys were not compared |
   | A person | opens | everything is checked, as before |
   | A person | does not open | commit stopped, as before, but with a clear sentence |
   | Anybody | is not there | as before |

3. **What we lose:** a real key with an unknown shape and without quotes is no longer found in Claude's commits. Claude cannot read it from `.env`, but it could come from a chat or a log.

## Steps

1. **`.claude/hooks/try_hooks.py`**, first. The new checks use an invented key and an invented `.env` in the temporary folder:

   | Name | Bad action, must be stopped | Good action, must pass |
   |---|---|---|
   | `env-key` | a person commits a value from `.env`, with no known shape or quotes | a person commits a clean line |
   | `env-closed` | a person commits while `.env` does not open | the same with the sandbox marker |
   | `sandbox-key` | an invented key in quotes, `.env` closed, with the marker | a clean line, the same way |

   Where the sandbox refuses the invented `.env`, these checks print `skip`, never `ok`.
2. **`.claude/hooks/before_commit.py`**: `our_real_keys()` follows the table in decision 2. The other checks do not change.
3. **`CLAUDE.md`**, "Hooks": what is not compared in Claude's commits, and that a person runs `try_hooks.py` in the terminal after a change to the key check.
4. **`docs/plans/SHOP-170/plan.md`**: this plan.

Claude may not write into `.claude/` in this session, so a person copies the two hook files by hand.

## Verification
- **By Claude, in the sandbox:** `SANDBOX_RUNTIME` is set; `try_hooks.py`, `python manage.py check`, `python manage.py test`, `tools/check_rule_numbers.py`. A staged invented key is stopped. The ticket's own commit goes through the hook.
- **By a person, in the terminal:** `.venv/bin/python .claude/hooks/try_hooks.py`, with no `skip` and no `WRONG`. Until then, "not weaker for a person" is not proven.

## Not in this ticket
- **A check before `git push`** that compares with the real keys. It would close the gap in decision 3, because `git push` runs outside the sandbox. A separate ticket is recommended.
- Any change to `.claude/settings.json`, the workflows or the shop.
