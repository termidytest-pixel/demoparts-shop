# SHOP-100: A complaint can be answered from the log

## Context
A customer writes "the site says my parts do not fit, but they do", and support cannot see which cart it was or what the shop compared. After this ticket, `logs/shop.log` has a line for each fit answer in the cart and at the checkout, for each order, and for each value that an import changes.

No FSD rule asks for this (R-00), and what customers see does not change. The FSD says what a problem from the fit module contains, so it gets one more point (step 1).

## What the lines look like
```
2027-06-14T10:42:07Z INFO order=100318 where=cart rule=R-03 result=blocked parts=GPU-0401,CASE-0501 reason="card 348 mm > case 338 mm"
2027-06-14T10:43:10Z INFO order=100318 where=checkout rule=- result=ok parts=CPU-0101,MB-0201 reason="no problem found"
2027-06-14T10:44:02Z INFO order=100318 where=checkout rule=- result=ordered parts=CPU-0101,MB-0201 reason="total 313.99 USD"
2027-06-15T08:00:00Z INFO part=CASE-0501 value=max_gpu_length_mm old=338 new=358 file=data/parts.csv
```

## Decisions

1. **The order number before there is an order.** Oscar makes it from the cart: 100000 + the cart's number. So a blocked cart already has the number its order would get, and we ask Oscar's `OrderNumberGenerator` for it. A number in the log therefore does not prove that an order exists; only `result=ordered` does. If a guest signs in and has an older cart, the number changes to that cart's.
2. **`where=` and `parts=` are added to the ticket's example.** The ticket asks for "where it happened", but its example has no such field. Without the part numbers, "348 mm > 338 mm" does not say which card and which case.
3. **One line per problem; one `result=ok` line if there is none.** `blocked` means that the problem stops the order (R-01 to R-04, R-12, R-17), also when it is shown in the cart. `not_checked` is missing data (R-05). An empty cart writes nothing.
4. **An `ok` line has no compared numbers**, only the parts.
5. **The log never stops a customer.** If a line cannot be written, the error goes to the server's error output and the page works as before. It must not turn into R-17.
6. **A new part gets one line, `part=... result=created`**, not one per value: it has no old values.
7. **No personal data.** Lines contain only the fields above. The import writes the file's path inside the project, or only its name if it is elsewhere, because a full path can contain a person's name.

## Steps

1. **`demoparts/compat/__init__.py`**: `Problem` gets `reason`, the compared numbers in short, written by the check that compared them. `Part` gets an optional `sku`, which the module only passes back. The rules and the customers' texts stay as they are. `docs/fsd.md`, "What the module answers": one more point for the reason.
   *Proves,* `tests/test_compat.py`: `test_r00_every_problem_has_a_reason` (exact reasons for R-01 to R-05 and R-12).

2. **`demoparts/shop_log.py`** (new) and **`demoparts/settings.py`**: `LOGGING` with a file handler for `logs/shop.log`, its own logger and UTC time. The module has one function per kind of line. It puts quotes around text and escapes line breaks, so one event is always one line. `settings.py` creates `logs/`; `.gitignore` gets `logs/`.
   **`demoparts/tests/base.py`**: `ShopTestCase` sends the log to a temporary folder, as it does with the search index, and gets a helper that reads the lines.

3. **`demoparts/apps/basket/fit.py`, `basket/views.py`, `checkout/session.py`**: `to_part` passes the SKU. The cart page and `check_basket_is_valid` write the answer they got, outside `never_breaks`. The build page writes nothing.
   *Proves,* `tests/test_cart.py` and `tests/test_checkout.py`:
   - `test_r00_cart_logs_each_problem`, `test_r00_cart_logs_ok`, `test_r00_empty_cart_logs_nothing`
   - `test_r00_missing_data_is_logged_as_not_checked`, `test_r00_broken_check_is_logged`
   - `test_r00_cart_works_when_the_log_cannot_be_written`
   - `test_r00_blocked_place_order_is_logged_as_guest`, `..._signed_in`

4. **`demoparts/apps/checkout/apps.py`**: a receiver for Oscar's `order_placed` signal. It writes the line only after the database has saved the order.
   *Proves,* `tests/test_checkout.py`:
   - `test_r00_order_is_logged_as_guest`, `..._signed_in`: one line, with the same number as the fit lines and the order
   - `test_r00_log_has_no_personal_data_as_guest`, `..._signed_in`: the name, email and address from the checkout are not in the file

5. **`demoparts/management/commands/import_parts.py`**: reads the old kind, title, attributes and price before it changes them, and collects the differences. The lines are written after the transaction, so a failed import leaves none, and before the search index is updated.
   *Proves,* `tests/test_import.py`:
   - `test_r00_import_logs_changed_values`: a length, a price and a cleared value
   - `test_r00_import_logs_a_value_changed_by_staff`, `test_r00_import_without_changes_logs_nothing`, `test_r00_new_part_is_logged_once`
   - `test_r00_failed_import_logs_nothing`

6. **`CLAUDE.md`**: where the log is written, that new lines go through `shop_log.py`, and that no personal data goes in.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`; the tests must leave the real `logs/shop.log` alone. Then in the running shop, on a copy of the database: GPU-0401 + CASE-0501 in the cart and at the checkout, one order as a guest and one signed in, and an import of a changed copy of `parts.csv`. I read the log after each one.

## Not in this ticket
- **The build page.** The ticket names only the cart and the checkout, so a complaint about a build that never reached the cart cannot be answered.
- **Values that staff change on the staff pages.** The fit lines still show the numbers that were compared at that moment.
- **Deleting old lines.** The file grows with every cart view until somebody clears it.
- **Showing the number to the customer** before the order. Support searches by time and by the parts the customer names.
