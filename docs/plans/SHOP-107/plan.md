# SHOP-107: The import reads inches as millimetres

## Context
`data/supplier-update.csv` says 16 in for the case CASE-0503. `import_parts` never looks at the column `unit`, so the shop stored 16 mm (it was 410), and no graphics card fits this case any more (R-03, complaint SHOP-104). After this ticket 16 in is stored as 406 mm, and a column that the import does not know stops it, with its name.

**Ticket and FSD:** no conflict. R-03 compares whole millimetres; the FSD says nothing about the import.

## Decisions
1. **Branch from `work-s14`, not from `main`.** `main` has neither the supplier list nor the shop log (SHOP-100, 101, 103), so the bug cannot be fixed there. Branch: `SHOP-107-R-03-import-reads-inches`.
2. **`unit` is for `length_mm` and `max_gpu_length_mm` only.** It can be `mm` or `in`. A file without the column is in mm, like `data/parts.csv`.
3. **No guessing.** Another unit, or a length with an empty `unit` in a file that has the column, stops the import and names the part.
4. **Rounding never makes a part fit that does not:** the room in a case is rounded down (16 in = 406.4, so 406), the length of a part is rounded up. Calculated with `Decimal`.
5. **Unknown columns are checked before anything is written.** Known, but still not stored: `price_kind`, `source_url`, `read_on`. A value without a column heading stops the import too.

## Steps

1. **Red tests first**, run before the fix; I show you the failure.
   **`demoparts/tests/base.py`**: `import_parts()` accepts a path.
   - `tests/test_import.py`: `test_r03_supplier_list_in_inches_is_stored_in_millimetres` (the real file: CASE-0503 has 406, CASE-0504 still 430)
   - `tests/test_checkout.py`: `test_r03_arc_b580_and_h5_flow_can_be_ordered_after_supplier_list_as_guest`, `..._signed_in` (the good build with CASE-0503)

2. **`demoparts/management/commands/import_parts.py`**: the list of known columns with its check in `handle`, and the conversion in `load`, before the value is stored. The log then shows the millimetres.
   *Proves:* the tests of step 1, and in `tests/test_import.py`, with the existing `import_changed` helper:
   - `test_r03_inches_never_round_to_a_better_fit` (room down, length up)
   - `test_r03_unknown_or_missing_unit_stops_the_import` (nothing changes)
   - `test_r00_unknown_column_stops_the_import_and_is_named` (nothing changes)
   - `test_r00_value_without_a_heading_stops_the_import` (nothing changes)

3. **`CLAUDE.md`**, "Catalogue import": the units, and that a new column must be added to the known ones.

4. **Load the list again**, after the tests pass: `python manage.py import_parts data/supplier-update.csv` on the development shop. Expected in `logs/shop.log`: one line, `part=CASE-0503 value=max_gpu_length_mm old=16 new=406`.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then in the running shop, after step 4: GPU-0402 (Intel Arc B580) + CASE-0503 has no warning in the cart, and "Proceed to checkout" opens the checkout. The orders themselves are placed in the tests, as a guest and signed in.

## Not in this ticket
- **CPU-0104 has a second wrong value from the same list.** The list says socket AM4; `data/parts.csv` says AM5, with AMD's page as its source. The log has 6 order numbers with an R-01 refusal because of it, and it explains the complaint SHOP-105 (this processor with MB-0202). Loading the list again keeps AM4: the import cannot know that it is wrong. The product owner writes a ticket for it.
- **The two lists disagree.** The next `import_parts` without a path loads `data/parts.csv` and puts back 410 mm and AM5. SHOP-103 says that the supplier is the source for these five parts, so somebody must decide which file wins.
- **An answer to the customer of SHOP-104.**
