# SHOP-81: A signed-in customer saves a build under a name and opens it again

## Context
Today a build lives only in the address of the build page, so it is gone when the customer closes the page. After this ticket a signed-in customer saves it under a name, sees it with today's total under "Saved builds" in the account, and opens it with a click (R-30). R-01 to R-05 and R-16 stay as they are.

The ticket and the FSD agree. The branch starts from `work-s12`, as the ticket says.

## Decided
1. **Longest name:** 50 characters.
2. **"Games" and "games"** are the same name, so the question shows. After "Replace" the build has the name as it was written last. Spaces at the start and end do not count.
3. **Texts that are not in the FSD:**
   - after saving, on the build page: "Your build is saved as Games."
   - no name: "Please write a name for this build."
   - over 50 characters: "The name can have up to 50 characters."
   - empty list: "You have no saved builds."

## Steps

1. **`demoparts/saved_builds/`: the models and a migration**, with one line in `settings.py` after Oscar's customer app.
   - `SavedBuild` has the owner, the name and the name in lower case. The database allows each lower-case name once per owner, so a double click cannot make two builds.
   - `SavedBuildPart` has the kind, the part number and the part's name, one for each kind. No prices are saved.

   *Proves:* `test_r30_same_name_in_other_letters_is_taken`, `test_r30_two_customers_can_use_the_same_name`

2. **Saving: `partials/saved_builds.html`, the R-30 section of `build.css`, a view for POST only.**
   - **Signed in:** the name, "Save this build" and a link to "Saved builds". Without a part the button cannot be clicked.
   - **Guest:** "Sign in to save this build", which leads through Oscar's sign-in page back to the same build. Registering there leads back too.
   - **Name taken:** nothing is saved. The customer returns to the same build with the name in the address, and the partial shows the question and "Replace". `build/views.py` does not change.
   - **Signed out in the meantime:** the click on "Save this build" leads to the sign-in page and back to the build. The customer then clicks again.

   *Proves:*
   - `test_r30_one_part_is_enough`, `test_r30_no_part_cannot_be_saved`, `test_r30_name_is_needed_and_not_too_long`
   - `test_r30_taken_name_asks_and_keeps_the_old_build`, `test_r30_replace_changes_the_build` (then opens it: R-01 text)
   - `test_r30_guest_signs_in_and_is_back_at_the_build`, `test_r30_guest_registers_and_is_back_at_the_build`, `test_r30_save_after_signing_out_leads_to_sign_in`

3. **The account page `/accounts/saved-builds/`**, routed in `urls.py` before Oscar, with its template in `templates/oscar/saved_builds/`. The new `customer/baseaccountpage.html` adds only the menu link.
   - Each row has the name, the total and "Delete". Delete works at once, by POST and without a question.
   - The totals come from `get_parts()`, read once for the whole list, and `get_total()`.

   *Proves:* `test_r30_list_shows_todays_total` ($972.96, then $982.96), `test_r30_delete`, `test_r30_link_in_account_menu_and_on_build_page`

4. **Opening a build:** the view leads to `build_address()` with the parts we still sell. Messages name the parts that are sold out or no longer sold, in the order of R-06. The build of another customer gives "not found", for opening and for deleting.

   *Proves:*
   - `test_r30_open_shows_todays_prices` ("Total: $982.96")
   - `test_r30_sold_out_and_no_longer_sold_parts` (all four texts, and $723.96 in the list too)
   - `test_r30_deleted_product_keeps_its_name`
   - `test_r30_other_customer_cannot_open_or_delete`, `test_r30_guest_cannot_open_the_list`

All new tests are in `demoparts/tests/test_saved_builds.py`.

## Behaviour to know about
- The "sold out" and "We no longer sell" texts are messages, as the ticket suggests. They show once, when the build opens, and are gone after the next click.
- If a part leaves the shop between choosing and saving, the build is saved without it, and its place on the page is empty. If no part is left, nothing is saved.
- A part without a price counts as no longer sold, as on the build page today.

## Verification
- `python manage.py check`, `python manage.py makemigrations --check --dry-run` and all tests, old and new. The test files run in separate groups at the same time, to finish sooner. No old test changes.
- The four R-30 examples in the running shop on port 8113, with a copy of the database. The shop is stopped afterwards.
- The build page at 1280 and 390, as a guest, signed in and with the question. The account page at both widths.

## Not in this ticket
- **Renaming, sharing, saved builds for guests, the discount in the list.**
- **The files of R-31 and R-32, and the files that nobody may change.** The lines for `CLAUDE.md` are in the last message to the product owner.
- **Merging.** This ticket is merged last, after R-32 and R-31.
