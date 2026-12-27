# 0001: Where the fit check runs

**Status:** decided by the architect on 2026-12-27, in review. Written for django-oscar 4.2.1.

## The question
Where do the fit checks (R-01 to R-05, R-12, and R-27, added in SHOP-33) run, and how do our module and the shop talk to each other?

In all three options the module is `demoparts/compat`, with one function, `check_build(parts)`. It gets parts and returns problems. It knows nothing about carts, pages or orders. The shop calls the module, never the other way round. The build page and the cart only show the answer. The options differ in **who stops the order**.

## The options
We tried each one on the "second tab" example of R-11, as a guest and signed in, with a simplified check. Oscar paths start at `oscar/apps/`.

| | Hooks in at | Second tab | What it lets through |
|---|---|---|---|
| **A. Checkout step** | `check_basket_is_valid`, `checkout/session.py:114`; the main steps list it, and "Place order" always asks. The two address pages (change and delete, `checkout/views.py:193-228`) do not ask; both lead back to a step that does | Back to the cart, no order | An order placed by future code outside these steps |
| **B. Writing the order** | `OrderCreator.place_order`, `order/utils.py:44` | No order, but the customer stays on the preview page: R-11 fails | No bad order, but a bad cart gets as far as the last click |
| **C. In front of Oscar** | Our own middleware, for all `/checkout/` addresses | Back to the cart, no order | An order placed outside `/checkout/` |

In all three, a part added in the split second after "Place order" has read the cart is not in the order, and it is gone from the open cart. The order itself has only checked parts.

## The decision
**Option A.** Oscar already asks there "may this cart be ordered?" and sends the customer back to the cart. B speaks too late, and its fork brings 21 migrations. C hides a business rule outside the checkout.

1. We fork Oscar's `checkout` app and extend `check_basket_is_valid`. On preview, including "Place order", `PaymentDetailsView.get_pre_conditions()` builds its list without calling `CheckoutSessionMixin.get_pre_conditions()`. The list still includes `check_basket_is_valid`, so we extend that check.
2. **When the module breaks, the checkout stays closed** (R-17). The shop catches the error in the build page, the cart and the checkout, and logs it. Without this the cart page breaks too, in all three options.
3. The module checks only our six kinds and ignores every other product (R-18). It knows a kind by its `slug`, not by its name: staff can change the name, and in our trial a bad pair was then ordered. **`import_parts` must find a kind by its `slug` too.** Today it looks for the name: in our trial, the import after a rename made a second kind, `motherboard-2`, which the module does not know.
4. The cart shows the texts of the module. The checkout adds only the "You cannot check out yet" text of R-11.
5. **The module reads a missing value as "we do not know", not as an error.** In Oscar, reading a value that a part does not have is an error (`catalogue/product_attributes.py:173`). If it got through, the customer would meet R-17 and a closed checkout instead of the R-05 text.

## Where the other rules live
The review found four rules without a place in the design. Each one gets a place in our code:

| Rule | Where it will live |
|---|---|
| **R-13** Cash when the parcel arrives | Our copy of the checkout, `demoparts/apps/checkout/` (decision 1). Its texts: `payment_details.html`, `preview.html` and `thank_you.html` (added in SHOP-10) in `demoparts/templates/oscar/checkout/` |
| **R-14** The demo shop text on every page | One small template in `demoparts/templates/oscar/partials/`. Our versions of the Oscar templates that draw a whole page show it: `layout.html`, `error.html`, `500.html`, `checkout/layout.html`, `dashboard/layout.html`, `dashboard/login.html`. `demoparts/urls.py` must also name Oscar's error pages (`handler403`, `handler404`, `handler500` in `oscar/views`): today it does not, so an address that does not exist gets Django's own page. Two more pages are Django's own (added in SHOP-11): the admin, `demoparts/templates/admin/base.html`, for which `demoparts` stands first in `INSTALLED_APPS`, and the page for an expired form, `demoparts/templates/403_csrf.html`. The texts about emails on the last page of the checkout are in `checkout/thank_you.html` (added in SHOP-29) |
| **R-06**, the cart half: the build replaces the cart | A new view in our copy of the cart, `demoparts/apps/basket/views.py`: it empties the cart and adds the parts, both or neither. The "Your cart is not empty" text and the button that cannot be clicked: the template of the build page |
| **R-09** The old notice is gone | We delete it from `demoparts/apps/basket/views.py` (`show_fit_notice`) and `demoparts/templates/oscar/basket/partials/basket_content.html`. The texts of the module take its place |

## What we pay for it
- We own a fork of `checkout`. It has no migrations, but we must look at it at every Oscar update.
- If an update renames the method, or adds a step that does not list it, the check stops **silently**. So both examples of R-11, and those of R-17 and R-18, become automatic tests, as a guest and signed in where there is a checkout. We run them after every update.
- While the module is broken nobody can order, not even a good build.
- A new kind of part is not checked until we add it to the module. `import_parts` also refuses a new category until we add it there.

## When we look at it again
- Orders can be placed another way, such as an API or by staff over the phone: add B as a second guard. The module stays the same.
- An Oscar update changes the checkout steps, or one of the tests above fails after it.
- We start to sell a kind of product that needs its own fit check, or allow several PCs in one order.
