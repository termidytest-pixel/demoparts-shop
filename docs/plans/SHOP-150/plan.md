# SHOP-150: The list on the build page says how many of its parts fit

## Context
Today the customer must read every line of a list to see which parts fit. After this ticket, "Fit your build: 3 of 6." stands above the open list when a part is chosen in another place (R-40). The page already works out the texts next to each part (R-07), so the line only counts the parts without one. The fit module does not change.

## Where the FSD is silent or unclear
1. **The check is broken (R-17).** No part has a text then, so a simple count would say "6 of 6". **Agreed:** no line, and one more sentence in R-40: *"When the fit check is broken (R-17), there is no such line."*
2. **The chosen part has the gap.** If the socket of CPU-0101 is unknown, the R-05 text is about the processor, so the motherboards have no text. R-40 counts parts without a text, which gives "6 of 6", but it also says that a part we cannot check does not count. **Agreed:** count the texts, so that the number always matches the list. No real part has a gap today.

With only CPU-0101 chosen, the cases say "5 of 5", although nothing is compared yet. R-40 asks for this as written.

## Steps

1. **`demoparts/build/views.py`**: count the listed parts without a text. There is no count when no other place has a part, or when the check is broken, including when it breaks only in the list.

2. **`build_page.html`, `build.css`**: the line between the heading of the open place and its parts, in the page's existing style.

   *Steps 1 and 2 prove*, in `tests/test_build.py`:
   - `test_r40_no_line_without_a_part_in_another_place`: nothing chosen; only MB-0201 with the motherboards open; only CPU-0101 with the processors open
   - `test_r40_line_says_how_many_motherboards_fit`: CPU-0101, exact text "Fit your build: 3 of 6."
   - `test_r40_sold_out_part_counts`: MB-0201 sold out, still 3 of 6
   - `test_r40_part_we_cannot_check_does_not_count`: GPU-0401 with the cases open gives 3 of 5, and 2 of 5 without the maximum graphics card length of CASE-0503
   - `test_r40_no_line_when_the_check_is_broken`: broken everywhere, and broken only in the list

3. **`docs/fsd.md`**: the sentence from point 1.

4. **`docs/traceability.md`**: a row for B-40 and R-40.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then both R-40 examples in the running shop, and a look at 1280 and 390 pixels if a browser is available.

"Place order" does not change, so there are no new guest and signed-in cases.

## Not in this ticket
- **Hiding or sorting** parts that do not fit.
- **A text in the list when the chosen part has the gap** (point 2).
- **The mockup**, which does not show this line.
