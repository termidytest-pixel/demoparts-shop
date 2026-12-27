# SHOP-82: A full set of six parts that fit costs 5% less

## Context
Today the good build costs $972.96 everywhere. After this ticket, one part of each of the six kinds costs 5% less if the fit check finds no problem (R-31). The build page shows the lower price next to the total, and the cart and the order show the discount. It is an Oscar offer, so staff can switch it off with "Suspend offer". Oscar's own templates already show its name and amount in the cart, the checkout and the order. Branch from `work-s12`, as the ticket says.

## Steps

1. **`demoparts/discount/full_set.py`** (new app, label `discount`): the only place that counts the 5%.
   - `get_discount(prices)`: 5% of `get_total(prices)`, rounded to the nearest cent, half a cent up.
   - `is_offer_on()`: the offer is there and active.

   *Proves:* the amounts of R-31, `tests/test_discount.py`:
   - `test_r31_discount_of_good_build` ($48.65)
   - `test_r31_discount_with_expensive_card` ($141.20)
   - `test_r31_half_a_cent_goes_up`

2. **`demoparts/discount/models.py`**: two proxy classes under our own label.
   - `FullSetCondition` first looks for all six kinds, by slug, on lines that no other offer has used. Only then does it call `check_basket`, and only an empty list counts. R-05, R-12 and R-17 therefore all mean no discount. It gives no "one more part" message (R-08).
   - `FullSetBenefit` splits the rounded discount over the six lines in whole cents that add up exactly. Other products get nothing.

3. **`demoparts/discount/migrations/`**: `0001` for the proxy classes. `0002` creates the offer "5% off for a full set": a site offer, exclusive, once per cart, without an end date. It can be undone. **`demoparts/settings.py`**: one line after `oscar.apps.offer`.

   *Proves (steps 2 and 3):* R-31 in the cart and the order:
   - `test_r31_good_build_in_cart`: "5% off for a full set", $48.65 and $924.31
   - `test_r31_parts_from_product_pages_get_the_same`
   - `test_r31_second_part_of_a_kind_has_no_discount`
   - `test_r31_cable_gets_nothing_off` ($48.65 and $929.31)
   - `test_r31_does_not_combine_with_another_offer`
   - `test_r31_cart_does_not_say_what_is_missing`
   - `test_r31_order_has_the_discount_as_guest`, `..._signed_in`: the discount, the order total and the sum of the lines

4. **`demoparts/build/views.py`**, **`partials/discount.html`**, the R-31 section of **`build.css`**: with six parts, no fit problem and the offer on, the bar shows "With 5% off for a full set: $924.31" after "Total: $972.96". The view uses the fit answer it already has and does not ask again.

   *Proves:* R-31 on the build page:
   - `test_r31_build_page_shows_the_lower_price`, also with GPU-0401 ($2,823.95 and $2,682.75)

   And on the build page and in the cart together:
   - `test_r31_no_discount_without_power_supply`, `test_r31_no_discount_for_parts_that_do_not_fit`, `test_r31_no_discount_when_data_is_missing`
   - `test_r31_broken_check_has_no_discount`
   - `test_r31_staff_switch_the_offer_off`: through the staff page

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`; no existing test changes, and nothing is written into `.venv`. Then `migrate` and the four R-31 examples in the running shop with a test copy of the database, the order as a guest and signed in. Screenshots of the build page at 1280 and at 390.

## Good to know
- **Another offer on the same parts:** the FSD does not say which one wins. Oscar decides: the higher priority, and at the same priority the older offer.
- **Oscar's messages** "Your basket now qualifies for..." and "Your basket no longer qualifies for..." can show in the cart. They do not say what is missing.
- **A sold-out part in a chosen build** still counts for the lower price on the build page, as it does for the total.

## Not in this ticket
- **A text such as "one more part and you save 5%"**, discount codes, an end date.
- **The discount in the list of saved builds** (R-30).
- **`CLAUDE.md`, `docs/traceability.md`** and the other files that the ticket gives to somebody else.
