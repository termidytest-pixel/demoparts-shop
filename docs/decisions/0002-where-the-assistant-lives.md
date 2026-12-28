# 0002: Where the assistant lives

**Status:** accepted by the architect on 2026-12-27. Facts about the Claude API were read that day in the official documentation (links at the end). Nothing was tried with a real key.

## The question
Where does the code of "Help me choose" (R-19 to R-26) live, what may the model do, and where do we keep the conversation, the daily cost, the switch and the key?

In all options the code is our own app, `demoparts/assistant`. It calls the shop; the shop never needs it. The Claude API remembers nothing between requests, so the shop must send the conversation again each time. The options differ in **where the conversation waits between two messages**.

## The options

| | Survives opening the page again | Saved on our side (R-25) | What is wrong with it |
|---|---|---|---|
| **A. Memory of the server** (Django's cache); the session holds only a random number | Yes | No: gone after one hour or a restart | Several server processes need one shared memory |
| **B. Django's session** | Yes | **Yes**: our sessions are rows in the database | Breaks R-25 |
| **C. The customer's page** (a hidden field) | No | No | "Try again by opening the page again" fails, and the customer can change what the shop said unless we sign it |

## The decision
**Option A.**

1. **One function calls the model:** `ask_model` in `demoparts/assistant/model.py`, the only file that imports the `anthropic` package. It gets the instructions, the messages, the list of questions and the seconds left. It returns our own answer: questions to the shop, words, or a failure, always with the cost. The model's name, its prices and its settings stand together in this file. To change the model we change them there and run the 20 questions.
2. **The model may ask four things:** find parts, check if parts fit, read the reviews of a part, suggest a build. **It can never** change a cart, a price, the stock or an order, or read a customer, a cart or an order: no such question exists, and the code that answers gets only part numbers and search words, never the page request. We use none of Anthropic's own tools, such as web search.
3. **The shop checks everything that comes back.** The API can force the form of a question, not its truth: a part number can still be invented. A review can contain an order to the model, so our safety is the checks of R-20 and R-22, not our instructions.
4. **We keep only words:** the customer's messages, the answers they saw and the builds. The model's questions and its hidden reasoning go back unchanged while one message is being answered, as the API requires, and are then dropped. So requests stay small, prices are always read again, and the conversation does not depend on one model.
5. **The daily cost is a row in our database**, one per UTC day, with the number of conversations. Before each request the shop reserves its highest possible cost in one step, so that two customers at once cannot pass the limit together. Afterwards it puts the real cost in its place. With no answer, the reservation stays. A request has at most 100,000 bytes and an answer at most 4,000 tokens: at most $0.012.
6. **This page is not one database transaction.** Our other pages are (`ATOMIC_REQUESTS`). Here an error would erase the cost, and SQLite would stay locked while the model thinks.
7. **The switch is a row in our database**, on its own page in Oscar's dashboard, for staff only. It is read before every message and for the menu link. It starts as "off".
8. **The key comes from the server's environment**, `DEMOPARTS_ANTHROPIC_API_KEY`, never from the code, the database or the staff pages. We do not use the usual name `ANTHROPIC_API_KEY`, so that a developer's own key is never spent by accident. No key: the "not available" text, and nothing is sent. Tests use a false `ask_model`.
9. **A second guard at Anthropic:** the key belongs to a workspace of its own with a limit of $31 per month. Anthropic has no daily limit there, so the $1.00 is ours to keep.
10. **30 seconds are for the whole message.** Each request gets only the seconds left. We turn off the package's automatic retries: it would repeat a late request twice, and we would not see the cost.

## Where the other rules live

| Rule | Where it will live |
|---|---|
| **R-19** The page | `demoparts/assistant/views.py`; template in `demoparts/templates/oscar/assistant/`; menu link in `partials/nav_primary.html` |
| **R-20, R-21** The build and the cheapest PC | `demoparts/assistant/builds.py`. Parts and prices from `demoparts/build/parts.py`; fit only through `demoparts/apps/basket/fit.py`, so a broken check gives R-17 here too |
| **R-22, R-24** Dollar amounts, links | `demoparts/assistant/answers.py`, after the model and before the customer |
| **R-23** Into the cart | The `PutBuildView` we have; "Change this build" is an address of the build page. Neither needs the model, so both work when it is off |
| **R-25** Reviews | Only approved ones, and only score, title and text. Name and email stand in other fields and are never read |

## What we pay for it
- Our first own tables, with migrations, and a new package to update.
- A restart ends all conversations. The build in the cart stays.
- Each waiting customer holds one server process for up to 30 seconds.
- The assistant stops up to $0.012 before the dollar is full, or earlier while requests are running.
- **Two mistakes get past the shop's checks:** the model misreads the customer's limit, or names a real price next to the wrong part. Only the 20 questions find them.
- Anthropic deletes what we send within 30 days, but keeps it up to 2 years if its safety systems flag it. Personal data that a customer types goes there too; the R-25 text warns them.

## When we look at it again
- The shop runs in more than one process: a shared memory first, or conversations get lost.
- We change the model, or Anthropic changes its prices: the prices in `model.py` are ours to update, or the daily cost is wrong.
- We want saved conversations, or the assistant should do something, not only suggest.

**Read on 2026-12-27**, all under `platform.claude.com/docs/en/`: `about-claude/pricing` (Haiku 5.5: $0.10 in and $0.50 out per million tokens, up to 100,000 tokens in), `agents-and-tools/tool-use/strict-tool-use`, `build-with-claude/thinking/reference/tool-use`, `build-with-claude/preserved-thinking`, `cli-sdks-libraries/sdks/python`, `api/rate-limits`, `manage-claude/workspaces`, `manage-claude/authentication`. How long data is kept: `privacy.claude.com`, article 7996866.
