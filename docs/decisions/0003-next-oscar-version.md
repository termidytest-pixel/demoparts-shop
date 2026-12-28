# 0003: The next version of Oscar: repair now or wait

**Status:** accepted by the architect on 2026-12-27 (SHOP-110): we wait for the release of 4.3. The shop stands on django-oscar 4.2.1.

## The answer
**Nothing in our code breaks. There is nothing to repair, so we wait for the release of 4.3.**

## What we tried
Oscar's development version at commit `b2231ba8` (2026-12-24), 15 commits after 4.2.1. It still calls itself 4.2.2. It ran in a folder and an environment of its own, on a copy of our database and search index. All other packages had today's versions, so every difference comes from Oscar. We did the same on 4.2.1 and compared.

## What breaks for real
Nothing.

## What does not break

| Tried | 4.2.1 | `b2231ba8` |
|---|---|---|
| All 206 tests | pass | pass |
| `check`, `makemigrations --check` | clean | clean |
| `migrate` on the copy | nothing to do | 2 new migrations (`catalogue` 0033, 0034); still 31 products and 123 orders |
| Old search index without a rebuild, then after `import_parts` and `rebuild_index` | 31 different parts, the categories and 3 searches complete | the same |
| "Place order", as a guest and signed in: the good build, a second tab (R-11, R-12), a broken check (R-17) | ordered, stopped, stopped; right texts, log lines and alert | the same |
| HTML of 11 pages: home, catalogue, product, build page, cart, preview, confirmation and others | | identical |
| 14 staff pages, saving a product, changing an order's status | work | work |

Our fork of the checkout still holds: `check_basket_is_valid` is not renamed, and "Place order" still asks it. The basket has no new migrations to copy.

## What behaves differently
Both changes are improvements, and neither is in the 4.3 release notes.

| Upstream change | 4.2.1 | `b2231ba8` |
|---|---|---|
| **#4674** The confirmation email cannot be sent | The order **is saved**, but the customer reads "A problem occurred while placing this order" and keeps a full cart. A second click makes no second order | The customer gets the confirmation page and an empty cart. With only this change undone, the 4.2.1 behaviour is back |
| **#4658** A customer changes their email address | No password needed | The current password is needed |

The first row is a fault of the version we have, not of the new one. It cannot happen today: emails are only printed in the terminal. **If we connect a mail server before 4.3 is out, we need this repair first**; a small override in `demoparts/apps/checkout/` should do it (not tried).

## Why wait
- There is nothing to prepare: our code runs on both versions as it is.
- The version is not released and can still change. Installing it from source also needs Node and npm.

## When 4.3 is released
1. Repeat this trial with the released version: the commits after `b2231ba8` are not covered.
2. Back up the database, change `requirements.txt`, then run `migrate` and the tests.

**Not tried:** a real browser (pages were read with Django's test client, so no JavaScript), a real mail server, going back from the new version to 4.2.1, and the code on `main`.
