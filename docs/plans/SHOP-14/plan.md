# SHOP-14: The build page shows at once what does not fit among the chosen parts

## Context
Today the build page says nothing when the chosen parts do not fit; the customer first sees it in the cart. After this ticket, every choice and every "Remove" shows all the problems between the chosen parts, in the same words as the cart (R-09, with R-01 to R-05).

**How it works:** every choice is already a link that makes the server draw the page again. The page will ask the fit module each time, so it needs no "check" button and no JavaScript. The ticket and the FSD agree, and SHOP-7 and SHOP-12 are Done.

## Steps

1. **`demoparts/apps/basket/fit.py`**: the code that turns a cart line into a part for the fit module is split, so that it also works for a product that is not in a cart. The cart and the build page then send the same data. Cart and checkout behave as before.
   *Proves:* the existing cart and checkout tests still pass.

2. **`demoparts/build/views.py`**: asks the fit module about the chosen parts and gives the problems to the template.

3. **`demoparts/templates/oscar/build/build_page.html`** and **`demoparts/static/demoparts/build.css`**: the texts stand between the page title and the drawing, at every screen width. R-01 to R-04 are red, in the mockup's colours. R-05 has a calmer colour.

   *Steps 2 and 3 prove*, in `tests/test_build.py`, by following the links:
   - `test_r01_to_r05_good_build_has_no_warning`: also after each part is added
   - `test_r01_page_shows_processor_does_not_fit`, and the same for R-02, R-03 and R-04 (exact texts, once each)
   - `test_r03_limit_on_page`: 338 mm and 339 mm
   - `test_r04_limit_on_page`: 330 W and 331 W
   - `test_r05_page_shows_what_we_cannot_check`: both parts chosen; the text does not have the red style, and the build can still go into the cart
   - `test_r05_other_problems_still_show_on_page`
   - `test_r09_processor_and_memory_texts_show_together`: then MB-0202 replaces MB-0203 and both texts go
   - `test_r06_remove_empties_the_place` (extended): example 3 in full, with the R-01 text before "Remove" and gone after it

   In `tests/test_checkout.py`, as the team rule asks:
   - `test_r05_build_from_the_page_can_be_ordered_as_guest`, `..._signed_in`: GPU-0401 + CASE-0503 without its limit, one order is made

4. **`CLAUDE.md`**: the note on fit checks says that the build page asks through `fit.py` too.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the R-01, R-06 and R-09 examples in the running shop, and a look at the page at 1280 and 390 pixels if a browser is available.

## Not in this ticket
- **Reasons and "Sold out" next to the parts in the lists** (R-07, R-16, the last sentence of the R-05 example: SHOP-15).
- **A broken check** (R-17, SHOP-16). Until then an error in the fit module also breaks the build page, as it already breaks the cart.
- **The texts inside the drawing on a laptop** (R-15, SHOP-17). Until then they stand above it, as on a phone.
- **New fit checks.** The fit module does not change.
