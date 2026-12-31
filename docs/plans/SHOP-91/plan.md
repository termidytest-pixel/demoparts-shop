# SHOP-91: One click empties the build page

## Context
To begin again, the customer has to click "Remove" up to six times. After this ticket **"Start over"** stands under the title as soon as one part is chosen, and one click empties all six places (R-06). The build lives only in the address of the page, so "Start over" is a link to the page without parts. It never touches the cart.

## Steps

1. **`demoparts/templates/oscar/build/build_page.html`**: the link, directly under the title, on a phone and on a laptop. It uses `has_parts`, which the view already gives for the button "Put the build in the cart". It leads to the plain address `/build-your-pc/`, so the list of processors is open again, as on the first visit. No change in `views.py`.
   *Proves:* R-06, the example with "Start over". `tests/test_build.py`:
   - `test_r06_start_over_empties_all_places_and_keeps_the_cart` (the example: CPU-0101 and MB-0202 chosen, CPU-0103 in the cart)
   - `test_r06_start_over_needs_a_part` (not there without a part, or with only an unknown part number; there with the first part, between the title and the drawing; gone after "Remove")

2. **`demoparts/static/demoparts/build.css`**: the link looks like "Remove", with the same height for a finger.

3. **`docs/traceability.md`**: the new tests in the row of R-06.

## Verification
`python manage.py check`, `python manage.py test`. Then a look at the page at 1280 and 390 pixels.

## Not in this ticket
- **The line "New to this?"**, which R-06 and the example also name. SHOP-47 adds it, on the branch `claude/SHOP-47-R-06`, which is not on `main` yet. A second copy here would show it twice after both merges.

## Left to do
**What ran:** both new tests failed before the code (the link was not on the page). After it, `manage.py check` finds no issues and all 417 tests pass. No test is red.

**Not checked: how the page looks.** Chrome and Firefox do not start in the sandbox, and there is no shop database here, so nobody has seen the link in a browser yet. A person looks at `/build-your-pc/` in the running shop, at 1280 and 390 pixels:
- With no part chosen there is no "Start over". Choose CPU-0101 and MB-0202: it stands between the title and the drawing, and on a phone also above the R-01 text. Is the space above and below it fine?
- With CPU-0103 in the cart, click it: all six places are empty, the list of processors is open, and the cart keeps CPU-0103.

**One part of the example has no test yet: the line "New to this?" is back.** The line comes with SHOP-47 and is not on `main`. "Start over" leads to the address of the first visit, which the test checks, so the line will be there after both merges. Whoever merges second then looks at it once in the shop.

**Merge with SHOP-47:** both tickets add one line directly under the title in `build_page.html`, so Git will show a conflict there. Keep both lines; the page never shows them together, because one needs a part and the other needs none.
