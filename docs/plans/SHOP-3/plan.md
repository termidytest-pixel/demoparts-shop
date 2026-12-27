# SHOP-3: The processor must fit the motherboard, from the cart to the checkout

## Context
Today a processor and a motherboard with different sockets can be ordered; the cart only says "We do not check yet". After this ticket the cart names the problem (R-01) and never blocks (R-10), the checkout sends the customer back (R-11), and the old notice is gone (R-09). Design: decision 0001, option A.

## Steps

1. **`demoparts/tests/__init__.py`, `demoparts/tests/base.py`** (new): shared test setup. Runs `import_parts` on the real `data/parts.csv`, adds one shipping country, and has helpers to fill the cart and walk the checkout as a guest or signed in. The search index goes to a temporary folder. Overriding `HAYSTACK_CONNECTIONS` alone does not do that, because Haystack reads it once at start, so the setup also changes Haystack's live connection.
   *Proves:* nothing alone; every test below uses it.

2. **`demoparts/compat/__init__.py`** (new): the fit module. `Part` (kind, name, quantity, data), `Problem` (rule, text, parts, stops_order) and `check_build(parts)`. It imports nothing from the shop. It compares every processor with every motherboard and returns one R-01 problem per pair with different sockets. Kinds are slugs (`processor`, `motherboard`); other kinds are ignored. A pair with an unknown socket is skipped, without an error.
   *Proves:* R-01, both examples. `tests/test_compat.py`:
   - `test_r01_processor_fits_motherboard`
   - `test_r01_processor_must_fit_motherboard` (exact text)
   - `test_r01_unknown_socket_is_not_an_error`

3. **`demoparts/apps/basket/fit.py`** (new): `check_basket(basket)` turns cart lines into `Part`s and calls `check_build`. The cart and the checkout both use it. It reads the lines from the database again, so a part removed in the same request is not counted. The kind is the product class slug; a missing value becomes `None`.
   *Proves:* R-01 through the tests of steps 4 and 6.

4. **`demoparts/apps/basket/views.py`** and **`demoparts/templates/oscar/basket/partials/basket_content.html`**: `show_fit_notice` and the old notice go; `fit_problems` and one red alert per problem take their place. Oscar's cart update without a page reload draws the same template, so the text changes there too.
   *Proves:* the good build, R-01 example 2, R-10, and the R-09 notice. `tests/test_cart.py`:
   - `test_r01_good_build_has_no_warning_in_cart`
   - `test_r01_cart_shows_processor_does_not_fit`
   - `test_r09_old_notice_is_gone`
   - `test_r09_text_goes_when_part_is_removed`
   - `test_r10_part_that_does_not_fit_goes_into_cart`

5. **`demoparts/apps/checkout/`** (new, from `oscar_fork_app checkout demoparts/apps`; no migrations) and **`demoparts/settings.py`**: `oscar.apps.checkout.apps.CheckoutConfig` becomes `demoparts.apps.checkout.apps.CheckoutConfig`.
   *Proves:* the good build can still be ordered: `test_r01_good_build_can_be_ordered`, in `tests/test_checkout.py`.

6. **`demoparts/apps/checkout/session.py`** (new): our `CheckoutSessionMixin` extends `check_basket_is_valid`. Oscar's stock check runs first. Then, if any problem has `stops_order`, it raises `FailedPreCondition` to the cart with "You cannot check out yet: some parts do not fit." The cart itself shows the R-01 text, so it appears once.
   *Proves:* R-11, both examples. `tests/test_checkout.py`; each test asserts the number of orders:
   - `test_r11_proceed_to_checkout_goes_back_to_cart`
   - `test_r11_checkout_opens_after_replacing_motherboard`
   - `test_r11_place_order_after_second_tab_as_guest`
   - `test_r11_place_order_after_second_tab_signed_in`

7. **`CLAUDE.md`**: tests now exist; `checkout` is a second forked app; `compat` is the only place for fit rules; correct the advice on the test search index (step 1).
   *Proves:* no FSD example; documentation only.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. The tests must leave `whoosh_index/` unchanged. Then by hand with `runserver`: R-10, R-11 example 1, and R-11 example 2 with two real tabs.

## Not in this ticket
- **Memory, graphics card, power supply** (R-02 to R-04): SHOP-4, 5, 6.
- **The "we do not know" text** (R-05): SHOP-7. Until then an unknown socket gives no text and the order goes through.
- **Two parts of one kind** (R-12): SHOP-8. Until then two motherboards that both fit can be ordered. R-11 example 2 is tested without the R-12 text.
- **Other products and renamed kinds** (R-18), including the `import_parts` lookup by slug: SHOP-9. Until then, importing after a rename creates a second kind that is not checked.
- **A broken check** (R-17): SHOP-16. Until then an error in the module gives an error page in the cart and the checkout; no order is made.
- **The build page.**
