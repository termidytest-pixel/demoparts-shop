# SHOP-47: The build page is easier for a beginner

## Context
Three people who had never built a PC opened "Build your PC" and did not know where to start. After this ticket a line under the title tells them, as long as no part is chosen (R-06). The product owner chose only this line: nothing changes in the lists.

## Steps

1. **`demoparts/templates/oscar/build/build_page.html`**: the line stands directly under the title, on a phone and on a laptop. It uses `has_parts`, which the view already gives for the button, so the line and the button that cannot be clicked always change together. No change in `views.py`.
   *Proves:* R-06, example 5 (the new line). `tests/test_build.py`:
   - `test_r06_page_without_parts_says_where_to_start` (exact text, once, between the title and the drawing)
   - `test_r06_first_part_takes_away_where_to_start` (CASE-0502 first takes its place and the line is gone; after "Remove" it is back)

2. **`demoparts/static/demoparts/build.css`**: the distance to the drawing and the width of the drawing.

## Verification
`python manage.py check`, `python manage.py test`. Then a look at the page at 1280 and 390 pixels.

## Not in this ticket
- **"Start over"** and its example. R-06 has it too, but the answer of the product owner in this ticket is only the line.
- **Texts in the lists**: the product owner said no.

## Left to do
**What ran:** both new tests failed before the code (the line was not on the page). After it, `manage.py check` finds no issues and all 417 tests pass. No test is red.

**Not checked: how the page looks.** The sandbox stops Chromium (`socket() failed: Operation not permitted`), so nobody has seen the line in a browser yet. A person looks at `/build-your-pc/` in the running shop:
- At 1280 and 390 pixels, with no part chosen: the line stands between the title and the drawing, with the same distance above and below, and is easy to read.
- `/build-your-pc/?processor=CPU-0999`: the line stands above "We do not sell CPU-0999."
- Choose CASE-0502: the line is gone and the drawing moves up. Is that jump fine?

**"Start over" is still missing.** R-06 on `main` describes it, with an example, but this ticket asks only for the line. It needs its own ticket, if there is none yet; until then R-06 is not complete.
