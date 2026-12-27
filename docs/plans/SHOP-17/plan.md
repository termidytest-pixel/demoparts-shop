# SHOP-17: The build page looks like the chosen mockup, on a laptop and a phone

## Context
Most of the look is already there: the layout, colours, fonts, "Your build", the lists and the bottom bar match the mockup. After this ticket the rest does too (R-15).

**What differs from the mockup today:**
- **The fit texts** stand above the drawing on a laptop too. They should be inside it.
- **The drawing doesn't show the problem.** The mockup has red outlines, a processor or memory that sits crooked beside its empty slot, and a red line where the case ends.
- **The names under "Your build"** aren't red for parts that do not fit.

The ticket and the FSD agree, and SHOP-12 to SHOP-15 are Done. The mockup opens with the motherboard list and our page with the processor list, so they are compared with the motherboard list open.

**Agreed with the plan:**
- The normal shop header stays, so the page differs from the mockup above the title. It holds the menu, the cart and the search, and R-06 needs "Build your PC" in that menu.
- The R-17 text stays above the drawing on a laptop too, because it is about no single part.

## Steps

1. **`demoparts/build/views.py`**: tells the template which places have a part that does not fit (R-01 to R-04), which rules are broken, and where each text stands in the drawing. The fit module and `fit.py` do not change.
   - R-01 to R-04 stand where the mockup has them.
   - R-05 stands at the part with the missing value: processor and motherboard at the R-01 spot, memory at R-02, graphics card and case at R-03, power supply at R-04.
   - Texts that share a spot stand under each other.

2. **`drawing.html`, `notes.html` (new), `build_page.html`, `build.css`**: the missing pieces of the mockup.
   - Above 700 pixels the texts show in the drawing, and up to 700 above it. This is the mockup's own limit. Both copies are in the HTML and CSS hides one, also from screen readers.
   - R-05 uses today's yellow and gives no red outline or red name.
   - The texts in the drawing do not block clicks on the parts under them.

   *Steps 1 and 2 prove*, in `tests/test_build.py`:
   - `test_r15_good_build_has_no_problem_in_the_drawing`: also the page title and "Total: $972.96"
   - `test_r15_processor_text_stands_in_the_drawing`: example 2, with the text in both places, and only the processor and motherboard marked
   - `test_r15_other_rules_stand_in_the_drawing`: R-02, R-03 with its line at the case's limit, and R-04
   - `test_r15_unknown_value_is_in_the_drawing_and_not_red`: example 3
   - `test_r15_texts_at_the_same_spot_both_show`: R-01 with a missing power draw
   - `test_r15_broken_check_is_not_in_the_drawing`: the R-17 text stays above it

3. **`CLAUDE.md`**: one sentence in "Build page" on the two copies of each text.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Tests cannot see the look, so Chrome screenshots of all three examples at 1280 and 390, on a copy of the database; examples 1 and 2 next to the mockup. Also R-01 to R-04 all together, for texts that cover each other. The product owner compares the screenshots too.

"Place order" does not change, so there are no new guest and signed-in cases. The existing ones run with the full suite.

## Not in this ticket
- **A new look for the rest of the shop**, new functions, and other screen sizes.
- **Many missing values at once:** three or four texts at one spot could cover other parts of the drawing. No real part has a gap today.
