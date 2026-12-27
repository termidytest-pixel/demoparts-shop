# SHOP-29: The last page of the checkout does not say that an email has been sent

## Context
The last page says "Your order has been placed and a confirmation email has been sent", which is not true. Oscar's sentence has no block of its own, so our template must override the whole `content` block. The ticket and the FSD agree.

## Decisions
1. **Reuse Oscar's inner blocks instead of copying the page.** Our `content` block has the new sentence and Oscar's two-column frame. The delivery, contents, tracking and button blocks are filled with `{{ block.super }}`. After an Oscar upgrade, a new block or a change to the frame would have to be added by hand.
2. **The order decides which text shows, not the session.** An order with a customer gets the "your account" text, and any other order gets the guest text. Oscar uses the same test for "Tracking your order".
3. **The order number gets its own line, "Order number: 100001", next to the sentence.** It is also in the heading, but the guest is asked to write it down. Oscar's "Please make a note of this reference..." goes, because the new text replaces it.

## Steps (test first)
1. **Guest**, in `demoparts/tests/test_checkout.py`: `test_r14_last_page_says_no_emails_as_guest`
   - It checks for the exact FSD text once, the order number, and no "confirmation email" or "has been sent".
   - See it fail on Oscar's sentence, then change `demoparts/templates/oscar/checkout/thank_you.html` until it passes.
2. **Signed in**: `test_r14_last_page_says_no_emails_signed_in`
   - It makes the same checks with the other text. It also opens the "your account" link, which must lead to this order.
   - See it fail on the guest text, then add the signed-in text.
3. **Rest of the page**: both tests also check that the address, payment, parts, total and buttons are still there, and "View order status" for the guest only. These checks protect what exists today.
4. **Documents**: this plan, and `thank_you.html` in the R-14 row of decision 0001. The FSD is already done.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python manage.py test --parallel 4`. Then both FSD examples in the running shop, as a guest and signed in, in a temporary copy of the database and index.

## Not in this ticket
- **Real emails, and the "Email sent" page for a new password**, as the ticket says.
- **The email Oscar still prints in the `runserver` terminal** after each order. It reaches nobody.
- **`docs/traceability.md`**: it describes `main` at a named commit, so its R-14 row should be updated after the merge.
