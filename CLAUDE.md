# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

DemoParts is a PC-parts shop on Django 5.2 and django-oscar 4.2, using SQLite and a file-based Whoosh search index.

## Commands

Use the virtualenv in `.venv` (Python 3.12): `source .venv/bin/activate`, or call `.venv/bin/python` directly.

```sh
# Set up from scratch (db.sqlite3, media/ and whoosh_index/ are gitignored)
pip install -r requirements.txt
python manage.py migrate
python manage.py oscar_populate_countries --initial-only   # checkout needs countries
python manage.py import_parts                              # loads data/parts.csv and updates the search index; accepts another path

python manage.py runserver
python manage.py check

# Tests (Django's test runner is the only one installed)
python manage.py test
python manage.py test demoparts.tests.test_cart.CartFitTests.test_r09_old_notice_is_gone

# The 20 questions to the real model: needs DEMOPARTS_ANTHROPIC_API_KEY and costs real money
python manage.py ask_questions             # once after each change of the assistant; --times 3 before we open

# A new worktree (claude --worktree <name>) has no .venv: make it there, then start Claude again
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt -r tools/requirements.txt
```

No linter is configured.

## Team rules

- **Plan first**: before changing code for a ticket, show the plan and wait for a yes, so that we can correct the direction before the code exists.
- **Guest and signed in**: test every "Place order" case both as a guest and as a signed-in customer, because R-11 asks for both and they reach that button by different paths.

## Architecture

Almost all behaviour comes from Oscar; `demoparts/` is a thin layer of settings, template overrides, one import command, a search backend, the fit module (`compat`), the build page (`build`), the assistant (`assistant`), the views of the reviews (`reviews`) and two forked Oscar apps (`basket`, `checkout`). Our only own tables are the two of the assistant, `DailyUse` and `Switch`. When behaviour isn't in this repo, look in `.venv/lib/python3.12/site-packages/oscar/`.

- **Rule**: never edit the Oscar package in `.venv`. Our code goes into `demoparts/`.
- **Forked apps**: `demoparts/apps/basket/` was made with `python manage.py oscar_fork_app basket demoparts/apps` and replaces Oscar's basket app in `INSTALLED_APPS`. Its classes override Oscar's classes of the same name; everything else is still Oscar's. Its migrations are copies of Oscar's, so after an Oscar upgrade copy any new basket migrations into it. `demoparts/apps/checkout/` was made the same way and has no migrations.
- **Fit checks**: the rules live only in `demoparts/compat/`, which imports nothing from the shop. The cart, the checkout and the build page all ask it through `demoparts/apps/basket/fit.py`; a new attribute to compare must be added to `FIT_ATTRIBUTES` there. When the module breaks, `fit.py` logs the error and answers with one R-17 problem that stops the order, so never call `check_build` past it. The checkout stops an order in `check_basket_is_valid` (`demoparts/apps/checkout/session.py`), not in `get_pre_conditions`, which "Place order" goes past. Run the tests after every Oscar upgrade: if Oscar renames that method, the check stops silently. See `docs/decisions/0001-where-the-fit-check-runs.md`.
- **Build page**: `demoparts/build/views.py`, at `/build-your-pc/`. It is our own page, not an Oscar fork. The build lives only in the address (`?processor=CPU-0101&case=CASE-0502`): every choice is a link and the server draws the page again, so the rules need no copy in JavaScript. Each fit text is in the HTML twice, above the drawing (phone) and in it (laptop), and `build.css` hides one of them; only the R-17 text is above the drawing at every width. "Put the build in the cart" posts to `PutBuildView` in `demoparts/apps/basket/views.py`; it and the page find the parts through `demoparts/build/parts.py`.
- **Assistant**: `demoparts/assistant/`, the page "Help me choose" at `/help-me-choose/`. See `docs/decisions/0002-where-the-assistant-lives.md`.
  - Only `model.py` imports `anthropic`; the model, its prices and its settings stand at its top.
  - What the model may ask the shop is in `questions.py`. That code never gets the page request, so nothing about a customer can be sent (R-25).
  - `builds.py` checks every build that the model suggests and finds the cheapest PC (R-20, R-21). A build that passes ends the message, so the model adds only its one sentence. After three failed tries for one message, the customer reads that we found no build. A build in the conversation keeps the prices it was shown with.
  - `answers.py` checks every answer of the model, and its sentence under a build: only correct dollar amounts (R-22), and no full PC in plain words that the shop did not check (R-20). It also finds the links on part names (R-24). A wrong answer becomes the R-22 text, without another try. The shop's own texts do not go through this check.
  - The texts of the fit module and "No reviews yet." reach the customer word for word: `conversation.py` adds them under an answer that leaves them out. Reviews go to the model without the reviewer's name and email (R-25).
  - The button and the link under each build (R-23) need no model: the button posts to `PutBuildView`, which uses today's prices, and the link is an address of the build page. Keep them outside every check whether the assistant is open (R-26).
  - A conversation waits in the `assistant` cache, never in the database. The view is not one transaction, so that SQLite is not locked while the model thinks.
  - `model.py` is the AI model; `models.py` holds the database tables.
  - Limit and switch (R-26) are in `limits.py`. Every request to the model needs `reserve()` before it and `settle()` after it. The switch starts as "off"; staff change it at `/dashboard/assistant/`. The shop menu reads it, so every page with that menu needs the migrations. In tests, call `limits.turn(True)` first.
  - The key comes from the environment variable `DEMOPARTS_ANTHROPIC_API_KEY` (Django does not read `.env`). Without it the page says "not available". Tests use a false `ask_model` or a false network, never the real service.
  - The 20 questions measure the goal of version 1.1: at least 18 right, and no build that does not fit, total over the limit, wrong price or promised discount. The list, agreed by the product owner, is in `twenty_questions.py`. `ask_questions` asks them in a copy of the shop in memory, so the shop's $1.00 per day and its switch stay untouched. Run it after a change of the model, its settings, `INSTRUCTIONS` or the questions to the shop. If a test says that the known answers are no longer true after a change of `data/parts.csv`, ask the product owner for a new answer.
- **Reviews**: `demoparts/reviews/`. A review waits until staff approve it (R-29). `OSCAR_MODERATE_REVIEWS` alone is not enough: Oscar's page of one review and its votes do not look at the status, so our views do. It is not a fork, because Oscar looks for these views through its catalogue app; `ReviewsConfig` puts them in, and the models and migrations stay Oscar's. Show reviews only through `ProductReview.objects.approved()`. `demoparts/migrations/` has no tables: its one migration put the reviews from before R-29 back to waiting. After it, run `python manage.py update_index`, because the index keeps the stars.
- **Settings**: `settings.py` star-imports `oscar.defaults` at the top, and the `OSCAR_*` values at the bottom override it. Many effective settings (e.g. `HAYSTACK_SIGNAL_PROCESSOR`) are therefore only visible in Oscar's `defaults.py`.
- **Templates**: files under `demoparts/templates/oscar/` shadow Oscar's templates of the same path, because `demoparts` comes before the Oscar apps in `INSTALLED_APPS`. They extend the template they shadow (`{% extends "oscar/base.html" %}` inside `oscar/base.html`) and override single blocks rather than copying the whole file. Templates for forked apps go here too: the forked app comes after `oscar.config.Shop` in `INSTALLED_APPS`, so Oscar's version would win over a template inside it.
- **Models**: get Oscar models through `oscar.core.loading.get_model`, not direct imports, as `import_parts` does.

### Catalogue import

`data/parts.csv` is the source of the catalogue. `import_parts` matches products by SKU (stored as `Product.upc` and `StockRecord.partner_sku`), so it can be re-run:

- Titles, attributes and prices are overwritten from the CSV, so edits to them in the dashboard are lost. Stock is set only on creation, to preserve sales.
- Parts removed from the CSV are not deleted from the shop.
- Product classes (the kinds) are found by `slug`, never by name, because the fit module knows them by slug. A name that staff changed stays after an import.
- Menu categories are found by `code` (the same word as the kind's slug, not on the staff form), so the name staff gave them stays too. The import only warns about a second category that an older import made; it never deletes one.
- The `CATEGORIES` dict maps each CSV category to an Oscar product class, shop category and attributes. A new category, or a technical column newly used by a category, must be added there; a new technical column must also go in `TECHNICAL_COLUMNS`. The command raises an error on unknown categories and on values in unmapped technical columns.
- The whole import is one database transaction, but index writes are not rolled back with it. Run `rebuild_index --noinput` after a failed import.

### Search index

Catalogue and category pages are served from the Whoosh index, not directly from the database, so a stale index shows up as missing products or wrong listings.

- Haystack reindexes a product when the `Product` itself is saved. Saving only a `StockRecord` or `ProductCategory` does not update the index.
- `import_parts` saves each product before its category and stock record, so the automatic reindexing sees incomplete data. The command therefore runs `update_index` once the import transaction has committed; keep that step last.
- `search_backend.py` replaces Haystack's Whoosh paging, which repeats and drops products when the last page is short. Keep `PagedWhooshEngine` as the engine.
- Search facets are deliberately disabled (`OSCAR_SEARCH_FACETS`) because Whoosh splits their values into word stems.
- Tests get a separate database but use the same `whoosh_index/` as development. Tests that save products must extend `ShopTestCase` (`demoparts/tests/base.py`), which moves the index to a temporary folder. Overriding `HAYSTACK_CONNECTIONS` alone does not work: Haystack reads it once, at start.
