# Release

Two copies of the shop run on one server at AWS, each with its own address, its own database and its own secret key:

- **staging** updates itself: every new commit in `main` goes there (`.github/workflows/staging.yml`);
- **the public shop** changes only when a person starts it and says yes (`.github/workflows/public-shop.yml`).

The addresses are in **Settings > Secrets and variables > Actions > Variables**: `STAGING_URL` and `PUBLIC_URL`.

## What we call a bad release

1. A page answers with an error.
2. The good build cannot be ordered for its price: $972.96 before the discount for a full set, $924.31 with it (R-31).
3. A build that does not fit can be ordered.
4. A page does not say that this is a demo shop.
5. A visitor sees Django's yellow debug page.

**One of them is enough.**

## Who stops it

**Whoever sees it, the developer or the tester, rolls back without asking anybody.** Both need write access to this repository, and no login at AWS. First roll back, then look for the reason.

## How to roll back

On GitHub open **Actions > Go back or switch off > Run workflow**.

1. Copy **public**, action **back**. The server starts the version before again. Nothing is built, and nobody has to say yes.
2. **Still bad?** Start **back** once more: it goes one version further. The server keeps the last five versions of each copy.
3. **No good version yet**, because the first one is bad? Action **off** closes the shop. Also without asking. Visitors then see an error page. **on** opens it again.

Then:

- Run the smoke check again (below). Still bad: go one version further back, or switch the shop off.
- Write in the ticket which sign you saw, on which page, and which commit is live now. The run says the commit; the action **status** says it too.
- The bad commit is still in `main`. The public shop stays on the old version, but staging takes every new commit.

## How to release

1. The change is in `main`, and the run **Staging** is green. Copy its full commit.
2. `python tools/smoke_check.py https://ADDRESS-OF-STAGING` says **GOOD**. Look at the build page and the cart yourself too: the check does not see the design.
3. A person opens **Actions > Public shop > Run workflow** and gives **the same commit**, all 40 characters. The newest commit can be newer than the one we checked.
4. GitHub waits: **Review deployments**, tick **public**, **Approve and deploy**. This is the yes.
5. `python tools/smoke_check.py https://ADDRESS-OF-THE-PUBLIC-SHOP` says **GOOD**. If not, roll back.
6. Add the release to `docs/release-notes.md`.

The server takes only commits of `main`. It starts a new version next to the old one first; a version that does not answer never goes live.

### The smoke check

It needs only Python and answers with the five signs above.

| Answer | Exit status | What to do |
|---|---|---|
| GOOD | 0 | Nothing |
| BAD, with the number of the sign and the page | 1 | Roll back |
| CANNOT CHECK | 2 | It is not a yes. Look at the address, your connection and the shop in a browser; if you see one of the five signs, roll back |

Every run places two test orders and makes one account with an invented `@example.com` address. They stay until the next version.

## What guards the public shop

- **Settings > Environments > public > Required reviewers** is on. Without it, one wrong line in `public-shop.yml` would release every commit, and nobody would have said yes. Set it before the workflow is in `main`: GitHub makes a missing environment by itself, without any rule.
- AWS lets in only this repository, and only `main`. The role for the public shop is given only to a job that got the yes. There is no stored key.
- The two roles and the name of the server are secrets, because the log of a public repository is public. Never print them.

## What we accept in a demo

- The database is a file inside each version, with the catalogue in it. A new version starts with an empty one: accounts, carts and orders are lost. After a rollback, the old version has its own old file again.
- After that, cart numbers start again. An old cart cookie can then open the new cart of another guest: it shows parts, no names or addresses.
- The shop sends no emails, so "forgotten password" does not work. There is no staff user.
- Both copies share one small server. It costs money every hour, also when nobody visits the shop.
