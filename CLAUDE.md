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

# Tests (none exist yet; Django's test runner is the only one installed)
python manage.py test
python manage.py test demoparts.tests.SomeTestCase.test_method
```

No linter is configured.

## Architecture

Almost all behaviour comes from Oscar; `demoparts/` is a thin layer of settings, template overrides, one import command, a search backend and one forked Oscar app (`basket`). The project defines no models of its own. When behaviour isn't in this repo, look in `.venv/lib/python3.12/site-packages/oscar/`.

- **Rule**: never edit the Oscar package in `.venv`. Our code goes into `demoparts/`.
- **Forked apps**: `demoparts/apps/basket/` was made with `python manage.py oscar_fork_app basket demoparts/apps` and replaces Oscar's basket app in `INSTALLED_APPS`. Its classes override Oscar's classes of the same name; everything else is still Oscar's. Its migrations are copies of Oscar's, so after an Oscar upgrade copy any new basket migrations into it.
- **Settings**: `settings.py` star-imports `oscar.defaults` at the top, and the `OSCAR_*` values at the bottom override it. Many effective settings (e.g. `HAYSTACK_SIGNAL_PROCESSOR`) are therefore only visible in Oscar's `defaults.py`.
- **Templates**: files under `demoparts/templates/oscar/` shadow Oscar's templates of the same path, because `demoparts` comes before the Oscar apps in `INSTALLED_APPS`. They extend the template they shadow (`{% extends "oscar/base.html" %}` inside `oscar/base.html`) and override single blocks rather than copying the whole file. Templates for forked apps go here too: the forked app comes after `oscar.config.Shop` in `INSTALLED_APPS`, so Oscar's version would win over a template inside it.
- **Models**: get Oscar models through `oscar.core.loading.get_model`, not direct imports, as `import_parts` does.

### Catalogue import

`data/parts.csv` is the source of the catalogue. `import_parts` matches products by SKU (stored as `Product.upc` and `StockRecord.partner_sku`), so it can be re-run:

- Titles, attributes and prices are overwritten from the CSV, so edits to them in the dashboard are lost. Stock is set only on creation, to preserve sales.
- Parts removed from the CSV are not deleted from the shop.
- The `CATEGORIES` dict maps each CSV category to an Oscar product class, shop category and attributes. A new category, or a technical column newly used by a category, must be added there; a new technical column must also go in `TECHNICAL_COLUMNS`. The command raises an error on unknown categories and on values in unmapped technical columns.
- The whole import is one database transaction, but index writes are not rolled back with it. Run `rebuild_index --noinput` after a failed import.

### Search index

Catalogue and category pages are served from the Whoosh index, not directly from the database, so a stale index shows up as missing products or wrong listings.

- Haystack reindexes a product when the `Product` itself is saved. Saving only a `StockRecord` or `ProductCategory` does not update the index.
- `import_parts` saves each product before its category and stock record, so the automatic reindexing sees incomplete data. The command therefore runs `update_index` once the import transaction has committed; keep that step last.
- `search_backend.py` replaces Haystack's Whoosh paging, which repeats and drops products when the last page is short. Keep `PagedWhooshEngine` as the engine.
- Search facets are deliberately disabled (`OSCAR_SEARCH_FACETS`) because Whoosh splits their values into word stems.
- Tests get a separate database but use the same `whoosh_index/` as development. Tests that save products need to override `HAYSTACK_CONNECTIONS` with a temporary path.
