# What the base already gives us

Checked on 2026-12-27 with django-oscar 4.2.1, by reading the code and placing trial orders in a temporary copy of the shop.

- **ready**: Django Oscar has it. **a setting**: we switch it on. **our own code**: we write it.
- `oscar/` means `.venv/lib/python3.12/site-packages/oscar/`. Pages are on `http://127.0.0.1:8000`.

| Wish | Answer | Proof | Where to see it |
|---|---|---|---|
| **B-1** Build page, six places, total, one click to the cart | our own code | No such page in Oscar's list of addresses: `oscar/config.py:36-45`. Oscar adds one product at a time: `oscar/apps/basket/views.py:318` | No page yet. One product at a time: `/catalogue/` |
| **B-2** Parts that do not fit stay visible, with the reason | our own code | Oscar only stores the part data; we load it in `demoparts/management/commands/import_parts.py:36-50` | No page yet. The data is on each product page |
| **B-3** The four fit checks | our own code | Oscar has no fit rules. The data is there: all 31 parts have every value the four checks need (`data/parts.csv`) | No page yet |
| **B-4** What is missing; no drives and coolers | our own code | Nothing in Oscar. An incomplete PC can already be ordered: the checkout looks only at stock, `oscar/apps/checkout/session.py:114-137` | No page yet |
| **B-5** Own, modern look of the build page | our own code | Oscar's pages all use its one stylesheet: `oscar/templates/oscar/layout.html:5` | No page yet. Oscar's look: `/catalogue/` |
| **B-6** Build page and cart say what does not fit and why | our own code | Today the cart only says "We do not check yet": `demoparts/templates/oscar/basket/partials/basket_content.html:5-7` | `/basket/` with two different parts |
| **B-7** "We cannot check this" when data is missing | our own code | Oscar lets a value be empty: `oscar/apps/catalogue/abstract_models.py:1043`. No part has a gap today, so we need a test part | No page yet |
| **B-8** The cart is never blocked | ready | Adding checks only price, currency, stock and quantity: `oscar/apps/basket/forms.py:304-360`. Parts that do not fit went in | `/basket/` |
| **B-9** No checkout with parts that do not fit | our own code | The checkout checks only stock: `oscar/apps/checkout/session.py:114-137`. **Trial: an AM5 processor with two LGA1700 motherboards was ordered** | `/basket/`, then "Proceed to checkout" |
| **B-10** One cart is one PC, everything in it is checked | our own code | Oscar gives one open cart per customer: `oscar/apps/basket/middleware.py:151`. It allows several motherboards, and signing in merges an older cart into it: `:166-169` | `/basket/` |
| **B-11** Cash when the parcel arrives, nothing else | our own code | Oscar has no payment method: `oscar/apps/checkout/mixins.py:49-60`. Its payment page says "This page needs implementing": `oscar/templates/oscar/checkout/payment_details.html:21` | `/checkout/payment-details/` |
| **B-12** Every page says it is a demo shop | a setting | `OSCAR_SHOP_TAGLINE`, empty now: `oscar/defaults.py:5`, shown next to the logo by `oscar/templates/oscar/partials/brand.html:1`. Tried: it shows on the shop, account and checkout pages. The staff pages show it only in the browser tab, and the "not found" page not at all; those need a small template of ours | Top of any shop page |
| **Sign-up and login** | ready | `oscar/apps/customer/apps.py:108-110` | `/accounts/login/` |
| **Buying as a guest** | a setting (already on) | `demoparts/settings.py:209`. A guest whose email has an account must sign in: `oscar/apps/checkout/forms.py:91-94` | `/checkout/`, signed out, with a part in the cart |
| **Search** | by name or part number: a setting (already on). By kind of part or its data: our own code, not in 1.0 | On: `demoparts/settings.py:193-199`, with our paging fix in `demoparts/search_backend.py:11-16`. Oscar searches only the part number, title and description: `oscar/templates/oscar/search/indexes/product/item_text.txt:1-3`. Our descriptions are empty, and the kind and the data (socket, memory type) are not in that text. So "motherboard" and "AM5" find nothing, and "processor" finds only 3 of 6 | Works: `/search/?q=ryzen`. Finds nothing: `/search/?q=motherboard`, `/search/?q=AM5`. By kind: the categories in the menu |
| **Stock goes down after an order** | ready | `oscar/apps/order/utils.py:131-134`. The order reserves the part: "allocated" goes up, "in stock" stays 50, and the customer can buy 49. **Cancelling does not give the part back**; that needs our own code: `oscar/apps/order/processing.py:62-72` | `/dashboard/catalogue/`, open a product, stock section |
| **Email about the order** | a setting | Oscar writes and sends it: `oscar/apps/checkout/mixins.py:275-276`. Now it is only printed in the terminal: `demoparts/settings.py:202`. To set: mail server, sender (`oscar@example.com`, `oscar/defaults.py:79`) and site address (the link in the email goes to `example.com`) | The `runserver` terminal; the text: `/dashboard/comms/` |
| **Order history** | ready | `oscar/apps/customer/apps.py:134-138`. Guests use the link in the email and enter their email address: `:139-148` | `/accounts/orders/` |
| **Staff pages for orders** | ready | `oscar/apps/dashboard/orders/apps.py:60-64`. Our order statuses are already set: `demoparts/settings.py:211-218`. There is no staff user yet: run `python manage.py createsuperuser` | `/dashboard/orders/` |
