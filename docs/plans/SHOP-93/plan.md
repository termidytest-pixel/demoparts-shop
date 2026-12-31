# SHOP-93: A saved build gets a new name

## Context
A customer who wants another name for a saved build has to save it again and delete the old one. After this ticket "Rename" stands next to each name in "Saved builds". A click on it opens a field with the name and "Save", only for this build (R-30). `main` has only the text of the rule so far, no code.

The ticket and the FSD agree. No migration: the table already allows each name once per owner, in any letter case.

## Decided
1. **The click is a link**, `/accounts/saved-builds/?rename=7`, and the server draws the page again, as on the build page. So only one field can be open, and a closed row has no field in its HTML.
2. **The field has a row of its own** under the build, as wide as the table, so that a name can be read on a phone.
3. **Only other letters**, "Games" to "games", is allowed: no *other* build has the name.
4. **Texts that are not in the FSD:** no name and a name over 50 characters give the texts of "Save this build". After "Save" there is no message, because the list shows the new name.
5. **After an error** the field is still open, with the name that the build has.

## Steps

1. **`demoparts/saved_builds/views.py`** and **`urls.py`**: `RenameSavedBuildView`, for POST only, at `<pk>/rename/`. It uses the same `NameForm` as saving, and the database refuses a taken name. The build of another customer gives "not found". `SavedBuildsView` marks the row that is open.

2. **`demoparts/templates/oscar/saved_builds/list.html`**: "Rename" next to the name, and the row with the field.

*Proves:* R-30, `tests/test_saved_builds.py`:
- `test_r30_rename`: "Work" becomes "Office", and "Office" still opens CPU-0101
- `test_r30_rename_to_a_taken_name_changes_nothing`: "Office" to "games", exact text
- `test_r30_rename_opens_a_field_only_for_this_build`: before the click each name is on the page once and there is no field
- `test_r30_rename_to_other_letters_of_its_own_name`
- `test_r30_rename_needs_a_name_that_is_not_too_long`
- `test_r30_rename_shows_the_name_as_text_and_not_as_html`
- `test_r30_two_customers_can_rename_to_the_same_name`
- `test_r30_other_customer_cannot_rename`: also a guest

The helper `rows()` in this file reads the cells of the list, so it now expects "Rename" after each name. No old test changes.

3. **`CLAUDE.md`** and **`docs/traceability.md`**: the new address and the new tests.

## Verification
`python manage.py check` and `python manage.py test`.

## Not in this ticket
- **The name on the build page**: a build is renamed only in the list.

## Left to do
**What I ran**
- The eight new tests failed before the code and pass now.
- `manage.py check`: no issues. `manage.py test`: 433 tests, all green. No test is red.

**What a person must look at in the running shop.** I have not seen the page: Chromium does not start in the sandbox of this workflow, which does not allow its sockets. Open "Saved builds" with two builds, one of them with a name of about 50 characters, at 1280 and at 390 pixels:
- "Rename" stands next to each name, and the table is not wider than the phone.
- After a click on "Rename" the field stands under that build, over the whole width, and the name in it can be read. The cursor is in the field.
- With a taken name, "You already have a build with this name." stands at the top of the page and the field is still open.

**Good to know**
- "Rename" and "Delete" have the name of the build in their label for screen readers, "Rename Games". Nobody sees it; on the page each name stands once.
- While the field is open, there is no "Cancel": R-30 does not name one. The link "Saved builds" in the account menu closes the field.
