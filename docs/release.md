# Release

Two copies of the shop run on Render, described in `render.yaml`:

- **staging** (`demoparts-staging`) updates itself from `main`;
- **the public shop** (`demoparts`) changes only when a person deploys it.

## What we call a bad release

1. A page answers with an error.
2. The good build cannot be ordered for $972.96.
3. A build that does not fit can be ordered.
4. A page does not say that this is a demo shop.
5. A visitor sees Django's yellow debug page.

**One of them is enough.**

A shop that nobody opened for 15 minutes is asleep. The first page then takes about a minute, and Render shows its own waiting page. That is not a bad release.

## Who stops it

**Whoever sees it, the developer or the tester, rolls back without asking anybody.** Both need a login to our Render workspace that can deploy. First roll back, then look for the reason.

## How to roll back

On [dashboard.render.com](https://dashboard.render.com) open the service, then its **Deploys** page.

1. Next to the last good deploy, click **Rollback**, then **Rollback to this deploy**.
2. **No such button?** Render keeps a free build for only 7 days. Click **Manual Deploy > Deploy a specific commit**, choose the last good commit and click **Deploy Commit**. This builds it again, so it takes longer.
3. **No good release yet**, because the first one is bad? Suspend the public service on its **Settings** page. Also without asking. Render's pages do not describe this button, so find it before the first release.

Then:

- Run the smoke check again (below). Still bad: go one release further back, or suspend the service.
- Write in the ticket which sign you saw, on which page, and which commit is live now.
- Was it staging? Both ways back switch its automatic updates off. After the repair, set **Settings > Auto-Deploy** to **On Commit** again.

## How to release

1. The change is in `main`, and staging has deployed it. Note the commit on the **Deploys** page of staging.
2. `python tools/smoke_check.py https://ADDRESS-OF-STAGING` says **GOOD**. Look at the build page and the cart yourself too: the check does not see the design.
3. A person says yes, opens the public service and clicks **Manual Deploy > Deploy a specific commit** with **the same commit**. Never "Deploy latest commit": it can be newer than the one we checked.
4. `python tools/smoke_check.py https://ADDRESS-OF-THE-PUBLIC-SHOP` says **GOOD**. If not, roll back.
5. Add the release to `docs/release-notes.md`.

### The smoke check

It needs only Python and answers with the five signs above.

| Answer | Exit status | What to do |
|---|---|---|
| GOOD | 0 | Nothing |
| BAD, with the number of the sign and the page | 1 | Roll back |
| CANNOT CHECK | 2 | It is not a yes. Look at the address, your connection and the shop in a browser; if you see one of the five signs, roll back |

Every run places two test orders and makes one account with an invented `@example.com` address. They disappear when the shop sleeps.

## The first time

1. On Render: **New > Blueprint**, choose the repository. This makes both services and their secret keys, and also deploys the public shop for the first time. Tell nobody its address yet.
2. In the Blueprint: **Settings > Auto Sync > No**. Otherwise a change of `render.yaml` in `main` could deploy the public shop without a person. After such a change, a person clicks **Manual sync**; this can deploy the public shop too, so check staging first and run the smoke check after it.
3. Smoke check on staging. Leave staging alone for 20 minutes, so that it falls asleep, and check again: Render does not promise in so many words that the files of the build come back.
4. Smoke check on the public shop. Good: its address can be told.
5. Practise a rollback once on staging.

## What the free level means

- The database is made during the deploy, with the catalogue in it. Accounts, carts and orders are lost at every sleep, restart and deploy.
- After that, cart numbers start again. An old cart cookie can then open the new cart of another guest: it shows parts, no names or addresses.
- The shop sends no emails, so "forgotten password" does not work. There is no staff user.
- Both services share 750 hours a month. When they are used up, Render stops both until the next month, and a rollback does not help. Do not keep the shops awake with automatic requests.
