# SHOP-65: One click puts the suggested build in the cart, or opens it for changes

## Context
Today the assistant shows a checked build, but the customer has to find the six parts again to buy them. After this ticket, "Yes, put it in the cart" and "Change this build" stand under the build (R-23). The cart code (`PutBuildView`) and the build page stay as they are. Neither the button nor the link needs the model, so both work when the assistant is closed (R-26). The ticket and the FSD agree. Design: decision 0002, "Where the other rules live".

**Agreed with the plan:**
- **Every build in the conversation has its own button and link**, not only the newest, because R-26 says "a build already shown can still go in the cart". If the cart is not empty, the R-06 text stands next to each button.
- **If a part is sold out or no longer sold at the click, the build page opens with the R-06 text**, as `PutBuildView` does today. The customer can replace the part there. The conversation stays.
- **The cart uses today's prices.** If a price changed after the build was shown, the cart total differs from the one in the conversation, and nothing says so. The FSD has no text for this.

## Steps

1. **`demoparts/assistant/builds.py`**: `Build` gets the address of the build page with its six parts, made with `build_address`.

   **`templates/oscar/assistant/assistant_page.html`**: under each build, a form that posts the six part numbers to `basket:put-build`, the "Your cart is not empty" text if needed, and the link. They do not depend on whether the message field is open.

   *Proves*, in `tests/test_assistant.py`, by sending the form that is really on the page:
   - `test_r23_click_replaces_the_cart_as_guest`, `..._signed_in`: FSD example 1. CPU-0103 stays in the cart until the click, then only the six parts are there
   - `test_r23_empty_cart_has_no_replace_text`
   - `test_r23_part_sold_out_before_the_click_as_guest`, `..._signed_in`: FSD example 2
   - `test_r23_part_no_longer_sold_before_the_click`
   - `test_r23_change_this_build_opens_the_build_page`: the same six parts, and the cart does not change
   - `test_r23_each_build_has_its_own_button`: with two builds, each button puts in its own parts
   - `test_r26_shown_build_goes_in_the_cart_when_closed_as_guest`, `..._signed_in`: limit reached, switch off and late answer
   - `test_r23_full_conversation_keeps_the_button`: after message 20
   - `test_r23_only_a_build_has_the_button` (added during the work)

2. **`demoparts/assistant/conversation.py`**: the instructions said that only the page "Build your PC" puts parts in the cart. New meaning: the model still cannot do it, but the customer can with the button under the build. So a typed "yes, put it in the cart" gets a correct answer.

   *Proves:* `test_r23_model_knows_the_button`

3. **`static/demoparts/assistant.css`**: the button in the yellow of the build page, with the link next to it. On a phone they wrap.

4. **`CLAUDE.md`**: one line in the assistant section.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then, in the running shop with a false model at 1280 and 390 pixels: both R-23 examples, "Change this build" and the three R-26 cases.

A false model cannot show whether the real one follows the new instruction. That needs a message with a real key.

"Place order" does not change, so it gets no new cases. The existing guest and signed-in ones run with the full suite.

## Not in this ticket
- **Changes to the build page, `PutBuildView` or the checkout.**
- **Links on part names, dollar amounts, and builds written in plain words** (R-24, R-22): SHOP-66. The assistant stays off until then.
- **The model does not know the motherboard sizes**, so it can waste some of its three tries (R-27). We change nothing now; a comment on SHOP-67 asks to look at it with the 20 questions.
