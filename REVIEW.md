# What a review of our code must look for

Report only what the diff shows. Name the file, the line and what goes wrong for the customer or for staff.

## Important
- **One buyer tested.** A new or changed "Place order" case has a test as a guest or signed in, but not both. They reach the button by different paths.
- **Check in the wrong place.** A rule that must stop an order is in `get_pre_conditions` or only in a page. "Place order" goes past those; it belongs in `check_basket_is_valid`.
- **Broken check looks like "nothing wrong".** Code calls `check_build` outside `demoparts/apps/basket/fit.py`, or catches an error and goes on without the R-17 problem.
- **Found by name.** Code finds a kind or a menu category by its name. Staff can change names: use `slug` for a kind, `code` for a category.
- **Stale or wrong lists.** `import_parts` saves something after `update_index`, or a change to search or paging can repeat or drop parts. No test covers this.
- **Untrue text.** A page, or an Oscar block that our template keeps, promises what the shop does not do: an email, a card payment.
- **Weaker test.** A helper or constant in `demoparts/tests/` now checks less. The hook locks only the `test_*` functions and their classes.
- **False example.** A new example in `docs/fsd.md` says something about a part that `data/parts.csv` does not say. Compare every part number.
- **No rule.** The customer sees new behaviour that no rule in `docs/fsd.md` asks for, or a new rule there names no wish (B-…).

## Nit (at most three in one review)
- A new test without its rule number in the name (`test_r11_…`): `docs/traceability.md` finds tests by it.
- A sentence in `CLAUDE.md` or `docs/decisions/` that this diff makes untrue.

## Do not report
- Style, unused imports and types: ruff and mypy check each Python file after Claude's edit. The `Product` type errors in `demoparts/build/parts.py` are false alarms.
- Keys in added lines, changes in `.venv`, changed `test_*` functions from `main`: the commit hook stops them. The old `SECRET_KEY` is out of the code since SHOP-1; it stays in the history.
- Wording of the fit texts, and the demo notice on existing pages: tests compare them word for word.
