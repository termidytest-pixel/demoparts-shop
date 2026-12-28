# SHOP-69: A review waits until our staff approve it

## Context
Today a guest's review is online at once, and the assistant repeats it. After this ticket every new review waits. Until staff approve it, it is on no page, not at its own address, not in the number or the stars, and not in the assistant (R-29). The ticket and the FSD agree.

**Decision of the product owner:** all reviews that are online now go back to waiting. This includes any that staff approved themselves, because the database cannot tell them apart. Rejected reviews stay rejected. The local shop has one online: "Recalled: check your power cable", 2 stars, on CASE-0502.

The number, the stars, the list and the assistant already take only approved reviews, so they need tests but no new code.

## Steps

1. **`demoparts/settings.py`**: `OSCAR_MODERATE_REVIEWS = True`, so every new review starts as waiting.
   *Proves:* R-29, examples 1 and 3.

2. **`demoparts/reviews/`** (new: `__init__.py`, `apps.py`, `views.py`): three small subclasses of Oscar's views. The address of a review and voting give "not found" unless it is approved; after sending, the customer reads the R-29 text. `apps.py` extends Oscar's `CatalogueReviewsConfig`, puts these views in, and takes its line in `INSTALLED_APPS`. A normal fork would not work alone: Oscar looks for these views through the `catalogue` app, so we would have to fork that too, with its 32 migrations.
   *Proves:* R-29, examples 1 and 2.

3. **`demoparts/migrations/0001_reviews_wait_for_staff.py`** (new, with `__init__.py`): runs once with `migrate`. It sets approved reviews to waiting and removes the stars of their products. Undoing it does not put the reviews back online.
   *Proves:* the decision above.

4. **Tests.** New `demoparts/tests/test_reviews.py`:
   - `test_r29_new_review_waits_as_guest`, `..._signed_in`
   - `test_r29_approved_review_is_online_as_guest`, `..._signed_in`
   - `test_r29_rejected_review_stays_hidden_as_guest`, `..._signed_in`
   - `test_r29_ten_reviews_of_a_guest_stay_hidden`
   - `test_r29_waiting_or_rejected_review_gets_no_votes`
   - `test_r29_reviews_from_before_wait_again` (the migration)

   In `test_assistant.py`, `add_review` gets the status "approved", and `test_r29_assistant_does_not_get_a_waiting_review` is new.

5. **`CLAUDE.md`**: a short point about `demoparts/reviews/` and the migration.

## Verification
- `python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`.
- The migration, `update_index` and the three examples in a running copy of the shop, as a guest and signed in, with a false model. Not in the local shop itself: its server still runs the old code.
- The 20 questions do not need a run: the model, its settings, its instructions and its questions to the shop stay the same.

## When this goes live
Start the new code first, then run `python manage.py migrate` and `python manage.py update_index`. In the other order, a review sent in between would stay online. The index step is needed because sorting by "Customer rating" reads the stars from the search index.

## Not in this ticket
- A limit on reviews per guest, closing the form for guests, checks of approved reviews by the assistant, and changes to the 20 questions.
- **The edit page of the staff** offers only "Approved" and "Rejected", with "Approved" already chosen. Staff who only correct a typo in a waiting review and save it also put it online. The product owner decided to leave it.
- **"View on site"** on the staff list gives "not found" for a waiting review. Staff read its text under "Edit".
