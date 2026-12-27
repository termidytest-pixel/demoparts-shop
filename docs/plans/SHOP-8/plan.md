# SHOP-8: One cart is one PC: a second part of a kind is named and stopped at the checkout

## Context
Today a cart with two motherboards that both fit can be ordered without a warning. After this ticket the cart names every kind with more than one part (R-12), and the checkout sends the customer back with that text instead of the "You cannot check out yet" text. Every part is still checked for fit. Design: decision 0001, option A.

Two parts of R-12 already work, so they only get tests:
- **Signing in:** Oscar keeps the larger quantity of the same part and does not add them up.
- **Fit texts:** they already show once for each different part, and power is not added up.

## Steps

1. **`demoparts/compat/__init__.py`**: a new `check_one_of_each_kind`, with the plural words for the six kinds.
   - It adds up the quantities of each kind, so two of the same part count as two. Three parts give "you have 3 motherboards".
   - It returns one R-12 problem per kind, naming all the parts of that kind, with `stops_order=True`.
   - `check_build` returns R-12 first, because removing the extra part often solves the other problems too.

   *Proves:* R-12. `tests/test_compat.py`:
   - `test_r12_two_of_the_same_part` (all six kinds, exact texts)
   - `test_r12_two_different_parts_of_a_kind`
   - `test_r12_quantities_are_added_up`
   - `test_r12_every_motherboard_is_checked_for_fit` (example 3, both halves)
   - Six existing tests put two parts of one kind together. They will expect R-12 as well: the four `..._unknown_..._is_not_an_error` tests, `test_r04_power_of_two_graphics_cards_is_not_added_up` and `test_r05_each_missing_value_is_named_once`.

2. **`demoparts/apps/checkout/session.py`**: if any problem is R-12, go back to the cart without the R-11 message. The cart page itself shows the R-12 text. In all other cases R-11 stays as it is.

   *Proves:* R-12 and R-11 in the checkout, `tests/test_checkout.py`. Each test asserts that there is no order:
   - `test_r12_proceed_to_checkout_goes_back_to_cart_as_guest`, `..._signed_in` (two of MB-0201: R-12 text once, no R-11 text)
   - `test_r12_place_order_after_second_tab_as_guest`, `..._signed_in` (good build plus a second MB-0201)
   - `test_r11_place_order_after_second_tab_as_guest`, `..._signed_in`: now the full FSD example, with the R-12 and R-01 texts and no R-11 text.
   - The six second-tab tests for R-02, R-03 and R-04 change the same way.

3. **Cart, tests only**, `tests/test_cart.py`:
   - `test_r12_cart_shows_two_of_the_same_part`, for all six kinds. The text goes when the quantity is back to 1.
   - `test_r12_every_motherboard_is_checked_for_fit` (example 3, both halves)
   - `test_r12_older_cart_with_a_different_motherboard` and `..._with_the_same_motherboard` (example 2, through the real sign-in form)
   - The good build test also asserts that there is no R-12 text.

   The R-12 text and helpers for quantity and signing in go into `tests/base.py`.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the three R-12 examples and the second example of R-11 in a running shop, the checkout ones both as a guest and signed in. This uses a temporary copy with its own database and index.

## Ticket and FSD
- The ticket matches the FSD.
- **Two kinds of problem at once:** when R-12 and a fit problem come together, the R-11 text is left out. R-12 says "never", and the second example of R-11 lists only the R-12 and R-01 texts.
- **Order of the texts:** the FSD does not give one. R-12 comes first, agreed with the plan.

## Not in this ticket
- **Products of another kind and renamed kinds** (R-18, SHOP-9). The new check counts only our six kinds, but the tests with a cable and the import after a rename belong there.
- **The text for a broken check** (R-17, SHOP-16).
- **The build page**, which has one place for each kind.
- **Several PCs in one order**, which version 1.0 does not have.
