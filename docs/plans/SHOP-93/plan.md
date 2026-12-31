# SHOP-93: A saved build gets a new name

## Context
Today a customer who wants another name for a saved build saves it again and deletes the old one. After this ticket "Rename" stands next to each name on the page "Saved builds" (R-30). The ticket and the FSD agree. No migration: the name is already a field, and the database already allows each name once per owner, in any letter case.

## Decided
1. **How it looks:** next to each name stands a field with the present name and the button "Rename". The customer changes the text and clicks. No JavaScript, no extra page, and no visible words that the FSD does not have.
2. **No name, or over 50 characters:** the same texts as when saving (SHOP-81).
3. **Only the letter case changes** ("Office" to "office"): allowed, because no *other* build has that name.
4. **After a rename** the list shows the new name. There is no extra message, as after "Delete".

## Steps

1. **`demoparts/saved_builds/views.py` and `urls.py`**: `RenameSavedBuildView`, POST only, at `<pk>/rename/`. The database decides whether the name is taken, as in `save_build`, so two clicks at the same time cannot give two builds one name. The build of another customer is "not found". Who is signed out in the meantime signs in and is back at the list, where they click again.
   *Proves*, in `tests/test_saved_builds.py`:
   - `test_r30_rename_keeps_the_parts` ("Work" to "Office", which still opens CPU-0101)
   - `test_r30_rename_to_a_taken_name_changes_nothing` ("Office" to "games", exact text)
   - `test_r30_rename_can_change_only_the_letter_case`
   - `test_r30_rename_to_the_name_of_another_customer`
   - `test_r30_new_name_is_needed_and_not_too_long`
   - `test_r30_other_customer_cannot_rename`
   - `test_r30_rename_after_signing_out_leads_to_sign_in`

2. **`demoparts/templates/oscar/saved_builds/list.html`**: the field and the button, in the cell of the name.
   *Proves:* `test_r30_rename_stands_next_to_each_name`. The helper `rows` in the test file reads this table, so it now expects the form in each row. It checks more than before, and no `test_*` function changes.

3. **Papers:** `CLAUDE.md` (what happens when a name is taken) and the R-30 row of `docs/traceability.md`.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then the page at 1280 and at 390.

## Not in this ticket
- **Renaming on the build page.**
- **"Delete" after signing out in another tab:** signing in then leads to an address that only takes clicks. It was so before.

## Left to do

**What I ran**
- The eight new tests before the code: all red. After the code: green.
- `python manage.py check`: no issues. `python manage.py test`: 423 tests, all green. No test is red.

**Not run**
- `python manage.py makemigrations --check --dry-run`: not allowed in this run. `models.py` did not change, so no migration is expected.
- The running shop. I have not seen the page in a browser.

**A person must look at**, signed in, on "Saved builds" at 1280 and at 390:
- The field and "Rename" stand in the cell of the name, under the link. Is that near enough, and does the table still fit on the phone, also with a name of 50 characters?
- The R-30 example: "Work" to "Office", then "Office" to "games". The text "You already have a build with this name." stands above the list.
- Decided 1: the field is always open. If it should open only after a click on "Rename", its second button needs a word that the FSD does not have.
