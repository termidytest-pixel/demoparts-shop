# SHOP-63: The assistant stops at $1.00 a day, and staff can switch it off

## Context
Today the assistant has no daily limit, and only removing its key turns it off. After this ticket, it stops before a request could take the day over $1.00, and staff can switch it on and off on their own page (R-26). We keep only the daily cost, the number of conversations and the errors (R-25). The ticket and the FSD agree. Design: decision 0002, points 5, 6 and 7.

**Agreed with the plan:**
- **The menu link disappears only when the switch is off.** When the limit is reached or the service is late, the link stays and the page shows the "not available" text.
- **An answer that has already started is finished** when staff switch the assistant off. R-26 says "from the next message".
- **A message sent while the assistant is closed is not lost.** It is back in the field when the page opens again, as in SHOP-62.
- **Very long conversations:** a request has at most 100,000 bytes. Above that, the oldest messages are left out for the model; the customer still sees them. If one message alone is too big, nothing is sent and the R-22 text shows.
- **A small extra:** the staff page also shows today's cost and number of conversations.
- **Errors stay in the server log**, without the conversation. They get no table.

## Steps

1. **`demoparts/assistant/models.py`, `migrations/0001_initial.py`** (new), **`settings.py`**: the assistant becomes a Django app with our first two tables. (The plan also had an `apps.py`; Django does not need it.)
   - `DailyUse`: one row per UTC day, with the cost and the number of conversations. The cost is a whole number of billionths of a dollar, because SQLite rounds decimals.
   - `Switch`: one row. No row means "off", so it starts as off.

   *Proves*, in `tests/test_assistant.py`:
   - `test_r26_switch_starts_as_off`
   - `test_r25_only_cost_and_number_of_conversations_are_kept`

2. **`demoparts/assistant/limits.py`** (new), **`conversation.py`**, **`model.py`**: the limit.
   - Before each request, one database update reserves the highest cost ($0.012), only if the day stays at or under $1.00. Otherwise nothing is sent.
   - Afterwards the real cost replaces it, on the day of the reservation. With no answer, the reservation stays.
   - A conversation counts once, at its first message that can be sent.
   - `model.py` gets the 100,000-byte limit.

   *Proves:*
   - `test_r26_request_that_could_pass_the_limit_is_not_sent`: exactly $1.00 is allowed, a billionth more is not
   - `test_r26_limit_in_the_middle_of_a_message`
   - `test_r26_two_customers_at_once_cannot_pass_the_limit`: the second writes while the first waits
   - `test_r26_reserve_checks_the_limit_itself` (added during the work)
   - `test_r26_real_cost_replaces_the_reservation`, `test_r26_reservation_stays_without_an_answer`
   - `test_r26_new_day_starts_at_midnight_utc`: also for an answer that runs past midnight
   - `test_r25_conversation_is_counted_once`
   - `test_r26_long_conversation_loses_its_oldest_messages`, `test_r26_too_long_request_is_not_sent`
   - `test_r26_size_counts_what_the_model_sent` (added during the work)

3. **`demoparts/assistant/views.py`**, **`context_processors.py`** (new), **`settings.py`**, **`templates/oscar/partials/nav_primary.html`**: the page and the menu link. The page has a field only with a key, the switch on and money for one more request.

   *Proves:*
   - `test_r26_switch_off_replaces_the_field`, `test_r26_limit_reached_replaces_the_field`, `test_r26_late_answer_replaces_the_field`: the three cases of the FSD example, up to "the text shows"
   - `test_r26_switch_works_from_the_next_message`: the running answer still arrives, and the next message is not sent
   - `test_r26_message_waits_while_the_switch_is_off`
   - `test_r26_menu_link_is_gone_when_the_switch_is_off`
   - `test_r26_menu_link_stays_when_the_limit_is_reached`

4. **`demoparts/assistant/views.py`**, **`demoparts/urls.py`**, **`settings.py`**, **`templates/oscar/dashboard/assistant/switch.html`** (new): the staff page at `/dashboard/assistant/`, with a link in the staff menu. It is for staff only and changes the switch only with a button (POST).

   *Proves:*
   - `test_r26_staff_switch_it_on_and_off`
   - `test_r26_only_staff_can_use_the_switch`: a guest and a signed-in customer cannot
   - `test_r14_staff_pages` in `tests/test_demo_notice.py`, extended to this page

5. **Existing assistant tests**: they turn the switch on first, because it now starts as off.

6. **`CLAUDE.md`**: the two tables, the limit and the switch, and the difference between `model.py` (the AI model) and `models.py` (the tables).

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py migrate` and `python manage.py test`. Then, in the running shop with a false model: the three cases, the menu link and the staff page, at 1280 and 390 pixels.

No real request is sent. "Place order" does not change, so it gets no new cases; the existing guest and signed-in ones run with the full suite.

## After the merge
- **Run `migrate` in every copy of the shop.** The menu reads the switch, so every page with the shop menu fails without the new tables.
- **The assistant is off until staff switch it on.** Leave it off until SHOP-66, because nothing checks the prices in its answers yet.

## Not in this ticket
- **A build already shown can still go in the cart** (last sentence of R-26): the ticket for R-23, SHOP-65.
- **The monthly limit of $31 at Anthropic**: a person sets it there.
- **Checking the dollar amounts in answers** (R-22): SHOP-66.
