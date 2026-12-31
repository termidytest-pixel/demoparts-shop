# SHOP-110: Try the next version of the base before it reaches the shop

## Context
The shop stands on django-oscar 4.2.1, the newest release. We try the development version at the fixed commit `b2231ba8` now, so that we meet its problems before our customers do. The result is a decision record: what breaks in our code, which upstream change does it, and whether to repair now or wait. The shop itself stays on 4.2.1. R-00: no FSD rule applies, and what customers see does not change.

## What I found by reading (nothing has been run yet)
The commit is 15 commits after 4.2.1. It calls itself 4.2.2, not 4.3, so the record names the commit.

| Upstream change | Where it can touch us | In the 4.3 notes |
|---|---|---|
| #4634 `product_class` becomes a facet field | A new field in the Whoosh index. An index made by 4.2.1 may need `rebuild_index` | no |
| #4654 variant axes, order of options | Two catalogue migrations (0033, 0034), the staff product form. We have no variants and no option groups | yes |
| #4674 a failed confirmation email no longer fails the order | "Place order". With `ATOMIC_REQUESTS`, I expect that 4.2.1 loses the order and the new version keeps it | no |
| #4658 password needed to change the email address | The account page | no |
| #4672 whole words in `OSCAR_SLUG_BLACKLIST`; #4644 `OSCAR_MAX_BULK_INTERMEDIATE_IDS` removed | We set neither, so I expect nothing | yes |

There are no changes in `checkout/session.py`, no new basket migrations, and no changes in the templates that we override. So I expect little to break; the trial must prove it.

## Decisions
1. **Branch from `work-s14`, not from `main`.** The two have split: `main` lacks SHOP-100 to SHOP-108 (log, alert, import in inches), and `work-s14` lacks R-27 and the hooks. The record would otherwise describe a shop without the log and the alert.
2. **The trial runs in its own worktree**, `.claude/worktrees/oscar-next` (ignored by git), with its own `.venv`. All paths in `settings.py` start at the project folder, so the database, index, media and logs are separate without a change in the settings.
3. **Only Oscar differs.** Every other package gets the version that is in today's `.venv`. Otherwise we could not say which change broke something.
4. **The record is `0003`.** `0002` is taken on `work-s9` (where the assistant lives).
5. **No repair in this ticket.** If something breaks, I try the smallest repair in the trial worktree, to know its size, and describe it in the record. `requirements.txt` stays as it is.

## Steps

1. **Start.** Ticket to "In Progress", branch `SHOP-110-R-00-next-oscar`, this plan as `docs/plans/SHOP-110/plan.md`.

2. **Build the trial.** Worktree, detached, at the new branch. Copy `db.sqlite3` (with SQLite's `.backup`), `whoosh_index/` and `media/`; keep an untouched second copy for the comparison. Install the frozen versions, then Oscar from the full commit hash. Installing from source runs Oscar's `npm install` and `npm run build`, which download packages from npm and run them. If the build fails with our Node 26, or anything must be installed outside the trial folder, I stop and ask.
   *Proves:* `pip freeze` differs from today's only in Oscar.

3. **Measure 4.2.1 first**, with today's `.venv` on the trial's copy (nothing is installed there): `check`, `makemigrations --check --dry-run`, `test`. A failure that is already there is not Oscar's.

4. **The same on the new version**, plus `test` with `-W always::DeprecationWarning`. Then `migrate` on the copy and compare the numbers of products and orders (today 31 and 123).
   For each failure I find the upstream commit: I undo that one change in the trial's Oscar and the failure must go away.

5. **What the tests cannot see.** They make a new database and index, so I try these on the migrated copy with Django's test client, on both versions where the behaviour can differ:
   - The old index without a rebuild: all 31 parts in the catalogue, each category, a search; then `import_parts`; then `rebuild_index --noinput`.
   - "Place order" as a guest and signed in: the good build; parts that do not fit, added in a second tab (R-11); a broken check (R-17); a confirmation email that fails.
   - The build page into the cart; the account page with a change of email; the staff pages for a product and for orders.
   - The Oscar styles and scripts are there.
   - The log lines and the alert are still written.

6. **`docs/decisions/0003-next-oscar-version.md`**, on one page: what breaks for real, with the proof and the upstream change; what does not; repair now or wait. If nothing breaks, it says so.

7. **Clean up.** I delete the trial worktree after you have read the record, not before.

## Verification
- Every "breaks" in the record has a command or a page and its output, on both versions.
- `git status` shows only the plan and the record. `requirements.txt` and `demoparts/` are unchanged.
- `pip freeze` of the real `.venv` and the checksum of the real `db.sqlite3` are the same before and after.
- `python manage.py test` passes in the real environment before the commit `SHOP-110 R-00: Try the next version of the base before it reaches the shop`.

## Not in this ticket
- **The update itself**, and any repair in `demoparts/`. If the record says "repair now", that is a new ticket.
- **Newer versions of Django** or other packages. The new Oscar allows the ones we have.
- **Changes after `b2231ba8`.** Version 4.3 can still change before its release, so the trial must be repeated then.
- **`main`**: its tests, and bringing it and `work-s14` together.
