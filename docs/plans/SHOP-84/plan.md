# SHOP-84: The list of saved builds shows the lower price too

## Context
The list "Saved builds" shows only $972.96 for the good build, but the customer pays $924.31. After this ticket the list also says "With 5% off for a full set: $924.31" next to the total (R-33). The build page, cart, checkout and order already show the right amounts, and new tests keep them equal. Branch from `work-s12`, as the ticket says.

## Steps

1. **`demoparts/discount/full_set.py`**: a new function, `get_full_set_price(chosen, fit_problems=None)`, is the only place that decides who gets the lower price.
   - It returns the lower price if all six kinds are there, there is no fit problem and the offer is on. Otherwise it returns `None`.
   - Without `fit_problems` it asks `check_products` itself, and only when all six kinds are there. An empty list means "already checked, nothing wrong".

2. **`demoparts/build/views.py`**: the page calls this function with the fit answer it already has, in place of its own condition. The customer sees no change.
   *Proves:* R-31 stays as it is. The tests in `tests/test_discount.py` pass unchanged.

3. **`demoparts/saved_builds/views.py`** and **`saved_builds/list.html`**: each row gets its lower price from the same function. The line stands under the total in the same cell. It comes from the build page's `partials/discount.html`, so the words exist only once.
   *Proves:* R-33 in the list, `tests/test_saved_builds.py`:
   - `test_r33_list_shows_the_lower_price` ($972.96 and $924.31)
   - `test_r33_no_lower_price_for_parts_that_do_not_fit`
   - `test_r33_no_lower_price_when_data_is_missing`
   - `test_r33_no_lower_price_with_a_part_we_no_longer_sell`
   - `test_r33_no_lower_price_when_the_check_is_broken`
   - `test_r33_fit_is_asked_only_for_six_parts`

   The four "no lower price" tests show only the total, and the page still opens. The helper `list()` learns to read the new cell; the amounts in the old tests stay.

4. **`demoparts/tests/test_saved_builds.py`**: the whole R-33 example, with GPU-0402 at $259.00.
   - `test_r33_one_price_on_every_page_signed_in`: all five steps, with $982.96, $49.15 and $933.81. It ends with the offer switched off on the staff pages; the placed order keeps $933.81.
   - `test_r33_one_price_on_every_page_as_guest`: the same without the list. The guest has no account, so the order is read on the confirmation and on the page behind "View order status".

## Verification
- `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`.
- The five steps in the running shop on port 8112 with a copy of the database, as a guest and signed in. The shop is stopped afterwards.
- A look at the list at 1280 and at 390 pixels.

## Good to know
- **A sold-out part** still counts for the lower price in the list, as it does on the build page today.
- **One rare difference stays:** if the fit check breaks only on a part in the open list that is not chosen, the build page shows the R-17 text and no lower price. The list and the cart ask only about the build's own parts, so they still show it.

## Not in this ticket
- **"Sold out"** in the build and in the list, and **the motherboard against the case**: both have their own tickets.
- **A price that changes** between the last page of the checkout and "Place order".
- **`CLAUDE.md`**: the ticket does not list it.
