# SHOP-176: CLAUDE.md does not say that the repository is public before it is

1. **`CLAUDE.md`**, "Pull requests": "The repository is public, so their logs are too" is not true before the first push. The new sentence is true before and after it: "When the repository is public, their logs are too."
2. **`README.md`**: the number of tests after SHOP-174 and SHOP-175, counted again: 470.

No test: no code changes. The plans of SHOP-1, SHOP-41 and SHOP-44 say "public" too. They stay: a plan is the paper of its day.

**Verification:** `python manage.py test` says 470.
