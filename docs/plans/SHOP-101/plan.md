# SHOP-101: One alert when the fit check is broken, and a log we can read at night

## Context
When the fit check breaks, nobody can check out (R-17), and today we learn it from an angry customer. After this ticket the developers get one email with the error, and `logs/shop.log` says why the check broke, without the repeated lines. What customers see does not change.

**Ticket and FSD:** no conflict. The FSD says only that the shop "writes the error down for the developers"; the email is new, so that line gets it (step 5).

## The two other alerts, counted on logs/shop.log
379 lines, 40 carts, 33 orders. All lines are from 70 seconds (23:23:04 to 23:24:14 UTC), so this looks like generated traffic: the shares are a hint, not a real day.

| Alert | Would ring | What was behind it |
|---|---|---|
| An order was refused | 12 times (12 of 40 carts) | 9 of the 12 customers changed the cart and ordered. 3 did not. |
| A customer did not order | 7 times (7 of 40 carts) | 4 only looked at a cart without problems. The other 3 are the same 3 as above. |
| The check is broken (this ticket) | 0 times | No R-17 line in the log |

Both make noise. Every refusal was the check doing its work. Neither alert is built.

## What the lines look like
```
... INFO order=100048 where=checkout rule=R-01 result=blocked parts=CPU-0105,MB-0202 cart=CPU-0105,MB-0202,RAM-0301 reason="processor LGA1700 != motherboard AM5"
... ERROR order=100090 where=checkout rule=R-17 result=blocked parts=- cart=CPU-0101,MB-0201 reason="the check is broken: KeyError: 'socket' (__init__.py:120, check_processor_fits_motherboard)"
```

## Decisions
1. **One email, then silence for one hour** (changed by the product owner). The first break after that hour sends one more. The shop does not remember products or notice that the check works again, and the email itself says how this works.
2. **The time of the last email is in a small file, `logs/fit_alert_sent`**, not in the database: the database can be what broke, and a refused request can undo its writes. There is no lock on it, so that the shop also runs on Windows: two customers at the same moment can give two emails, which is fine.
3. **The email never stops a customer.** If sending fails, the error goes to the server's error output, and the next break tries again.
4. **`parts=` stays the parts in conflict; `cart=` is new and names everything.** It is on every problem line, also R-05. `ok` and `ordered` lines already name the whole cart.
5. **"One line until the answer or the cart changes"** is for the checkout only, and for every answer, not only `ok`. The last answer is kept in the customer's session. The cart page logs as before. On the log above: 264 checkout `ok` lines become 33, and 379 lines become 148.

## Steps

1. **`demoparts/apps/basket/fit.py`**: `never_breaks` puts the cause in the R-17 `reason`: error type, message (cut at 300 characters), file name, line and function; no full path. The reason now differs each time, so `is_broken(problems)` looks at the rule, and `demoparts/build/views.py` uses it in place of `CHECK_IS_BROKEN in ...`.
   *Proves:* the existing R-17 tests of the build page, cart and checkout, and in `tests/test_cart.py`:
   - `test_r17_log_line_is_an_error_and_says_why`, also for an answer we cannot read

2. **`demoparts/alerts.py`** (new), called from `fit.py` for all three pages: `check_broke(error)`, as in decisions 1 to 3. The email has the traceback and the part numbers, and no customer data.
   **`demoparts/settings.py`**: the email goes to `developers@example.com` and is printed in the terminal, like the other emails.
   **`tests/base.py`**: the file goes to a temporary folder, and each test starts without a silence.
   *Proves,* new `tests/test_alerts.py`:
   - `test_r17_first_break_sends_one_email_with_the_error`
   - `test_r17_more_customers_send_no_more_emails_for_an_hour`
   - `test_r17_still_broken_after_an_hour_sends_one_more_email`
   - `test_r17_break_on_the_build_page_sends_the_email`
   - `test_r17_part_that_cannot_be_read_is_named_in_the_email`
   - `test_r17_failed_email_does_not_stop_the_customer_and_is_tried_again`
   - `test_r17_place_order_with_broken_check_sends_one_email_as_guest`, `..._signed_in` (also: no personal data in it)

3. **`demoparts/shop_log.py`**: R-17 lines are ERROR, and problem lines get `cart=`.
   *Proves:* the exact lines in the existing log tests, changed to the new form.

4. **`demoparts/shop_log.py`, `demoparts/apps/checkout/session.py`**: the checkout passes the session, and a line equal to the last one for this order number is not written again.
   *Proves,* `tests/test_checkout.py`:
   - `test_r00_checkout_logs_ok_once_for_one_order_as_guest`, `..._signed_in`
   - `test_r00_changed_cart_is_logged_again_as_guest`, `..._signed_in`
   - `test_r00_changed_answer_is_logged_again_as_guest`, `..._signed_in` (the check breaks and is repaired, same cart)

   `assert_order_is_logged` changes: "Place order" no longer repeats the `ok` line.

5. **`docs/fsd.md`** (special cases, "The module breaks": the developers get one email, then at most one an hour) and **`CLAUDE.md`** (the alert, its settings, the new log form).

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`; the tests must leave the real `logs/` alone. Then in the running shop, on a copy of the database: break the check on purpose, open the cart as two customers, press "Place order" as a guest and signed in: one email, ERROR lines with the cause. Repair it, place an order: one `ok` line at the checkout. Break it again within the hour: no email. Set the time in the file back by more than an hour: a second email.

## Not in this ticket
- **The two alerts counted above.**
- **A mail server.** Until there is one, the alert is only in the terminal.
- **A new break within the hour after a repair** sends no email.
- **An alert when nobody visits.** The shop notices a broken check only when a customer meets it.
- **A different error within the hour** sends no email. In the cart and at the checkout it is in the log.
- **Log lines for the build page.** It writes none today; a break there sends the email.
- **More than one server.** The file is on one machine, like SQLite.
