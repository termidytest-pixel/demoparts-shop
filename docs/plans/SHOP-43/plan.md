# SHOP-43: The shop gets a public address

> **Changed after this plan: the shop runs on AWS, not on Render.** The five signs, the two copies, the smoke check and the person's yes stay. `render.yaml` became three workflows, `RENDER` became `DEMOPARTS_HOST`, and nothing sleeps. What is true now stands in `docs/release.md`; below is the plan as it was.

## Context
Version 1.0 runs only on our machine. It goes to Render, free level, as two copies: **staging** updates itself from `main`, the **public** shop changes only by a person's hand. R-00 is right: no FSD rule asks for hosting, and `docs/fsd.md` does not change. SHOP-1 is Done.

Also decided: a bad first release is suspended, without asking; the region is Oregon; the developer and the tester have access to Render (roles, not names).

Decided by the product owner: no Postgres, the SQLite file with the catalogue is made in the build, two free services in one `render.yaml`, five signs of a bad release, and whoever sees one rolls back without asking.

## What Render's pages change in the plan

| Render says | So we |
|---|---|
| A build on the free level expires 7 days after it was made, unless it is live. Only a replaced build that still exists can be rolled back to | write down two ways back: **Rollback**, and if the button is not there, **Manual Deploy > Deploy a specific commit** with the last good commit |
| A push that changes `render.yaml` deploys the changed services. The pages do not say that "auto-deploy off" prevents this | set **Auto Sync** of the Blueprint to **No**. Otherwise a merge could change the public shop |
| A rollback switches auto-deploy off | say in `release.md`: after a rollback of staging, switch it on again |
| "After CI Checks Pass" does not deploy when a commit has no checks. Ours run on pull requests, not on `main` | use `autoDeployTrigger: commit` for staging |
| The health check wants 2xx or 3xx within 5 seconds; 60 seconds of failures restart the service, and a restart empties our database. Free has 0.1 CPU | check a light page, `/accounts/login/`, not the catalogue or the build page |
| Sleep after 15 minutes, about a minute to wake; 750 hours a month for both services together | let the smoke check wait for the first answer, and send no "keep awake" requests |
| No shell on the free level | have no staff user there. Nobody can open the staff pages, which suits a public demo |

The pages do not say outright that files from the build are there again after a sleep. We test this on staging before the public shop is announced.

## Steps

1. **`docs/release.md`** (new, first): 
   - The five signs, in your words. One is enough.
   - Who: whoever sees it rolls back, without asking. Then they run the smoke check again and write in the ticket what they saw.
   - The two ways back, click by click. A page that is only waking up is not a bad release: wait a minute.
   - How to release: staging has the commit, smoke check on staging is good, a person deploys **that same commit** ("Deploy a specific commit", never "latest"), smoke check on the public address.
   - What a visitor loses at every sleep, restart and deploy: account, cart, orders.
2. **`tools/smoke_check.py`** (new): `python tools/smoke_check.py https://...`. Standard library only. Exit 0 good, 1 bad with the sign and the page, 2 could not run, as in `tools/check_rule_numbers.py`. It uses the shop like a browser, with cookies and real forms:
   - *Every answer on the way:* the expected status, the R-14 text, not Django's debug page. This includes an address that does not exist, where the debug page would show.
   - *Good build:* "Total: $972.96" on the build page, into the cart, order placed up to the thank-you page, **as a guest and signed in** (it registers a throwaway `@example.com` account).
   - *Build that does not fit:* CPU-0101 + MB-0202 is sent back from "Proceed to checkout". With the checkout open on the good build, MB-0202 is added and "Place order" is sent back too, as a guest and signed in.
   - It leaves two test orders, which disappear at the next sleep.

   *Proves:* `demoparts/tests/test_smoke_check.py` (new), against a live test server: a healthy shop is good; each of the five signs, made on purpose, is bad; a slow first answer is not bad. The index isolation of `ShopTestCase` moves into a mixin in `tests/base.py` so that both can use it.
3. **`demoparts/settings.py`**: on Render (`RENDER` is in the environment there):
   - `DEBUG` off, so a missing key stops the start (SHOP-1).
   - `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` from `RENDER_EXTERNAL_HOSTNAME`. Without the second, forms could answer 403, because Render passes HTTPS on to us as HTTP.
   - Secure cookies; WhiteNoise for CSS, without hashed file names, so a missing file cannot break a page.
   - No emails: today they are printed, and that would put visitors' names and addresses into Render's logs.

   Everywhere: SQLite `transaction_mode` `IMMEDIATE` with a 20 second timeout, so that two visitors at once wait instead of getting "database is locked".

   *Proves:* `demoparts/tests/test_release_settings.py` (new) starts the settings in a separate process with and without `RENDER`.
4. **`demoparts/urls.py`**: serve `media/` also with `DEBUG` off. Otherwise every product has a broken picture. It holds only Oscar's placeholder.
5. **`build.sh`** (new): install, `collectstatic`, `migrate`, `oscar_populate_countries --initial-only`, `import_parts`. It starts from an empty database and index, and **refuses to run outside Render**, so it can never delete your local database.
6. **`render.yaml`** (new): `demoparts-staging` (`commit`) and `demoparts` (`"off"`, in quotes, because bare `off` means false in YAML). Both: `plan: free`, `branch: main`, the health check, one gunicorn process with 4 threads, and their own `DJANGO_SECRET_KEY` with `generateValue: true`. Nobody sees or copies a key.
7. **`requirements.txt`**: `gunicorn` and `whitenoise`, pinned. **`.python-version`**: `3.12`; Render's default is 3.14.
8. **`docs/release-notes.md`** (new): 1.0 for customers, written from the Done tickets that have a rule, each with its number. Later notes: the tickets named in the commits between two releases.
9. **`CLAUDE.md`** (commands, release, settings on Render) and **`docs/plans/SHOP-43/plan.md`**. One commit.

## Branch
`SHOP-43-R-00-public-address`, from `work-s8`. **Before the release `work-s8` must get into `main`**: `main` lacks SHOP-1, 40, 41 and 42, and `work-s8` lacks SHOP-29, 30 and 31. SHOP-29 matters here: without it the last checkout page says that an email was sent. A trial merge has no conflicts. The product owner brings the branches together later; this ticket does not merge `main`.

## Verification
- All tests, `manage.py check`, `tools/check_rule_numbers.py`.
- In a temporary copy of the repository with `RENDER=true` and a throwaway key: run `build.sh`, start the real gunicorn command, then the smoke check over HTTP: good. Open the shop and look at CSS and pictures.
- In that copy, break the shop five times, once for each sign: bad each time, with the right sign.
- Restore the built files and restart, as after a sleep: catalogue there, orders gone, smoke check good.
- Time `/accounts/login/`, and send parallel orders: no "database is locked".
- Not testable here: Render itself, HTTPS and the real sleep. You check them on staging, below.

## What you do
1. This checkout has no git remote, so merge into `main` and push to GitHub from where you normally do.
2. Render: **New > Blueprint**, choose the repository. This also makes the first public deploy; tell nobody the address yet.
3. Blueprint **Settings > Auto Sync > No**.
4. Smoke check on staging, leave it alone for 20 minutes, check again. Then the public address. Both good: announce it.
5. Practise once on staging: deploy a second commit, roll back, switch auto-deploy on again.

## Known limits, accepted for a demo
- After a sleep, cart numbers start again. An old cart cookie can then open another guest's new cart: parts only, no names or addresses.
- "Forgotten password" sends nothing.
- When the 750 hours are used up, Render stops both shops until the next month. A rollback does not help.

## Not in this ticket
Own domain, a paid level, a staff user online, running the smoke check automatically.
