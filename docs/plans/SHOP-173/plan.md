# SHOP-173: A stranger understands our repository in two minutes

## Context
The repository will be public. The search of its history is done, and every find has an answer from the product owner: the old secret key is dead, the names in the commits may stay, the history is not rewritten. What is left is `README.md`, one page for somebody who does not know us. R-00: no FSD rule asks for it.

**Answers of the product owner to the plan:**
- Claude wrote the code and the drafts; one person has all four roles and did the merges.
- The README says that this is the practice project of a course.
- The parts list without sockets (SHOP-45) was planted by the product owner as an exercise, and the README says so. Not planted: the review named the gap, and nobody read it.
- No licence for now. That is decided before the repository becomes public.

## Steps
1. **`README.md`** (new): the problem, the decisions, how we know that it works, one failure, test data, who did what, what is next, how to start the shop.
2. **This plan**, with the table below. No other file changes.

**Changed after the yes:** the plan was made on an older commit. `main` had moved on, so 29 rules became 34 and 357 tests became 459. New is also the sentence that the 20 questions were not asked again since the shop changed.

## Every number and where it stands

| Number | Where |
|---|---|
| five fit checks | `docs/brd.md`, B-3 |
| 34 rules | `docs/fsd.md`, the headings `**R-nn (`, counted |
| 459 tests | `demoparts/tests/`, the `test_*` functions, counted |
| 20 questions, at least 18 | `docs/brd.md`, goal of version 1.1 |
| four first runs, one with 17 | `docs/plans/SHOP-67/results.md` |
| one instruction, three runs: 19, 18, 20 | `docs/plans/SHOP-68/results.md` |
| no build that does not fit, no wrong price | the same two files, the column of zeros |
| two kinds of mistake | `docs/decisions/0002-where-the-assistant-lives.md`, "What we pay for it" |
| six motherboards without a socket | `docs/plans/SHOP-46/plan.md`, Context |
| 31 parts; 30 prices from the makers, one invented | `data/parts.csv`, `price_kind`: 23 shop, 4 list, 3 launch, 1 test (CASE-0501) |
| 2026-12-27 | `data/parts.csv`, `read_on` |
| 50 of each part | `INITIAL_STOCK` in `demoparts/management/commands/import_parts.py` |
| four roles, one person | the roles in `docs/`; the answer of the product owner above |
| three borrowed instructions | `.claude/skills/`, three `LICENSE` files |
| Python 3.12 | `CLAUDE.md`, Commands |
| 127.0.0.1:8000 | `docs/base-check.md` |

The numbers of rules and tests are true on the day of this commit. They grow with the shop.

## Verification
Every link opens a file, every number is counted again on this branch, `python manage.py check`, `python manage.py test`, `python tools/check_rule_numbers.py`.

## Not in this ticket
- Making the repository public, and a licence.
- Older papers that sound like a real release (`docs/release-notes.md`, the plan of SHOP-46). They stay as they are; the README says that nothing was released.
