# SHOP-62: "Help me choose" opens from the menu, and the assistant answers

## Context
The shop has no assistant today. After this ticket, "Help me choose" in the menu opens a page where customers write what they need and get an answer (R-19). They first read that an outside service sees the conversation (R-25). If the service fails, the page says so and links to "Build your PC" (R-26). The ticket and the FSD agree. Design: decision 0002, option A.

**Agreed with the plan:**
- **The assistant can already look up parts.** "Find parts", the first of the four questions, and the loop that answers it are built here. Without it the model would invent parts.
- **Wrong prices are possible until SHOP-66.** The model is told to use only our prices, but nothing checks its amounts yet. So the switch on the server (SHOP-63) should stay off until SHOP-66 is done.
- **Point 6 of the decision comes here, not in SHOP-63.** The page is not one database transaction. Otherwise SQLite could block other customers' orders while the model thinks.
- **What counts as a message:** the limit is 20 customer messages. One that gets the R-22 text counts, but it is not sent to the model again, because it could be refused each time. One that gets "not available" does not count, and its text is back in the field when the page is opened again.

## Steps

1. **`requirements.txt`, `demoparts/settings.py`**: `anthropic==2.25.0`, the key from `DEMOPARTS_ANTHROPIC_API_KEY`, and a separate memory cache that keeps a conversation for one hour.

2. **`demoparts/assistant/model.py`** (new, with `__init__.py`): `ask_model`, the only code that uses the `anthropic` package.
   - It holds the model name (`claude-haiku-5-5`), prices and settings: at most 4,000 tokens, low effort for speed, and no automatic retries.
   - It returns questions to the shop, words, or one of two failures ("not available" or "not a correct answer"), always with the cost. Nothing stores the cost yet.
   - The package's own timeout limits each wait for data, not the whole request. So the request runs in a thread, and we stop waiting when the seconds are used up.
   - Errors are logged without the conversation.

   *Proves*, in `tests/test_assistant.py` (new), with a false network:
   - `test_r26_error_late_answer_or_no_key_is_not_available`: with no key, nothing is sent
   - `test_r22_refused_cut_off_or_unreadable_answer`
   - `test_r25_log_has_no_conversation`
   - `test_model_answer_has_its_cost`, `test_model_asks_the_shop`

3. **`demoparts/assistant/conversation.py`** and **`questions.py`** (new): the conversation in the cache, the instructions and the loop; "find parts" stands in a file of its own.
   - The session holds only a random number.
   - "Find parts" gets a kind and search words, never the page request. It returns part number, name, kind, technical data, price, and "In stock" or "Sold out".
   - All requests for one message share the 30 seconds. Afterwards only the words are kept.
   - The instructions tell the model that its earlier lookups were removed. Added after the first real conversation: in message 2 the model wrote that it "should have checked" its first answer, although it had.

   *Proves*, with a false `ask_model`:
   - `test_r25_nothing_about_the_customer_is_sent_as_guest`, `..._signed_in`: with a full cart; signed in is the FSD example
   - `test_r25_conversation_is_not_in_the_database`
   - `test_r25_find_parts_sends_only_part_data`: stock without a number
   - `test_r26_thirty_seconds_are_for_the_whole_message`
   - `test_find_parts_searches_all_kinds`, `test_question_that_the_shop_cannot_read`, `test_model_knows_that_earlier_lookups_are_removed` (added during the work)

4. **`demoparts/assistant/views.py`** (new), **`demoparts/urls.py`**, **`templates/oscar/assistant/`** and **`static/demoparts/assistant.css`** (new): the page at `/help-me-choose/`.
   - It uses the colours and fonts of `build.css`.
   - Each message ends in a redirect, so a reload does not send it twice.
   - A second message sent while the first is being answered is not sent to the model. It waits in the field.
   - Answers are shown as plain text, never as HTML.

   *Proves:*
   - `test_r19_page_texts`: the title, the text above the field and the R-25 text
   - `test_r19_message_gets_an_answer`, `test_r19_model_gets_the_earlier_messages`
   - `test_r19_empty_message_is_not_sent` (added during the work)
   - `test_r19_message_of_500_characters_and_501`: 501 is not sent, and the text stays in the field
   - `test_r19_message_20_gets_an_answer_then_the_field_is_closed`: the FSD example
   - `test_r19_start_again_clears_the_conversation`, `test_r19_start_again_during_an_answer`
   - `test_r19_second_message_waits_for_the_first`
   - `test_r19_answer_is_never_html`
   - `test_r22_conversation_goes_on_after_the_text`
   - `test_r26_not_available_replaces_the_field`, `test_r26_page_without_a_key`
   - `test_page_is_not_one_transaction`

5. **`templates/oscar/partials/nav_primary.html`**: the menu link after "Build your PC".
   *Proves:* `test_r19_menu_link_opens_the_page`, and `test_r14_help_me_choose` in `tests/test_demo_notice.py`.

6. **`CLAUDE.md`**: a short note on the assistant, its key and the false model in tests.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the page in the running shop at 1280 and 390 pixels, next to the build page, with no key and with a false model.

The tests never call the real service. One real conversation needs a key that the product owner sets.

"Place order" does not change, so there are no new cases for it. The existing ones run with the full suite.

## Not in this ticket
- **The daily limit, the switch, and keeping the cost and number of conversations** (R-26, R-25; SHOP-63). That includes the limit of 100,000 bytes per request. Until then the menu link always shows, also without a key.
- **Builds and the cheapest PC** (R-20, R-21; SHOP-64), and **the build in the cart** (R-23; SHOP-65).
- **Fit answers, reviews, links to parts and the check of dollar amounts** (R-24, R-22; SHOP-66).
