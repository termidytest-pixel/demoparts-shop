# SHOP-10: The customer pays in cash when the parcel arrives

## Context
Orders already go through without taking a payment, but three checkout pages still show Oscar's own texts:
- **Payment step:** "This page needs implementing within your project", with links to online payment libraries.
- **Preview:** "Payment details to go here", with a "Change" link.
- **Confirmation:** "No payment was required for this order", which is wrong for a customer who pays the courier.

After this ticket, all three say **"You pay in cash when the parcel arrives."** Only texts change, so no Python code is needed. Design: decision 0001, "Where the other rules live". The confirmation page is not named in the ticket; the product owner agreed to it with this plan.

## Steps

1. **`demoparts/templates/oscar/checkout/partials/cash_payment.html`** (new): the sentence, kept in one place for the three pages.

2. **`demoparts/templates/oscar/checkout/payment_details.html`** (new): extends Oscar's template. The heading becomes "Payment" instead of "Enter payment details". The page has the sentence and the "Continue" button, with no library links and no fields.
   *Proves:* R-13, payment step. `tests/test_checkout.py`:
   - `test_r13_payment_step_says_cash_as_guest`, `..._signed_in`: the good build, the exact text once, none of Oscar's text or links, no field to fill in, and "Continue" leads to the preview.

3. **`demoparts/templates/oscar/checkout/preview.html`** (new): overrides only the `payment_method` block. It has the sentence and no "Change" link, because there is nothing to choose.

4. **`demoparts/templates/oscar/checkout/thank_you.html`** (new): overrides only the `payment_info` block, with the sentence in place of "No payment was required for this order."
   *Proves (steps 3 and 4):* R-13, "The order can be placed":
   - `test_r13_good_build_is_ordered_with_cash_as_guest`, `..._signed_in`: the text once on the preview and once on the confirmation, none of Oscar's texts, and one order with the six parts.

5. **`docs/decisions/0001-where-the-fit-check-runs.md`**: add `thank_you.html` to the R-13 row, which names only the other two templates.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the R-13 example in the running shop, as a guest and signed in, up to the confirmation page.

## Not in this ticket
- **Card or online payment**, which version 1.0 does not have.
- **Real emails to customers.** The confirmation page will still say that an email has been sent.
- **The demo shop text** (R-14), already done in SHOP-11.
- **A payment record on the order.** The staff pages will not show "cash" on an order; R-13 does not ask for it.
