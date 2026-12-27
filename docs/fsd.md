# DemoParts 1.0: how the shop must behave

For the tester. Each rule names its wish from the business requirements (B-1 to B-12).

- Parts are given by part number, which the shop search finds. **Text in bold quotes is exactly what the customer reads.**
- "No warning" means that the page says nothing about fit.
- A fit check runs when all the parts it compares are there. If one is not chosen yet, the page says nothing about that check.
- We check only R-01 to R-04. A motherboard that is too big for the case gives no warning, and the order goes through: MB-0204 (ATX) with CASE-0501 (up to micro-ATX).

## Fit checks

**R-01 (B-3, B-6) The processor fits the motherboard.** Both have the same socket.
*Checked:* build page, cart, checkout.
- CPU-0103 + MB-0202 (both AM5): no warning.
- CPU-0103 + MB-0201: **"The processor does not fit the motherboard: AMD Ryzen 5 7600 needs socket AM5, ASUS PRIME B760M-A AX has socket LGA1700."**

**R-02 (B-3, B-6) The memory fits the motherboard.** Both have the same memory type.
*Checked:* build page, cart, checkout.
- RAM-0302 + MB-0203 (both DDR4): no warning.
- RAM-0302 + MB-0202: **"The memory does not fit the motherboard: Corsair VENGEANCE LPX 16GB (2 x 8GB) DDR4 3200MHz C16 is DDR4, ASUS PRIME B650M-A AX II takes DDR5."**

**R-03 (B-3, B-6) The graphics card fits into the case.** It is not longer than the case allows; the same length fits.
*Checked:* build page, cart, checkout.
- GPU-0401 + CASE-0502 (348 mm, up to 377 mm): no warning.
- GPU-0401 + CASE-0501: **"The graphics card does not fit the case: ASUS TUF Gaming GeForce RTX 5080 16GB GDDR7 OC Edition is 348 mm long, ASUS Prime AP201 MicroATX Case takes up to 338 mm."**

**R-04 (B-3, B-6) The power supply is strong enough with the reserve.** It gives at least 1.3 times what the processor and the graphics card need together; exactly 1.3 times is enough. The text shows the result rounded up to a whole watt.
*Checked:* build page, cart, checkout.
- CPU-0101 + GPU-0401 + PSU-0601 (117 + 360 = 477 W, with the reserve 621 W, gives 650 W): no warning.
- CPU-0106 + GPU-0401 + PSU-0603: **"The power supply is too weak: Intel Core i7 processor 14700K (253 W) and ASUS TUF Gaming GeForce RTX 5080 16GB GDDR7 OC Edition (360 W) need 613 W together, 797 W with the 30% reserve. Corsair RMe Series RM750e gives 750 W."**

**R-05 (B-7) Missing data does not stop the customer.** The page names the missing value and the part. The other checks still run.
*Checked:* build page and cart show the text; the checkout lets the order through.
- No real part has a gap, so clear the maximum graphics card length of CASE-0503 in a test copy. GPU-0401 + CASE-0503: **"We cannot check this: we do not know the maximum graphics card length of NZXT H5 Flow."** The order goes through.

## Build page

**R-06 (B-1) One page, six places, one click.** Processor, motherboard, memory, graphics card, case, power supply: one part in each, filled in any order. The total changes with every part. One click puts all the chosen parts in the cart.
*Checked:* build page.
- CASE-0502 first, then CPU-0103: **"Total: $288.99"**. Add MB-0202, RAM-0301, GPU-0403, PSU-0601: **"Total: $1,288.95"**, no warning. One click on **"Add the build to the cart"**: the cart has these six parts, one of each.

**R-07 (B-2) Parts that do not fit stay in the list.** The reason is next to the part, in the words of R-01 to R-04. A part is compared with the parts in the other places.
*Checked:* build page.
- With CPU-0103 chosen, all six motherboards are in the list. MB-0201, MB-0203 and MB-0205 have the R-01 text next to them; MB-0202, MB-0204 and MB-0206 have nothing.

**R-08 (B-4) The page says what is missing.** Missing parts are named in the order of R-06; when all six are chosen, that line is gone. The line about drives and coolers is always there. An incomplete PC can be ordered.
*Checked:* build page. The cart and the checkout say nothing about missing parts.
- CPU-0103 + MB-0202 + RAM-0301: **"Still missing: graphics card, case, power supply."** and **"We do not sell drives and coolers."** These three parts can be put in the cart and ordered.

## Cart and checkout

**R-09 (B-6) Every problem shows at once.** The texts appear and go away as soon as the parts change, with no "check" button. If several checks fail, all their texts show. The old notice "We do not check yet if these parts fit each other." is gone.
*Checked:* build page, cart.
- CPU-0103 + MB-0203 + RAM-0301: the R-01 text and the R-02 text, both with ASUS PRIME B760M-A D4-CSM. Replace MB-0203 with MB-0202: no warning.

**R-10 (B-8) The cart is never blocked by fit.** Parts that do not fit can be added, kept and removed.
*Checked:* cart.
- MB-0201 is in the cart, add CPU-0103 from its product page: it goes in, and the cart shows the R-01 text.

**R-11 (B-9) Nobody checks out with parts that do not fit.** This holds at every step until the order is placed, for guests and signed-in customers. The customer is taken back to the cart.
*Checked:* checkout.
- CPU-0103 + MB-0201, "Proceed to checkout": **"You cannot check out yet: some parts do not fit."** and the R-01 text. No order is made. Replace MB-0201 with MB-0202: the checkout opens.

**R-12 (B-10) Everything in the cart is one PC.** Every part is checked, wherever it was added, also when signing in brings back an older cart. A second motherboard, the same or another, stops the checkout.
*Checked:* fit in the cart and at the checkout; the number of motherboards at the checkout.
- CPU-0103 + MB-0201 + MB-0205: the R-01 text twice, once for each motherboard.
- CPU-0103 + two of MB-0202, "Proceed to checkout": **"One cart is one PC, and you have 2 motherboards. Please order the second one separately."** No order is made.

**R-13 (B-11) Cash when the parcel arrives.** There is no other way to pay and no field for a card.
*Checked:* checkout.
- CPU-0103 alone, payment step: **"You pay in cash when the parcel arrives."** The order can be placed.

## All pages

**R-14 (B-12) Every page says that this is a demo shop.** This includes the account pages, the staff pages and the "not found" page.
*Checked:* build page, cart, checkout and every other page.
- The page of CPU-0103, and an address that does not exist: **"Demo shop: nothing is sold here."**

## Open questions

No rule covers these until the product owner answers.

1. **B-10:** Can one cart have two processors, memory kits, graphics cards, cases or power supplies? If two graphics cards, does R-04 add up their power? Does the cart also warn about a second motherboard, or only the checkout?
2. **B-1:** If the cart already has parts, does the click on the build page replace them or add to them?
3. **B-2:** Can the customer still choose a part that does not fit, or only see it?
4. **B-5:** What makes the look "own" and "modern", so that a tester can say yes or no?
5. **B-1:** What does the build page do with a part that is sold out?

## Integrations
