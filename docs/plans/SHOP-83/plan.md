# SHOP-83: "Only 1 left" stands next to the last piece of a part

## Context
The customer can't see that a part is about to run out. After this ticket, "Only 1 left" stands next to a part when exactly one piece can still be bought (R-32). It shows in the list and under "Your build" on the build page, on the product page and on the category pages. The number comes from the availability that `get_parts()` already asks for, which leaves out pieces in placed orders. R-07 and R-16 stay as they are.

## Steps

1. **`demoparts/build/parts.py`**: `BuildPart` gets `is_last`, which `get_parts()` sets when the availability has `num_available` of exactly 1. A product whose stock is not tracked has no such number, so it is never the last one. `get_total` stays as it is.

2. **`partials/last_item.html`**: `<span class="last">Only 1 left</span>` if `part.is_last`. `build_page.html` already includes it in both places. The span has its own class, not `tag`, which means "Sold out".
   **`build.css`**, only the R-32 section: bold and not red, because it stops nobody. It gets its own place in both grids, with phone styles if needed.
   *Proves:* R-32 on the build page, R-07 and R-16. New `tests/test_last_item.py`:
   - `test_r32_last_piece_on_build_page`: stock 1, in the list and under "Your build", and at no other part
   - `test_r32_two_pieces_have_no_text`: all pages
   - `test_r32_sold_out_part_says_only_sold_out`: build page; the product and category pages have no "Only 1 left" either
   - `test_r32_last_piece_that_does_not_fit_has_both_texts`: with CPU-0103; MB-0201 can still be chosen
   - `test_r32_choosing_does_not_reserve`: a second visitor still sees the text and can choose the part
   - `test_r32_part_without_tracked_stock_has_no_text`

3. **New `demoparts/templates/oscar/catalogue/partials/stock_record.html`**: a copy of Oscar's 4.2 template plus one line under the availability, with a comment that says what we added. It needs a copy because Oscar's template has no blocks.
   *Proves:* R-32 on the other pages:
   - `test_r32_last_piece_on_product_page`
   - `test_r32_last_piece_on_category_page`: only at MB-0201
   - `test_r32_pieces_in_orders_do_not_count_as_guest`, `..._signed_in`: stock 2, order the good build, then the text is in all four places. Both paths, by the team rule for "Place order".

## Verification
- `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python manage.py test`. No existing test changes.
- The three R-32 examples in the running shop on port 8116, with a test copy of the database, at 1280 and at 390. The shop is stopped afterwards.

## Good to know
- **More pages than R-32 names:** Oscar uses the same template for search results, "recently viewed", recommended items and the review page, so the text shows there too. It is true there as well.
- **Two texts on the product page:** Oscar already says "In stock (1 available)". That stays, and "Only 1 left" stands under it.
- **After an Oscar upgrade**, our copy of `stock_record.html` must be compared with Oscar's.
- **Branch:** `SHOP-83-R-32-only-1-left`, from `work-s12`.

## Not in this ticket
- Reserving a part, a text for two or three pieces, and the text in the cart.
- Saved builds (R-30) and the discount (R-31), with their files.
- `build_page.html`, `demoparts/apps/`, `demoparts/compat/`, `tests/base.py`, the old test files, `CLAUDE.md` and the other docs. If one of them must change, stop and ask.
