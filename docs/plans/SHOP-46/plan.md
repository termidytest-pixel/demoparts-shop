# SHOP-46: The shop never opens with parts that we cannot check

## Context
SHOP-45 made `build.sh` load `data/parts-january.csv`. All six motherboards in it have an empty `socket`. The import stored that as "we do not know", so R-01 became R-05, which does not stop an order: CPU-0101 + MB-0202 opened the checkout. The tests import `data/parts.csv`, never the list that `build.sh` names, so they stayed green. `main` still has the bad commit.

Wanted: `main` is safe to deploy, a list with gaps can never open a shop, the FSD says so, a test holds it.

## Decisions
- **The import refuses the whole list; R-05 stays as it is for customers.** B-7 wants missing data not to stop an order. A gap in our own list is our mistake, so it stops us, not the customer.
- **The required values come from `COMPARED_VALUES` in `demoparts/compat/__init__.py`**, the list behind R-05. No second copy.

## Sentence for docs/fsd.md
In R-05, at the end of its first paragraph:

> The parts list that we import must have every one of these values for every part: if one is missing, the import names each gap and changes nothing, and the new version of the shop does not open.

Also in R-05: "*Checked:*" gets "; the import of the parts refuses the list", and one example:

> - In a copy of the parts list, clear the socket of MB-0202 and the maximum graphics card length of CASE-0503, then import it: the import stops and names both, and the catalogue stays as it was.

## Steps
1. **`build.sh`**: back to `python manage.py import_parts`. Delete **`data/parts-january.csv`**. Its two new prices (RAM-0305, GPU-0401) go too.
2. **`demoparts/management/commands/import_parts.py`**: before the transaction, collect every empty or blank compared value of every row; if there are any, raise `CommandError` naming all of them (part number and value). `build.sh` has `errexit`, so the build fails there.
3. **`demoparts/tests/test_import.py`**
   - `test_r05_import_refuses_a_list_with_a_gap`: each of the nine values, empty and blank, in a temporary copy of the list
   - `test_r05_import_names_every_gap_and_changes_nothing`: the FSD example, with a changed price in the same list that must not arrive
   - `test_r05_list_of_the_release_has_no_gap`: reads the import line of `build.sh` and imports exactly that list. This one would have made SHOP-45 red
4. **`docs/fsd.md`**: the text above.
5. **`CLAUDE.md`**, "Catalogue import": one line on the refusal. **`docs/plans/SHOP-46/plan.md`**: this plan.

## Verification
- Before the repair, run the new tests against the January list and see them fail; then repair and see them pass.
- `manage.py check`, and all tests, with the test modules split over parallel runs.
- In a temporary copy with its own database and index: import the January list (from git history) and see it refused with six gaps; import `data/parts.csv` and run `tools/smoke_check.py` against that copy: GOOD.
- After the merge, by a person: staging builds, smoke check on staging GOOD, then deploy that commit to the public shop.

## Not in this ticket
- Wrong but present values, such as a wrong socket: the import cannot know. The smoke check catches only its one pair.
- A value that staff clear later on the staff pages: R-05 as today.
- Deploying, and the tickets in Jira.
