# SHOP-9: Products that are not one of our six kinds are ignored, and a renamed kind is still checked

## Context
Most of R-18 already works. The fit module looks only at our six kinds, and the shop gives it the `slug` of a kind, which stays the same when staff change the name. These parts only get tests.

One thing is broken: `import_parts` finds a kind by its **name**. If staff rename "Motherboard" to "Mainboard", the next import makes a second kind, `motherboard-2`, and moves all the motherboards to it. The fit module does not know that kind, so CPU-0101 + MB-0202 can be ordered. Design: decision 0001, decision 3.

## Steps

1. **`demoparts/management/commands/import_parts.py`**: find a kind by its slug.
   - Each entry in `CATEGORIES` also gets the slug, taken from the constants in `demoparts/compat` (`MOTHERBOARD` and so on), so that the import and the module cannot drift apart.
   - `get_or_create(slug=..., defaults={'name': ...})`: the name is set only when the kind is created, so the name chosen by staff stays after an import.

   *Proves:* R-18, example 4. New file `tests/test_import.py`:
   - `test_r18_import_creates_the_six_kinds_of_the_fit_module` (exact slugs)
   - `test_r18_import_after_rename_keeps_one_kind` (still six kinds, the name is still "Mainboard", and all six motherboards belong to it)

2. **`tests/test_compat.py`**, tests only:
   - `test_r18_other_kind_is_ignored`: the good build and two cables give no problems, even if the cable has a value such as `socket` or `length_mm`.
   - `test_r18_six_kinds_next_to_other_kind_are_checked`: only R-01.

3. **Cart and checkout**, tests only. `tests/base.py` gets two helpers: one adds a cable of a new kind "Cable" with a price and stock, the other renames a kind through the real staff page.

   `tests/test_cart.py`:
   - `test_r18_cable_gives_no_warning_in_cart`
   - `test_r18_parts_next_to_cable_are_checked_in_cart`
   - `test_r18_renamed_kind_is_still_checked_in_cart`, before and after a new import

   `tests/test_checkout.py`, each as `..._as_guest` and `..._signed_in`, each asserting the orders:
   - `test_r18_good_build_with_two_cables_can_be_ordered` (example 1)
   - `test_r18_proceed_to_checkout_with_cable_goes_back_to_cart` (example 2: the R-01 and R-11 texts)
   - `test_r18_renamed_kind_goes_back_to_cart` (example 3)
   - `test_r18_renamed_kind_after_import_goes_back_to_cart` (example 4)
   - `test_r18_place_order_after_rename_import_and_second_tab`: the checkout is open with the good build, then the rename, the import and MB-0202 in a second tab. "Place order" goes back to the cart with the R-12 and R-01 texts.

4. **`CLAUDE.md`**, "Catalogue import": one line saying that kinds are found by slug and keep the name staff gave them.

## Verification
Run the import tests before the fix, to see the rename test fail. Then `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python manage.py test`. Last, the four R-18 examples in a running shop, the checkout ones both as a guest and signed in, in a temporary copy with its own database and index.

## Ticket and FSD
- The ticket matches the FSD.
- **Name after an import:** the FSD does not say whether "Mainboard" stays or goes back to "Motherboard". It stays, because staff chose it; agreed with the plan.
- **Existing data:** the development database has the six correct kinds and no `motherboard-2`, so nothing needs repair.

## Not in this ticket
- **Selling cables** or any other new kind, and a fit check for one. The import still refuses an unknown category.
- **Renamed shop categories** ("Motherboards" in the menu). The import finds those by name too, so a rename there would make a second category. The fit check does not use them.
- **The text for a broken check** (R-17, SHOP-16).
- **The build page**, which has no place for such a product.
