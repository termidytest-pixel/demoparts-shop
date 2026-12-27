# SHOP-4: The memory must fit the motherboard, in the cart and the checkout

## Context
Today memory and a motherboard with different memory types can be ordered without a warning. After this ticket the cart names the problem (R-02), together with the R-01 text if the processor does not fit either (R-09), and the checkout sends the customer back (R-11). The catalogue already stores `memory_type`; the cart template and the checkout already handle every problem of the fit module. Design: decision 0001, option A.

## Steps

1. **`demoparts/compat/__init__.py`**: the kind `memory` and `check_memory_fits_motherboard`. It compares every memory kit with every motherboard and returns one R-02 problem, which stops the order, per pair with different types. A pair with an unknown type is skipped, without an error. `check_build` returns the R-01 problems, then the R-02 problems.
   *Proves:* R-02, both examples. `tests/test_compat.py`:
   - `test_r02_memory_fits_motherboard`
   - `test_r02_memory_must_fit_motherboard` (exact text)
   - `test_r02_unknown_memory_type_is_not_an_error`
   - `test_r09_processor_and_memory_problems_come_together`

2. **`demoparts/apps/basket/fit.py`**: `memory_type` joins `FIT_ATTRIBUTES`, so the cart and the checkout both pass it on.
   *Proves:* R-02 and R-09 in the cart, `tests/test_cart.py`:
   - `test_r01_r02_good_build_has_no_warning_in_cart`
   - `test_r02_cart_shows_memory_does_not_fit`
   - `test_r09_processor_and_memory_texts_show_together`

   And R-02 in the checkout, `tests/test_checkout.py`; each test asserts the orders:
   - `test_r01_r02_good_build_can_be_ordered_as_guest`, `..._signed_in` (signed in is new)
   - `test_r02_proceed_to_checkout_goes_back_to_cart`
   - `test_r02_place_order_after_second_tab_as_guest`, `..._signed_in`

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the R-02 and R-09 examples in the running shop.

## Not in this ticket
- **Graphics card, power supply** (R-03, R-04).
- **The "we do not know" text** (R-05). Until then an unknown memory type gives no text and the order goes through.
- **Two parts of one kind** (R-12). Until then two memory kits that both fit can be ordered.
- **The build page**, also for R-02 and R-09.
