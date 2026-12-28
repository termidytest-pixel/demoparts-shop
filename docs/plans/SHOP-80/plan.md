# SHOP-80: The total of a build in one function, and three empty places on the build page

## Context
`BuildView` counts the total itself, inside `get_context_data`. The saved builds list (R-30) and the discount (R-31) need the same total, and R-30, R-31 and R-32 all add something to the build page. After this ticket there is one function for the total, and each of the three tickets has its own template and its own section of `build.css`. The customer sees no change. R-00: no FSD rule applies.

## Steps

1. **`demoparts/build/parts.py`**: `get_total(prices)` returns the sum of the prices, without the discount, and `Decimal('0.00')` for none. It takes prices, not `BuildPart`s, because the discount will also call it for cart lines, which have no `BuildPart`. It needs no page and no request. **`demoparts/build/views.py`**: `BuildView` calls it, and its own sum goes.
   *Proves:* one total for everybody. `tests/test_build.py`, without the page:
   - `test_r00_total_of_good_build` ($972.96)
   - `test_r00_total_of_no_parts` ($0.00)

2. **Three templates in `demoparts/templates/oscar/build/partials/`**, each with only a template comment. `build_page.html` includes them, without a wrapper element, because an empty one would add a gap:
   - `saved_builds.html` (R-30): after the list "Your build", outside the cart form.
   - `discount.html` (R-31): in the bar at the bottom, straight after "Total: ...".
   - `last_item.html` (R-32): in the list after "Sold out", and under "Your build" after the price, only for a chosen part. Both pass `part`.

   *Proves:* `test_r00_empty_places_are_on_the_page`: the page uses all three, and `last_item.html` gets the right part in both places.

3. **`demoparts/static/demoparts/build.css`**: three marked, empty sections (R-30, R-31, R-32) after the general styles and before the first `@media`. The phone styles of each ticket go there too.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`; no existing test changes. Then the running shop: screenshots before and after at 1280 and at 390, of the empty page, the good build, and CPU-0101 + MB-0202. Each pair must be identical.

## Not in this ticket
- **Saved builds, the discount, the last-item text** (R-30, R-31, R-32).
- **`settings.py`, `urls.py`, `docs/brd.md`, `docs/fsd.md`**: they belong to somebody else.
- **The cart's own total**: it stays Oscar's.
