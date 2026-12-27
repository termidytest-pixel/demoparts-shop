# SHOP-6: The power supply must be strong enough, in the cart and the checkout

## Context
Today a power supply that is too weak can be ordered without a warning. After this ticket the cart names the problem with the numbers (R-04), and the checkout sends the customer back (R-11). The catalogue already stores `power_w` for all three kinds. The cart template and the checkout already handle every problem of the fit module. Design: decision 0001, option A.

## Steps

1. **`demoparts/compat/__init__.py`**: the kinds `graphics-card` and `power-supply`, and `check_power_supply_is_strong_enough`.
   - It compares every processor, graphics card and power supply together. It returns one R-04 problem, which stops the order, for each combination that is too weak.
   - Two graphics cards are checked one by one, and their power is not added up (R-12).
   - It calculates in whole numbers (`needed * 13` against `output * 10`), so exactly 1.3 times passes and rounding up is exact.
   - If one of the three parts is not there, or its power is unknown, the combination is skipped without an error.
   - `check_build` returns R-04 after R-01 and R-02.

   *Proves:* R-04, all three examples. `tests/test_compat.py`:
   - `test_r04_power_supply_is_strong_enough`
   - `test_r04_power_supply_is_too_weak` (exact text)
   - `test_r04_exactly_the_reserve_is_enough` (330 W: nothing; 331 W: the text with 331, 501 and 652 W)
   - `test_r04_needs_all_three_parts`
   - `test_r04_unknown_power_is_not_an_error`
   - `test_r04_power_of_two_graphics_cards_is_not_added_up`

2. **`demoparts/apps/basket/fit.py`**: `power_w` joins `FIT_ATTRIBUTES`, so the cart and the checkout both pass it on.

   *Proves:* R-04 in the cart, `tests/test_cart.py`:
   - `test_r01_r02_r04_good_build_has_no_warning_in_cart` (the existing test, renamed and extended)
   - `test_r04_cart_shows_power_supply_is_too_weak`
   - `test_r04_limit_in_cart` (changes GPU-0401 to 330 W, then 331 W, in the test database)

   And in the checkout, `tests/test_checkout.py`; each test asserts the orders:
   - `test_r01_r02_r04_good_build_can_be_ordered_as_guest`, `..._signed_in` (existing, renamed)
   - `test_r04_proceed_to_checkout_goes_back_to_cart`
   - `test_r04_place_order_after_second_tab_as_guest`, `..._signed_in`. The checkout is open with CPU-0102, MB-0202, RAM-0301, GPU-0402, CASE-0502 and PSU-0601, which all fit. GPU-0401 is added in a second tab, so only R-04 fails.

   The R-04 texts go into `tests/base.py`.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the first two R-04 examples in the running shop. The limit stays in the automatic tests, so the development catalogue is not changed.

## Ticket and FSD
- The three examples match the FSD word for word.
- The ticket says "Other rules: none", but "the checkout does not let such an order through" is R-11. Its existing text is used and tested as a guest and signed in.

## Not in this ticket
- **The "we do not know" text** (R-05). Until then an unknown power gives no text and the order goes through.
- **The graphics card against the case** (R-03, SHOP-5). Until then the good build is checked by three of the four checks.
- **Two parts of one kind** (R-12). Until then two graphics cards that are both fine can be ordered.
- **The build page**, also for R-04, and the size of the power supply against the case.

## Watch out
SHOP-5 will probably change the same lines: the `graphics-card` kind, `check_build`, `FIT_ATTRIBUTES` and the good build tests. Whichever ticket is merged second will probably have small conflicts, where both sides must be kept.
