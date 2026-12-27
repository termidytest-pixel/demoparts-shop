# SHOP-13: One click puts the build in the cart

## Context
Today a build can be put together, but it cannot go into the cart. After this ticket, "Put the build in the cart" replaces the cart with the chosen parts, and the page says so before the click (R-06, examples 1, 2 and 4).

**How it works:** the button is a small form that sends the chosen part numbers to a new address in our copy of the cart, as decision 0001 says. The customer then lands in the cart, which already shows the fit texts. The product owner agreed to this, and to the two new texts, with the plan.

## Steps

1. **`demoparts/build/parts.py`** (new) and **`demoparts/build/views.py`**: the search for parts that can be chosen moves out of the page's view, so the page and the cart use the same one. The page behaves as before.
   *Proves:* the existing tests in `tests/test_build.py` still pass.

2. **`demoparts/apps/basket/views.py`** and **`apps.py`**: a new view at `/basket/put-build/`, which accepts only POST.
   - It checks all the parts first, then empties the cart and adds one of each in a single transaction: both or neither.
   - With no part sent, the cart stays as it is.
   - If a part is sold out or no longer sold, the cart stays as it is. The customer returns to the same build with a message.
   - A build that does not fit still goes in (R-10).

   *Proves:* R-06, `tests/test_build.py`:
   - `test_r06_click_puts_the_build_in_the_cart`: example 1, one of each, no warning
   - `test_r06_click_replaces_the_cart_as_guest`, `..._signed_in`: example 2; also with two of CPU-0101 in the old cart
   - `test_r06_click_without_parts_keeps_the_cart`: an empty form sent directly
   - `test_r06_failed_click_keeps_the_old_cart`: an error halfway through adding
   - `test_r06_sold_out_part_keeps_the_old_cart`, `test_r06_part_no_longer_sold_keeps_the_old_cart`
   - `test_r10_build_that_does_not_fit_goes_in_the_cart`: CPU-0101 + MB-0202, and the cart shows the R-01 text

   And `tests/test_checkout.py`:
   - `test_r06_build_from_the_page_can_be_ordered_as_guest`, `..._signed_in`: one order is made

3. **`demoparts/templates/oscar/build/build_page.html`** and **`demoparts/static/demoparts/build.css`**: the button in the bottom bar, styled as in the mockup, with the text "Your cart is not empty. This build will replace the parts in it." next to it.
   - The button has `disabled` while no part is chosen.
   - The text shows whenever the cart is not empty, even before a part is chosen.

   *Proves:*
   - `test_r06_page_says_that_the_cart_will_be_replaced`: with a filled cart, and not with an empty one
   - `test_r06_button_needs_a_part`: example 4, including "Remove"

4. **`docs/fsd.md`**: R-06 gets the two texts for a part that cannot be bought, and says that the click opens the cart.

5. **`CLAUDE.md`**: a short note on the new view and the shared search for parts.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then examples 1, 2 and 4 in the running shop, and a look at the bar at 1280 and 390 pixels if a browser is available.

## Not in this ticket
- **Fit texts on the build page** (SHOP-14, SHOP-15). Until then the customer first sees them in the cart.
- **"Sold out" in the lists** (R-16, SHOP-15). Until then a sold-out part can be chosen, but the click refuses it.
- **A broken check** (R-17, SHOP-16). Until then the parts go into the cart, but the cart page itself breaks.
- **The exact comparison with the mockup** (R-15, SHOP-17).
