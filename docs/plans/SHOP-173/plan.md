# SHOP-173: A stranger understands our repository in two minutes

## Context
The repository will be public. The search of its history is done, and every find has an answer from the product owner: the old secret key is dead, the names in the commits may stay, the history is not rewritten. What is left is `README.md`, one page for somebody who does not know us. R-00: no FSD rule asks for it.

**Answers of the product owner:**
- Claude wrote the code and the drafts; one person has all four roles and did the merges.
- The README says that this is the practice project of a course.
- The bad release of SHOP-45 was an exercise as a whole: the list without sockets, the review that nobody read and the skipped check. So it is not the failure of the README. The failure is one that nobody planted: the motherboard that is too big for the case (R-27, SHOP-32, SHOP-33).
- No licence for now. That is decided before the repository becomes public.

## Steps
1. **`README.md`** (new), about 600 words: the problem, the decisions, how we know that it works, one failure, test data, who did what, what is next, how to start the shop.
2. **`STORY.md`**: one line for section 11. Its numbers come from the product owner.
3. **This plan**, with the table below.

## Every number in the README and where it stands
Counted on this branch, which stands on the tag `c1-s10-end` (`9babf92`).

| Number | Where |
|---|---|
| 29 rules (34 on `main` after the merge) | `docs/fsd.md`, the headings `**R-nn (`, counted |
| 357 tests (459 on `main` after the merge) | `demoparts/tests/`, the `test_*` functions, counted |
| 20 questions, at least 18 | `docs/brd.md`, goal of version 1.1 |
| four first runs, one with 17 | `docs/plans/SHOP-67/results.md` |
| one instruction, three runs: 19, 18, 20 | `docs/plans/SHOP-68/results.md` |
| two kinds of mistake | `docs/decisions/0002-where-the-assistant-lives.md`, "What we pay for it" |
| 9 of the 30 pairs do not fit | `data/parts.csv`: 6 motherboards and 5 cases, `form_factor` against `fits_boards`. As we wrote it then: `docs/brd.md` before `afcd511` |
| 31 parts; 30 prices from the makers, one invented | `data/parts.csv`, `price_kind`: 23 shop, 4 list, 3 launch, 1 test (CASE-0501) |
| 2026-12-27 | `data/parts.csv`, `read_on` |
| four roles, one person | the roles in `docs/`; the answer of the product owner above |
| three borrowed instructions | `.claude/skills/`, three `LICENSE` files |
| Python 3.12 | `CLAUDE.md`, Commands |
| 127.0.0.1:8000 | `docs/base-check.md` |

The numbers of rules and tests grow with the shop: count them again when this branch meets newer work.

## Verification
Every link opens a file, every number is counted again on this branch, `python manage.py check`, `python manage.py test`, `python tools/check_rule_numbers.py`.

## Not in this ticket
- Making the repository public, and a licence.
- Older papers that sound like a real release (`docs/release-notes.md`, the plan of SHOP-46). They stay as they are; the README says that nothing was released.
