# SHOP-90: "Help me choose" shows the lower price of a full set

## Context
"Help me choose" shows only $972.96 for the good build, but the customer pays $924.31. After this ticket the shop also writes "With 5% off for a full set: $924.31" under the total (R-33). The build page, the list of saved builds, the cart, the checkout and the order already show the right amounts and do not change.

## Steps

1. **`demoparts/assistant/builds.py`**: a new function, `get_lower_prices(builds)`, returns the lower price of each shown build, or `None`.
   - `get_full_set_price` in `demoparts/discount/full_set.py` decides, as for the build page and the list. There is no second rule and no second 5%.
   - The amount comes from the prices that stand in the conversation, so it always belongs to the total above it.
   - Whether there is a discount is asked each time the page opens. So the line goes when staff switch the offer off, when the check is broken (R-17), and when we no longer sell a part.

2. **`demoparts/assistant/conversation.py`**, **`views.py`** and **`assistant_page.html`**: the view puts the lower price at each turn with a build. The line under the total is the build page's `partials/discount.html`, so the words exist only once.
   *Proves:* R-33 in "Help me choose", `tests/test_assistant.py`:
   - `test_r33_build_shows_the_price_to_pay_as_guest`, `..._signed_in`: GPU-0402 at $259.00, "Total: $982.96" and "With 5% off for a full set: $933.81", then "Yes, put it in the cart" and $933.81 to pay
   - `test_r33_offer_off_shows_only_the_total`: for a build that was already shown and for a new one
   - `test_r33_each_build_has_its_own_lower_price`
   - `test_r33_lower_price_belongs_to_the_shown_total`: after a new price in the shop
   - `test_r33_no_lower_price_when_the_check_is_broken`
   - `test_r33_no_lower_price_with_a_part_we_no_longer_sell`
   - `test_r33_shop_writes_the_lower_price_and_not_the_model`: the model does not get the line, and its own words with that amount are still refused (R-22)

3. **`demoparts/static/demoparts/assistant.css`**: the line is dark here. On the build page it is yellow on a dark bar, and nobody could read that on white.

4. **`CLAUDE.md`**, **`docs/traceability.md`** and the comments in `full_set.py`: they name "Help me choose" too.

## Verification
`python manage.py check` and `python manage.py test`.

## Not in this ticket
- **The limit** (R-20) and **"The cheapest full PC in our shop costs $852.96 today"** (R-21) stay without the discount, as their rules say.
- **The instructions to the model** stay as they are: the assistant still promises no discount (R-22, R-33).

## Left to do
**What I ran**
- The eight new tests failed before the code and pass now.
- `manage.py check`: no issues. `manage.py test`: 423 tests, all green. No test is red.
- Not run: `makemigrations --check --dry-run`, because this workflow does not allow it. The change touches no database model.
- Not run: the 20 questions to the real model. What we send to it did not change.

**What a person must look at in the running shop** (I have not seen the page in a browser)
- "Help me choose" with a build, at 1280 and at 390 pixels: the new line stands under "Total: ..." and is dark and easy to read.

**Good to know**
- **A price that changes after the build was shown:** the conversation keeps its old total, as before, and the lower price belongs to that total. The cart uses today's prices (R-23), so there the two pages can still differ.
- **A question about the new line:** the model does not know the line. If a customer asks about the 5%, it can say that it gives no discounts, and an answer with $924.31 becomes the R-22 text. R-33 wants no promise from the assistant, so I left it. If customers ask about it often, I would make a ticket for one sentence in the instructions, checked with the 20 questions.
