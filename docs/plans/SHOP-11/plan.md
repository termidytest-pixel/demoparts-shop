# SHOP-11: Every page says that this is a demo shop

## Context
Today no page shows the R-14 text. After this ticket every page shows it once. Design: decision 0001, "Where the other rules live": one small template, shown by our versions of the templates that draw a whole page.

The decision's list misses two pages that R-14 covers: Django's own admin (`/admin/`), and the "403 Forbidden" page for an expired form, which a customer can meet after signing in or out in a second tab. Both are included (step 3).

## Steps

1. **The text and the page layouts**, in `demoparts/templates/oscar/`:
   - `partials/demo_notice.html`: the text, word for word, in one place.
   - `layout.html`, `error.html`, `checkout/layout.html`, `dashboard/layout.html`, `dashboard/login.html`: each extends the Oscar template it shadows and puts the notice above the `layout` block.
   - `500.html`: a full copy, because Oscar's version has no blocks to override.

   *Proves:* R-14 on normal pages. `tests/test_demo_notice.py`; each test expects the exact text once:
   - `test_r14_product_page` (CPU-0101)
   - `test_r14_cart`, empty and with a part
   - `test_r14_checkout_pages_as_guest`, `..._signed_in`: from the first page to "thank you"
   - `test_r14_account_pages`: sign-in page and profile
   - `test_r14_staff_pages`: staff sign-in, dashboard and order list

2. **`demoparts/urls.py`**: name Oscar's `handler403`, `handler404` and `handler500`.
   *Proves:* R-14 on error pages (Django's tests run with debug off):
   - `test_r14_address_that_does_not_exist` (still status 404)
   - `test_r14_no_permission_page` (403)
   - `test_r14_server_error_page` (500)

3. **The two pages the decision misses**
   - `demoparts/templates/admin/base.html`: the notice in the footer, the one block that every admin page has, including pop-ups.
   - `demoparts/settings.py`: `demoparts` moves to the top of `INSTALLED_APPS`, or Django's admin template wins over ours.
   - `demoparts/templates/403_csrf.html`: extends Oscar's 403 page. Django picks it up by its name.
   - `docs/decisions/0001-where-the-fit-check-runs.md`: both added to the R-14 row.

   *Proves:* `test_r14_django_admin`, `test_r14_expired_form_page`.

## Verification
`python manage.py check`, `python manage.py makemigrations --check --dry-run`, `python manage.py test`. Then in the running shop: the page of CPU-0101, the cart, one checkout page, one account page and one staff page; and an address that does not exist with debug off, using temporary settings outside the repo.

## Not in this ticket
- **The build page.** It will get the text from the shared layout.
- **The "Build your PC" link** (R-06).
- **Emails and CSV downloads.** They are not pages.
- **Bare "400 Bad Request" answers** to malformed requests.
- **Django's developer error pages**, shown only with debug on.
