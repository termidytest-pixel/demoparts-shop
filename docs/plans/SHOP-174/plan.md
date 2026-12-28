# SHOP-174: "Help me choose" shows the lower price of a full set too

## Context
R-33 says that one build has one price on every page. "Help me choose" shows only "Total: $972.96" for the good build, and the customer pays $924.31. Section 9 made the page and section 12 the discount; neither knew of the other.

## Steps
1. **`docs/fsd.md`**: "Help me choose" joins the list of pages of R-33, with one example. The rule says who writes the amount: the shop, not the assistant.
2. **`demoparts/tests/test_assistant.py`**, before the code: six `test_r33_...` tests with the false model. No request goes to the real API.
3. **`demoparts/assistant/builds.py`**: a shown build asks `get_full_set_price()`, the function of the build page and the list. **`assistant_page.html`** shows the line of `partials/discount.html`, so the words exist only once. The yellow of the build page is for its dark bar, so here the line has the dark text colour.
4. **`docs/traceability.md`**: the ticket and its tests.

## Decisions
- **The assistant's instructions do not change.** The model does not read the lower price, and an answer in its own words with $924.31 is still stopped (R-22).
- **The two amounts belong together.** An earlier build in the conversation keeps the prices of its moment (R-20), so its lower price is 5% off those prices. If staff switch the offer off, the line disappears from every build.
- **The fit check does not run again** for a build that was shown: it passed before.

## Not in this ticket
- **R-21 and the limit.** "The cheapest full PC in our shop costs $852.96 today" and the customer's limit still count without the 5%. With a limit of $930, the good build does not show, although the customer would pay $924.31. That is a question for the product owner.

## Verification
`python manage.py makemigrations --check --dry-run`, `python manage.py test`, and the page in the running shop with a false model.
