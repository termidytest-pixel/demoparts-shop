# SHOP-27: The business requirements have no wish for sold-out parts

## Context
Every rule must come from a wish. R-16 (a sold-out part is visible but cannot be chosen) points to B-1, which says nothing about sold-out parts. After this ticket, R-16 points to its own wish, B-13, in the product owner's words. R-16 is already built and tested, so only three documents change.

**Ticket and FSD:** they disagree only on what this ticket corrects: the FSD says `R-16 (B-1)`. The new wish matches the text and example of R-16.

## Steps

1. **`docs/brd.md`**: add this after B-5, as the last wish under "Build page". The other wishes keep their numbers, so B-13 stands before B-6.
   > - **B-13** A sold-out part stays in the list, says so, and cannot be chosen.

2. **`docs/fsd.md`**: two references change; the text and example of R-16 stay as they are.
   - Line 3: "(B-1 to B-12)" becomes "(B-1 to B-13)".
   - Line 64: "R-16 (B-1)" becomes "R-16 (B-13)".

3. **`docs/traceability.md`**: in the row of R-16, the wish `B-1` becomes `B-13`. The row of R-06 keeps B-1.

   *Proves:* R-16 comes from a wish. There is no new test, because the behaviour does not change. The three `test_r16_...` tests in `test_build.py` already cover it.

## Verification
- Search the three files: B-13 is in the BRD once, in the FSD twice (line 3 and R-16) and in the table once. The wish matches the ticket word for word.
- Every wish named in the FSD exists in the BRD, and the wishes of each rule are the same in the FSD and the table.
- `git diff` shows only these four changed lines, plus the saved plan.
- `python manage.py test`, because we commit only when the tests pass.

## Not in this ticket
- **The code, the tests and the text of R-16.**
- **MB-0204 with CASE-0501**, which has no test: the product owner is still thinking about that rule.
- **The rest of `docs/traceability.md`**: it describes `main` at `5a5349a`, so SHOP-27 is not added to its tickets and commits, and that line does not change.
- **`docs/base-check.md`**: it compares the wishes with Oscar before we built anything, so it gets no row for B-13.
