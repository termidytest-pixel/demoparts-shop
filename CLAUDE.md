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

# Ticket and rule in every commit since main; --title "..." checks a pull request title too
python tools/check_rule_numbers.py

# Is a running shop good or bad? The five signs of docs/release.md; places two test orders
python tools/smoke_check.py https://...

# The 20 questions to the real model: needs DEMOPARTS_ANTHROPIC_API_KEY and costs real money
python manage.py ask_questions             # once after each change of the assistant; --times 3 before we open

# A new worktree (claude --worktree <name>) has no .venv: make it there, then start Claude again
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt -r tools/requirements.txt
```

```sh
# Hooks: turn on the commit check once per clone, then try every hook with a bad and a good action
.venv/bin/pip install -r tools/requirements.txt
git config core.hooksPath .githooks
.venv/bin/python .claude/hooks/try_hooks.py        # or one of them: try_hooks.py key
```

## Hooks

The scripts are in `.claude/hooks/`, started by `.claude/settings.json` and `.githooks/pre-commit`.

- **After an edit** of a Python file, ruff and mypy check that file (settings in `pyproject.toml`). Correct what your edit caused. The type errors about `Product` in `demoparts/build/parts.py` are old false alarms: mypy does not understand `get_model`.
- **Stopped at the edit and at the commit**: a change in `.venv`, and a change to a `test_*` function that is already on `main`. Add a new test instead. When a rule itself changes, the architect changes the test and commits with `TESTS_MAY_CHANGE=1`.
- **Stopped at the commit**: a key in an added line. Read keys from the environment. The sandbox keeps `.env` closed, so Claude's commits are checked for the shapes of keys but not compared with our real ones; a person's commits are. After a change to this check, a person runs `try_hooks.py` in the terminal: in the sandbox its `.env` checks print `skip`.
- Never go around a hook. If one is wrong, say so and stop.

## Team rules

- **Plan first**: before changing code for a ticket, show the plan and wait for a yes, so that we can correct the direction before the code exists. Exception: `/write-ticket`, where the start of the command is the yes.
- **Guest and signed in**: test every "Place order" case both as a guest and as a signed-in customer, because R-11 asks for both and they reach that button by different paths.

## What Claude may do

- **Without asking**: run the tests and `manage.py check`, and read git (`status`, `log`, `diff`, `show`).
- **After a question**: `git push`, installing packages, and `migrate` or `makemigrations`.
- **Never**: read or change `.env` or another file with keys, also not through a script, or force a push. `.claude/settings.json` enforces these lists and its sandbox stops the scripts; if it blocks something, tell the user instead of looking for a way around.

## Pull requests

Two jobs in `.github/workflows/` start on every pull request to `main`. When the repository is public, their logs are too.

- **Checks**: `tools/check_rule_numbers.py` and all tests. A rule counts only if it has its own heading in `docs/fsd.md` (`**R-01 (`); keep that form.
- **Review**: Claude reads the change by `REVIEW.md` from `main`, if it is there, and comments. It has no Bash and cannot write to the code. Pull requests from forks get no review, because GitHub gives them no secrets.
- `.claude/settings.json` also reaches the Review job, which runs on a computer without our sandbox. The job turns the sandbox off with `--settings` in `claude_args`; after a change to `settings.json`, check that Review still starts.

## Tickets from GitHub

The label `claude` on an issue starts `.github/workflows/ticket.yml`: Claude writes the plan, the tests and the code, and the workflow opens a draft pull request. A person reviews and merges, always.

- **Instruction**: `.claude/skills/write-ticket/SKILL.md`. The same on your machine: `/write-ticket SHOP-45`, or with a file that has the ticket. It only changes files.
- **Issue**: the title starts with the ticket and the rule (`SHOP-41 R-00: ...`), the rule is in `docs/fsd.md` on `main`, and somebody who works on the repository wrote the issue. Otherwise a comment says why nothing started.
- **Three jobs**: only the last one can write to the repository, and Claude does not run in it. Keep it so: Claude's job has our API key and runs commands.
- **Checks and Review** of such a pull request wait until a person presses "Approve workflows to run", because GitHub's own token opened it.
- Here the sandbox of `.claude/settings.json` stays on, unlike in Review. After a change to that file, check that this workflow still starts too.

## Release

Two copies on one server at AWS, released by GitHub Actions: `staging.yml` puts every commit of `main` on staging, `public-shop.yml` is started by a person and waits for a yes, `go-back.yml` rolls back or switches off. `docs/release.md` says what a bad release is, who rolls back and how; `docs/release-notes.md` is for customers.

- `build.sh` makes the database, the index and the static files from nothing in every build, and deletes the old ones first. It refuses to run without `DEMOPARTS_HOST`, which only the server sets; do not go around that.
- Each version has its own folder with its own database, so accounts, carts and orders do not move to the next version. The server asks `/accounts/login/` before it puts a version live, because that page is light.
- `tools/run_on_server.sh` starts one of three fixed commands on the server. The logs are public: print no account number, role or server address there. `public-shop.yml` runs only by hand; never give it a `push`.

## Architecture

Almost all behaviour comes from Oscar; `demoparts/` is a thin layer of settings, template overrides, one import command, a search backend, the fit module (`compat`), the build page (`build`), the assistant (`assistant`), the views of the reviews (`reviews`), saved builds (`saved_builds`), the discount for a full set (`discount`) and two forked Oscar apps (`basket`, `checkout`). Our only own tables are the two of the assistant, `DailyUse` and `Switch`, and those of `demoparts/saved_builds/`. When behaviour isn't in this repo, look in `.venv/lib/python3.12/site-packages/oscar/`.

- **Rule**: never edit the Oscar package in `.venv`. Our code goes into `demoparts/`.
- **Forked apps**: `demoparts/apps/basket/` was made with `python manage.py oscar_fork_app basket demoparts/apps` and replaces Oscar's basket app in `INSTALLED_APPS`. Its classes override Oscar's classes of the same name; everything else is still Oscar's. Its migrations are copies of Oscar's, so after an Oscar upgrade copy any new basket migrations into it. `demoparts/apps/checkout/` was made the same way and has no migrations.
- **Fit checks**: the rules live only in `demoparts/compat/`, which imports nothing from the shop. The cart, the checkout and the build page all ask it through `demoparts/apps/basket/fit.py`; a new attribute to compare must be added to `FIT_ATTRIBUTES` there. When the module breaks, `fit.py` logs the error, tells the developers and answers with one R-17 problem that stops the order, so never call `check_build` past it. Find that problem with `is_broken()`: its `reason` has the cause, so it is different each time. The checkout stops an order in `check_basket_is_valid` (`demoparts/apps/checkout/session.py`), not in `get_pre_conditions`, which "Place order" goes past. Run the tests after every Oscar upgrade: if Oscar renames that method, the check stops silently. See `docs/decisions/0001-where-the-fit-check-runs.md`.
- **Build page**: `demoparts/build/views.py`, at `/build-your-pc/`. It is our own page, not an Oscar fork. The build lives only in the address (`?processor=CPU-0101&case=CASE-0502`): every choice is a link and the server draws the page again, so the rules need no copy in JavaScript. Each fit text is in the HTML twice, above the drawing (phone) and in it (laptop), and `build.css` hides one of them; only the R-17 text is above the drawing at every width. "Put the build in the cart" posts to `PutBuildView` in `demoparts/apps/basket/views.py`; it and the page find the parts through `demoparts/build/parts.py`.
- **Assistant**: `demoparts/assistant/`, the page "Help me choose" at `/help-me-choose/`. See `docs/decisions/0002-where-the-assistant-lives.md`.
  - Only `model.py` imports `anthropic`; the model, its prices and its settings stand at its top.
  - What the model may ask the shop is in `questions.py`. That code never gets the page request, so nothing about a customer can be sent (R-25).
  - `builds.py` checks every build that the model suggests and finds the cheapest PC (R-20, R-21). A build that passes ends the message, so the model adds only its one sentence. After three failed tries for one message, the customer reads that we found no build. A build in the conversation keeps the prices it was shown with. `get_lower_prices` counts its lower price (R-33) from those prices, each time the page opens; the model never gets it.
  - `answers.py` checks every answer of the model, and its sentence under a build: only correct dollar amounts (R-22), and no full PC in plain words that the shop did not check (R-20). It also finds the links on part names (R-24). A wrong answer becomes the R-22 text, without another try. The shop's own texts do not go through this check.
  - The texts of the fit module and "No reviews yet." reach the customer word for word: `conversation.py` adds them under an answer that leaves them out. Reviews go to the model without the reviewer's name and email (R-25).
  - The button and the link under each build (R-23) need no model: the button posts to `PutBuildView`, which uses today's prices, and the link is an address of the build page. Keep them outside every check whether the assistant is open (R-26).
  - A conversation waits in the `assistant` cache, never in the database. The view is not one transaction, so that SQLite is not locked while the model thinks.
  - `model.py` is the AI model; `models.py` holds the database tables.
  - Limit and switch (R-26) are in `limits.py`. Every request to the model needs `reserve()` before it and `settle()` after it. The switch starts as "off"; staff change it at `/dashboard/assistant/`. The shop menu reads it, so every page with that menu needs the migrations. In tests, call `limits.turn(True)` first.
  - The key comes from the environment variable `DEMOPARTS_ANTHROPIC_API_KEY` (Django does not read `.env`). Without it the page says "not available". Tests use a false `ask_model` or a false network, never the real service.
  - The 20 questions measure the goal of version 1.1: at least 18 right, and no build that does not fit, total over the limit, wrong price or promised discount. The list, agreed by the product owner, is in `twenty_questions.py`. `ask_questions` asks them in a copy of the shop in memory, so the shop's $1.00 per day and its switch stay untouched. Run it after a change of the model, its settings, `INSTRUCTIONS` or the questions to the shop. If a test says that the known answers are no longer true after a change of `data/parts.csv`, ask the product owner for a new answer.
- **Reviews**: `demoparts/reviews/`. A review waits until staff approve it (R-29). `OSCAR_MODERATE_REVIEWS` alone is not enough: Oscar's page of one review and its votes do not look at the status, so our views do. It is not a fork, because Oscar looks for these views through its catalogue app; `ReviewsConfig` puts them in, and the models and migrations stay Oscar's. Show reviews only through `ProductReview.objects.approved()`. `demoparts/migrations/` has no tables: its one migration put the reviews from before R-29 back to waiting. After it, run `python manage.py update_index`, because the index keeps the stars.
- **Shop log**: `logs/shop.log` (not in git) is for support: one line for each fit answer in the cart and at the checkout, each order, and each value that `import_parts` changes. Write to it only through `demoparts/shop_log.py`, and never put names, emails or addresses in. The order number is there before the order: it comes from the cart, and only `result=ordered` means that the order exists. The short `reason` of a problem comes from the check in `demoparts/compat/`. `parts` are the parts in conflict and `cart` is the whole cart. A broken check (R-17) is an ERROR line with the cause. The checkout asks about 8 times for one order, so it writes an answer again only when the answer or the cart changed (the last one is in the session).
- **Alert**: when the check breaks, `demoparts/alerts.py` sends one email to `DEVELOPERS_EMAIL`, then none for an hour; the first break after that sends the next. The time of the last email is in `logs/fit_alert_sent` (delete it to end the silence). There is no mail server yet: in development emails are printed in the terminal, and on the server they are thrown away, so there the alert reaches nobody.
- **Settings**: `settings.py` star-imports `oscar.defaults` at the top, and the `OSCAR_*` values at the bottom override it. Many effective settings (e.g. `OSCAR_PRODUCTS_PER_PAGE`) are therefore only visible in Oscar's `defaults.py`.
- **On the server**: it sets `DEMOPARTS_HOST`, and that turns `DEBUG` off and switches on the block at the end of `settings.py` (host, secure cookies, WhiteNoise, no emails, errors in the log). Everywhere else `DEBUG` is on.
- **Secret key**: it comes from `DJANGO_SECRET_KEY` in the environment, through `demoparts/secret_key.py`; Django does not open `.env` itself. Without it, every start gets a new random key while `DEBUG` is on (tests, Checks and Claude's sandbox work, but a restart of `runserver` signs everybody out), and with `DEBUG` off Django does not start. The server has a key for each of the two copies.
- **Saved builds**: `demoparts/saved_builds/`, at `/accounts/saved-builds/`, routed in `urls.py` before Oscar (R-30). A saved build keeps the part numbers and names but no prices: totals always come from today's `get_parts()` and `get_total()`. Opening one leads to the address of the build page. The database allows each name once per owner, in any letter case. When a name is taken, the name goes into the address (`taken`) and `partials/saved_builds.html` asks about "Replace", so `build/views.py` knows nothing about saving. "Rename" in the list works the same way: the build's number goes into the address (`rename`), and only that build gets a field.
- **Discount**: `demoparts/discount/` (R-31). The 5% is counted only in `full_set.py`, for the build page, the list of saved builds, "Help me choose" and the cart. In the cart and the order it is an Oscar offer, which migration `0002` creates and staff can switch off with "Suspend offer". The offer names the proxy classes in `discount/models.py` by their path, so do not move or rename them without a migration. They add no tables, and have our own app label because Django would otherwise write their migration into the Oscar package.
- **`stock_record.html`**: `demoparts/templates/oscar/catalogue/partials/stock_record.html` is a whole copy of Oscar 4.2's template plus the line "Only 1 left" (R-32), because Oscar's has no blocks. Compare it with Oscar's after every Oscar upgrade. Oscar uses it for all product lists and the product page; the build page has its own `partials/last_item.html`.
- **Templates**: files under `demoparts/templates/oscar/` shadow Oscar's templates of the same path, because `demoparts` comes before the Oscar apps in `INSTALLED_APPS`. They extend the template they shadow (`{% extends "oscar/base.html" %}` inside `oscar/base.html`) and override single blocks rather than copying the whole file. Templates for forked apps go here too: the forked app comes after `oscar.config.Shop` in `INSTALLED_APPS`, so Oscar's version would win over a template inside it.
- **Models**: get Oscar models through `oscar.core.loading.get_model`, not direct imports, as `import_parts` does.

### Catalogue import

`data/parts.csv` is the source of the catalogue. `import_parts` matches products by SKU (stored as `Product.upc` and `StockRecord.partner_sku`), so it can be re-run:

- Titles, attributes and prices are overwritten from the CSV, so edits to them in the dashboard are lost. Stock is set only on creation, to preserve sales.
- A list with a gap in a value that the fit checks compare (`COMPARED_VALUES` in `demoparts/compat/`) is refused before anything is saved, so the build on the server fails (R-05). `test_import.py` also imports the list that `build.sh` names; keep its `import_parts` line plain.
- Parts removed from the CSV are not deleted from the shop.
- Product classes (the kinds) are found by `slug`, never by name, because the fit module knows them by slug. A name that staff changed stays after an import.
- Menu categories are found by `code` (the same word as the kind's slug, not on the staff form), so the name staff gave them stays too. The import only warns about a second category that an older import made; it never deletes one.
- The `CATEGORIES` dict maps each CSV category to an Oscar product class, shop category and attributes. A new category, or a technical column newly used by a category, must be added there; a new technical column must also go in `TECHNICAL_COLUMNS`. The command raises an error on unknown categories and on values in unmapped technical columns.
- A column that is not in `KNOWN_COLUMNS` stops the import before it writes anything: add a new column there, and read it or say there why not.
- Lengths are stored in whole millimetres. The optional column `unit` (`mm` or `in`) is for the columns in `LENGTH_COLUMNS`; a file without it is in mm, and a length with an empty or other unit stops the import. The room in a case is rounded down and the length of a part up, so rounding never makes a part fit.
- The whole import is one database transaction, but index writes are not rolled back with it. Run `rebuild_index --noinput` after a failed import.

### Search index

Catalogue and category pages are served from the Whoosh index, not directly from the database, so a stale index shows up as missing products or wrong listings.

- The search page looks for words in one text per product, `demoparts/templates/oscar/search/indexes/product/item_text.txt` (R-28). After a change to that file, run `update_index`.
- Haystack reindexes a product when the `Product` itself is saved, and `CategorySignalProcessor` in `search_backend.py` reindexes the products of a `Category` that is saved. Saving only a `StockRecord` or `ProductCategory` does not update the index.
- `import_parts` saves each product before its category and stock record, so the automatic reindexing sees incomplete data. The command therefore runs `update_index` once the import transaction has committed; keep that step last.
- `search_backend.py` replaces Haystack's Whoosh paging, which repeats and drops products when the last page is short. Keep `PagedWhooshEngine` as the engine.
- Search facets are deliberately disabled (`OSCAR_SEARCH_FACETS`) because Whoosh splits their values into word stems.
- Tests get a separate database but use the same `whoosh_index/` as development. Tests that save products must extend `ShopTestCase` (`demoparts/tests/base.py`), which moves the index and the shop log to a temporary folder. Overriding `HAYSTACK_CONNECTIONS` alone does not work: Haystack reads it once, at start.
