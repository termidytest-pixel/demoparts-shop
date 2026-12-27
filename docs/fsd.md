# DemoParts 1.0: how the shop must behave

For the tester. Each rule names its wish from the business requirements (B-1 to B-12).

- Parts are given by part number, which the shop search finds. **Text in bold quotes is exactly what the customer reads.**
- "No warning" means that the page shows none of the texts of R-01 to R-05 and R-12.
- A fit check runs when all the parts it compares are there. If one is not chosen yet, the page says nothing about that check.
- We check only R-01 to R-04. A motherboard that is too big for the case gives no warning, and the order goes through: MB-0204 (ATX) with CASE-0501 (up to micro-ATX).

## Fit checks

**The good build** passes all four checks: CPU-0101, MB-0201, RAM-0301, GPU-0402, CASE-0502, PSU-0601. No warning on the build page or in the cart, and the checkout lets it through.

**R-01 (B-3, B-6) The processor fits the motherboard.** Both have the same socket.
*Checked:* build page, cart, checkout.
- Fits: the good build, both LGA1700.
- Does not fit: CPU-0101 + MB-0202. **"The processor does not fit the motherboard: Intel Core i5-12400F processor needs socket LGA1700, ASUS PRIME B650M-A AX II has socket AM5."**

**R-02 (B-3, B-6) The memory fits the motherboard.** Both have the same memory type.
*Checked:* build page, cart, checkout.
- Fits: the good build, both DDR5.
- Does not fit: RAM-0302 + MB-0201. **"The memory does not fit the motherboard: Corsair VENGEANCE LPX 16GB (2 x 8GB) DDR4 3200MHz C16 is DDR4, ASUS PRIME B760M-A AX takes DDR5."**

**R-03 (B-3, B-6) The graphics card fits into the case.** It is not longer than the case allows; the same length fits.
*Checked:* build page, cart, checkout.
- Fits: the good build, 272 mm in a case for up to 377 mm.
- Does not fit: GPU-0401 + CASE-0501. **"The graphics card does not fit the case: ASUS TUF Gaming GeForce RTX 5080 16GB GDDR7 OC Edition is 348 mm long, ASUS Prime AP201 MicroATX Case takes up to 338 mm."**

**R-04 (B-3, B-6) The power supply is strong enough with the reserve.** It gives at least 1.3 times what the processor and the graphics card need together; exactly 1.3 times is enough. The text shows the result rounded up to a whole watt.
*Checked:* build page, cart, checkout.
- Fits: the good build, 117 + 190 = 307 W, with the reserve 400 W, and it gives 650 W.
- Does not fit: CPU-0102 + GPU-0401 + PSU-0601. **"The power supply is too weak: AMD Ryzen 9 7900X (170 W) and ASUS TUF Gaming GeForce RTX 5080 16GB GDDR7 OC Edition (360 W) need 530 W together, 689 W with the 30% reserve. Corsair CX Series CX650 gives 650 W."**

**R-05 (B-7) Missing data does not stop the customer.** The page names the missing value and the part. The other checks still run.
*Checked:* build page and cart show the text; the checkout lets the order through.
- No real part has a gap, so clear the maximum graphics card length of CASE-0503 in a test copy. GPU-0401 + CASE-0503: **"We cannot check this: we do not know the maximum graphics card length of NZXT H5 Flow."** The order goes through.

## Build page

**R-06 (B-1) One page, six places, one click.** Processor, motherboard, memory, graphics card, case, power supply: one part in each, filled in any order. The total changes with every part. One click puts all the chosen parts in the cart, in place of what was there. If the cart is not empty, the page says so next to the button before the click.
*Checked:* build page.
- CASE-0502 first, then CPU-0101: **"Total: $253.99"**. Add the rest of the good build: **"Total: $972.96"**. Click **"Put the build in the cart"**: the cart has these six parts, one of each.
- The same with CPU-0103 already in the cart: **"Your cart is not empty. This build will replace the parts in it."** After the click the cart has only the good build. With an empty cart this text is not shown.

**R-07 (B-2) Parts that do not fit stay in the list and can be chosen.** The reason is next to the part, in the words of R-01 to R-04. A part is compared with the parts in the other places.
*Checked:* build page.
- With CPU-0101 chosen, all six motherboards are in the list. MB-0202, MB-0204 and MB-0206 have the R-01 text next to them; the others have nothing. Choose MB-0202: it takes the motherboard place, the R-01 text stays on the page, and the click puts both parts in the cart.

**R-08 (B-4) The page says what is missing.** Missing parts are named in the order of R-06; when all six are chosen, that line is gone. The line about drives and coolers is always there. An incomplete PC can be ordered.
*Checked:* build page. The cart and the checkout say nothing about missing parts.
- CPU-0101 + MB-0201 + RAM-0301: **"Still missing: graphics card, case, power supply."** and **"We do not sell drives and coolers."** These three parts can be put in the cart and ordered.

**R-15 (B-5) The page looks like the chosen mockup.** The product owner chooses one of several mockups; until then this rule cannot be tested. The tester compares the page with it: the same blocks in the same places, the same colours and fonts. Texts, parts and prices come from these rules, not from the mockup.
*Checked:* build page.
- Choose the good build and put the page next to the mockup: they look the same, and the page says **"Total: $972.96"**, whatever the mockup shows.

**R-16 (B-1) A sold-out part is visible but cannot be chosen.**
*Checked:* build page.
- Every part starts with 50 in stock, so set MB-0201 to 0 in a test copy. It stays in the list with **"Sold out"** next to it, and a click on it does not change the build or the total.

## Cart and checkout

**R-09 (B-6) Every problem shows at once.** The texts appear and go away as soon as the parts change, with no "check" button. If several checks fail, all their texts show. The old notice "We do not check yet if these parts fit each other." is gone.
*Checked:* build page, cart.
- CPU-0103 + MB-0203 + RAM-0301: the R-01 text and the R-02 text, both with ASUS PRIME B760M-A D4-CSM. Replace MB-0203 with MB-0202: no warning.

**R-10 (B-8) The cart is never blocked by R-01 to R-05 or R-12.** Such parts can be added, kept and removed.
*Checked:* cart.
- MB-0202 is in the cart, add CPU-0101 from its product page: it goes in, and the cart shows the R-01 text.

**R-11 (B-9) Nobody checks out with parts that do not fit.** This holds at every step until the order is placed, for guests and signed-in customers. The customer is taken back to the cart.
*Checked:* checkout.
- CPU-0101 + MB-0202, "Proceed to checkout": **"You cannot check out yet: some parts do not fit."** and the R-01 text. No order is made. Replace MB-0202 with MB-0201: the checkout opens.

**R-12 (B-10) One cart is one PC: one part of each of the six kinds.** Two of the same part also count as two. The cart says it at once; the checkout stops the order as in R-11. Every part is checked, wherever it was added, also when signing in brings back an older cart. With two parts of a kind, each is checked separately, and their power is not added up.
*Checked:* cart, checkout. The build page has one place for each kind.
- Two of MB-0201: **"One cart is one PC, and you have 2 motherboards. Please keep one and order the rest separately."** The same for **"2 processors"**, **"2 memory kits"**, **"2 graphics cards"**, **"2 cases"**, **"2 power supplies"**. "Proceed to checkout": the same text, no order is made.
- CPU-0103 + MB-0201 + MB-0205: the text above, and the R-01 text twice, once for each motherboard.

**R-13 (B-11) Cash when the parcel arrives.** There is no other way to pay and no field for a card.
*Checked:* checkout.
- The good build, payment step: **"You pay in cash when the parcel arrives."** The order can be placed.

## All pages

**R-14 (B-12) Every page says that this is a demo shop.** This includes the account pages, the staff pages and the "not found" page.
*Checked:* build page, cart, checkout and every other page.
- The page of CPU-0101, and an address that does not exist: **"Demo shop: nothing is sold here."**

## Integrations
