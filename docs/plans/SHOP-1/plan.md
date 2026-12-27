# SHOP-1: Move Django's secret key from settings.py into the environment

## Context
The key stands in `demoparts/settings.py:25` and the repository is public, so a stranger can use it to make a false login. After this ticket the key comes from the environment variable `DJANGO_SECRET_KEY`. The old key stays in the git history, so it is thrown away and a new one is made (ticket comment). R-00 is right: no FSD rule asks for it, and `docs/fsd.md` does not change. SHOP-43 waits for this ticket.

## Decisions

1. **Without a key, development gets a random one and a release does not start.**
   - `DEBUG` on: a new random key at each start. The tests, GitHub's Checks job, a new worktree and Claude's sandbox work without a key. The price: without a key in `.env`, every restart of `runserver` signs you out.
   - `DEBUG` off: Django stops with an error that names `DJANGO_SECRET_KEY`. An empty value counts as no key.
2. **Django does not open `.env` itself.** It reads only the environment, like `tools/jira_server.py`. Claude's sandbox may not read `.env`, so opening it would break every command there. No new package.
3. **The old key is not kept in `SECRET_KEY_FALLBACKS`**: that would keep false logins possible. Everybody is signed out once, guests lose an open cart, and order links in old guest emails stop working.
4. **Claude never sees the new key.** You make it. `.claude/settings.json` hides `DJANGO_SECRET_KEY` from commands, as it already hides `JIRA_TOKEN`.

## Steps

1. **`demoparts/secret_key.py`** (new): `read_secret_key(environ, debug)`, as in decision 1, with Django's `get_random_secret_key` and `ImproperlyConfigured`.
   *Proves:* `demoparts/tests/test_secret_key.py` (new):
   - `test_key_comes_from_the_environment`
   - `test_development_without_a_key_gets_a_random_one` (two calls, two keys)
   - `test_release_without_a_key_does_not_start` (missing and empty)
   - `test_settings_file_has_no_key` (no `django-insecure` in `settings.py`)
2. **`demoparts/settings.py`**: `DEBUG` moves above the key; `SECRET_KEY = read_secret_key(os.environ, DEBUG)`.
3. **`.env.example`**: an empty `DJANGO_SECRET_KEY=` with the command that makes a value.
4. **`.claude/settings.json`**: `{ "name": "DJANGO_SECRET_KEY", "mode": "deny" }` in `sandbox.credentials.envVars`. If the edit is blocked, I give you the line.
5. **`CLAUDE.md`**: the variable, and what happens without it.
6. **`docs/plans/SHOP-1/plan.md`**: this plan. One commit.

## Branch
`SHOP-1-R-00-secret-key-from-environment`, **from `work-s8`, not from `main`** (differs from `/next-ticket`). `main` does not have SHOP-40, SHOP-41 and SHOP-42 yet, so `.claude/settings.json` and the Checks job are missing there. Merging `work-s8` into `main` is not part of this ticket.

## Verification
- `python manage.py check`, all tests, `python tools/check_rule_numbers.py`.
- All tests again with a throwaway `DJANGO_SECRET_KEY`, and with the variable absent.
- `check` with `DEBUG` off through a temporary settings file outside the repository: an error without a key, a good start with one.
- `git grep django-insecure`: only the test (and this plan) may name it.

## What you do
1. Add a new key to `.env`, in your own terminal:
   `.venv/bin/python -c "import secrets; print('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50))" >> .env`
   Check that it stands on its own line. This form has no characters that a shell changes.
2. Load `.env` the way you already do for Jira, then start `runserver`. Sign in, restart it: you are still signed in.
3. Other worktrees have their own copy of `.env`; add a key there too, or accept the random one.

## Not in this ticket
- **`DEBUG` and `ALLOWED_HOSTS` from the environment, and the keys on Render** (SHOP-43). Until `DEBUG` is off there, a forgotten key gives a random one, not an error. Staging and the public shop each need their own key.
- **Removing the old key from the git history**: useless once it is not used.
