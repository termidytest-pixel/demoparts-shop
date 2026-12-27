# SHOP-12: The build page opens from the menu, with six places, the total and what is missing

## Context
There is no build page today. After this ticket, "Build your PC" in the shop menu opens a page with six places. Customers can choose and remove parts, see the total, and read what is still missing (R-06, R-08).

**How it works:** the build is kept in the page address, for example `/build-your-pc/?processor=CPU-0101&case=CASE-0502`. Every choice and every "Remove" is a link, and the server draws the page again. The product owner agreed to this with the plan.
- **Why:** the fit texts of the next tickets must come from the fit module on the server. This way needs no second copy of the rules in JavaScript and no new tables. "Back" and reload also work.
- **What it costs:** each click loads the page again, and opening the page from the menu always starts an empty build. The alternative is to remember the build in the session, but then two tabs would change the same build.

## Steps

1. **`demoparts/build/views.py`** (new, with `__init__.py`) and **`demoparts/urls.py`**: the page at `/build-your-pc/`.
   - The six places are in the order of R-06 and are found by the slugs of the fit module, so a renamed kind keeps its place.
   - The lists show public products that have a part number and a price, sorted by part number. Prices come from Oscar's pricing, as in the cart.
   - An unknown part number, or a part of another kind, in the address is ignored.

   *Proves:* R-06 and R-08. `tests/test_build.py` (new) follows the links on the page, as a customer does:
   - `test_r06_total_changes_with_every_part`: example 1 up to the click, with $253.99, $972.96, $2,823.95 and back to $972.96
   - `test_r06_second_part_of_a_kind_takes_the_place`
   - `test_r06_remove_empties_the_place`: example 3 without the R-01 text; MB-0202 can be chosen again
   - `test_r06_part_numbers_in_lists_and_your_build`
   - `test_r06_renamed_kind_keeps_its_place`
   - `test_r06_unknown_or_misplaced_part_is_ignored`
   - `test_r06_part_without_a_price_or_a_value` (added during the work)
   - `test_r08_missing_parts_are_named_in_order`: nothing chosen, then the R-08 example
   - `test_r08_full_build_misses_nothing`: the "Still missing" line is gone, the drives and coolers line stays

2. **`demoparts/templates/oscar/build/`** and **`demoparts/static/demoparts/build.css`** (new): the layout of the mockup inside the normal shop page.
   - It has the drawing of the open case, "Your build", the list for the open place, and the bar at the bottom with the missing parts and the total.
   - A click on a place, in the drawing or in "Your build", opens its list. The processor list is open at first.
   - The styles apply only to this page.

   *Proves:* `test_r14_build_page` in `tests/test_demo_notice.py`: the demo shop text, once, from the shared layout.

3. **`demoparts/templates/oscar/partials/nav_primary.html`** (new): extends Oscar's menu and adds the link after "Browse store".
   *Proves:* `test_r06_menu_link_opens_build_page`: example 5, from the page of CPU-0101 and from the cart.

4. **Cart and checkout**: no code changes, only tests.
   *Proves:* R-08, "These three parts can be ordered". `tests/test_checkout.py`:
   - `test_r08_incomplete_build_can_be_ordered_as_guest`, `..._signed_in`: the three parts are added from their product pages, neither the cart nor the checkout mentions missing parts, and one order is made.

5. **`CLAUDE.md`**: a short note on where the build page lives, and that its state is in the address.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the examples in the running shop, and a look at the page at 1280 and 390 pixels if a browser is available.

## Not in this ticket
- **"Put the build in the cart"** and its text (SHOP-13). Until then the bar has no button.
- **All texts about the fit** (SHOP-14, SHOP-15). Until then CPU-0101 + MB-0202 shows no warning on this page, but the cart still warns.
- **"Sold out"** (R-16, SHOP-15). Until then a sold-out part can be chosen here.
- **A broken check** (R-17, SHOP-16).
- **The exact comparison with the mockup** (R-15, SHOP-17).
