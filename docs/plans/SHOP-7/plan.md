# SHOP-7: Missing data does not stop the order, and the cart says what we cannot check

## Context
Today, if a value is missing, the check is skipped silently: the order goes through, but the customer is told nothing. After this ticket the cart names each missing value (R-05), the other checks still run, and the order still goes through. The checkout code does not change, because it already stops only for problems with `stops_order`. Design: decision 0001, option A, point 5.

## Steps

1. **`demoparts/compat/__init__.py`**: a new `check_missing_data`, with a small table of the parts and values each check compares, and the customer's words for each value.
   - It speaks only when all the kinds a check compares are there. A processor without a socket gives no text until there is a motherboard. An unknown power draw gives none until processor, graphics card and power supply are all there.
   - It goes through parts, not pairs, so each missing value is named once, even next to two motherboards.
   - Each R-05 problem names only the part with the gap, and has `stops_order=False`.
   - `check_build` returns R-05 last, after the problems that stop the order. The four existing checks stay as they are.

   *Proves:* R-05. `tests/test_compat.py`:
   - `test_r05_missing_case_limit` (exact text, does not stop the order)
   - `test_r05_names_every_value` (all nine values, both absent and `None`)
   - `test_r05_says_nothing_until_all_parts_are_there`
   - `test_r05_each_missing_value_is_named_once`
   - `test_r05_other_checks_still_run`
   - The four `..._unknown_..._is_not_an_error` tests expect no problems today. They will expect R-05, and still check the other parts.

2. **`demoparts/templates/oscar/basket/partials/basket_content.html`**: problems that do not stop the order get `alert-warning` (yellow) instead of `alert-danger` (red).

   *Proves:* R-05 in the cart, `tests/test_cart.py`. The tests clear the values in the test database:
   - `test_r05_cart_shows_what_we_cannot_check` (GPU-0401 + CASE-0503, exact text once, not red)
   - `test_r05_other_problems_still_show_in_cart` (with CPU-0101 + MB-0202: the R-01 text too)
   - The good build test also asserts that there is no R-05 text.

   And in the checkout, `tests/test_checkout.py`:
   - `test_r05_order_goes_through_as_guest`, `..._signed_in` (GPU-0401 + CASE-0503, one order with both parts)
   - `test_r05_does_not_hide_a_problem_that_stops_the_order_as_guest`, `..._signed_in` (CPU-0101 + MB-0202 added in a second tab, then "Place order": back to the cart, no order)

   The R-05 texts and a helper that clears a value go into `tests/base.py`.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the R-05 example in a running shop, as a guest and signed in. This uses a temporary copy of the project with its own database and index, so the development catalogue and orders are not changed.

## Ticket and FSD
- The rule and the example match the FSD word for word.
- The FSD asks for a calmer colour than red only on the build page (R-15). Yellow in the cart is an addition, agreed with the plan, because red would look as if the order is blocked.
- The FSD does not give an order for the texts. R-05 comes last.

## Not in this ticket
- **The build page**, including the R-05 text next to CASE-0503 in the list (SHOP-14, SHOP-15).
- **The text for a broken check** (R-17, SHOP-16).
- **Two parts of one kind** (R-12, SHOP-8).
