# SHOP-91: One click empties the build page

## Context
To begin again, the customer has to click "Remove" next to every chosen part, up to six times. After this ticket "Start over" stands under the title as soon as one part is chosen, and one click empties all six places without a change of the cart (R-06). SHOP-47 left this part of R-06 open.

## Steps

1. **`demoparts/templates/oscar/build/build_page.html`**: under the title stands either the line "New to this?" or the link "Start over", so there is never both or neither. Both use `has_parts`, which the view already gives. The build lives only in the address, so the link is the address of the build page without any parts: a normal link, like "Remove", that never touches the cart. No change in `views.py`.
   *Proves:* R-06, the example with "Start over". `tests/test_build.py`:
   - `test_r06_start_over_empties_the_build_and_keeps_the_cart` (CPU-0101 and MB-0202, with CPU-0103 in the cart)
   - `test_r06_start_over_stands_under_the_title_from_the_first_part` (not there without a part; there once, between the title and the drawing, with one part and with six)

2. **`demoparts/static/demoparts/build.css`**: the link is underlined, like "Remove".

## Verification
`python manage.py check`, `python manage.py test`. Then a look at the page at 1280 and 390 pixels.

## Not in this ticket
- **A question before the click** ("Are you sure?"): R-06 says that the click empties the places at once. The browser's "Back" brings the build back, because the build is in the address.
- **The open list**: after the click it is the list of processors, as on a page opened from the menu. The line "New to this?" says to start there.

## Left to do
**What ran:** both new tests failed before the code (the link was not on the page). After it, `manage.py check` finds no issues and all 427 tests pass. No test is red. The hook after the edit names one type error in `tests/test_build.py`, about `remove` of the test class; it is not from this change and still there.

**Not checked: how the page looks.** Chrome and Chromium do not start in the sandbox, so nobody has seen the link in a browser yet. A person looks at `/build-your-pc/` in the running shop, at 1280 and 390 pixels:
- Choose CASE-0502: "Start over" takes the place of the line "New to this?", between the title and the drawing. It is easy to see, and easy to tap on a phone.
- Choose CPU-0101 and MB-0202 at 390 pixels: "Start over" stands above the red text, with enough distance.
- Click "Start over": the page is empty, and the browser's "Back" brings the build back.
