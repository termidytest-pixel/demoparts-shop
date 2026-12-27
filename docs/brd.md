# DemoParts 1.0: business requirements

**What we want:** a shop where people put a PC together from our parts and do not buy parts that do not fit.

**Who buys:** the first-time builder. They buy a PC for themselves and are not sure which parts fit together.

## Goal
We check both numbers before we open, on a list of builds whose right answers the product owner has agreed. The agreed builds are the examples of R-01 to R-04 in `docs/fsd.md`:

- **0** orders go through with parts that do not fit.
- **0** good builds are stopped. A false warning costs us a customer too.

"Fit" means the four checks in B-3.

## Wishes

**Build page**
- **B-1** One page has six places: processor, motherboard, memory, graphics card, case, power supply. The customer fills them in any order, sees the total price, and puts the whole build in the cart with one click.
- **B-2** Parts that do not fit the build stay visible, with the reason next to them.
- **B-3** We check four things:
  1. the processor fits the motherboard;
  2. the memory fits the motherboard;
  3. the graphics card fits the case;
  4. the power supply gives at least 30% more than the processor and the graphics card need together.
- **B-4** The build page says what is still missing, and says openly that we do not sell drives and coolers. An incomplete PC can be ordered.
- **B-5** The build page has our own, modern look.
- **B-13** A sold-out part stays in the list, says so, and cannot be chosen.

**Warn and stop**
- **B-6** The build page and the cart show at once what does not fit and why, in plain words with the numbers next to them.
- **B-7** If data for a check is missing, the build page and the cart say "we cannot check this". The customer can still order.
- **B-8** The cart is never blocked. It speaks only about the fit and about a second part of the same kind, not about missing parts.
- **B-9** Nobody checks out with parts that do not fit. The customer sees which parts and why.
- **B-10** One cart is one PC: one part of each of the six kinds. If there is a second part of a kind, the cart says it at once and the checkout stops the order; that part needs a second order. Everything in the cart is checked, wherever it was added.

**Shop**
- **B-11** The customer pays in cash when the parcel arrives. There is no other way to pay.
- **B-12** Every page says that this is a demo shop and nothing is sold.

**Second request**
- **B-30** A signed-in customer saves a build under a name and opens it again later. The list in the account shows the name of each saved build and its total at today's prices.
- **B-31** A full set, all six parts that fit each other, costs 5% less.
- **B-32** When only one piece of a part is left, the customer sees it before they choose it.

## Not in version 1.0
- **The motherboard and the case:** we do not check that the motherboard fits the case. We know that 9 of the 30 pairs in our catalogue do not fit, and that such an order goes through.
- Any other fit check, such as the power supply size against the case
- Several PCs in one order, or a "not for this PC" mark
- Help for people who upgrade a PC they already have
- Ready-made builds
- Selling drives and coolers
- Card or online payment
- A new look for the rest of the shop
- Search by the kind of part or by its data, such as "motherboard" or "AM5": the menu has the categories
- Parts of a cancelled order that go back to the stock
- Real emails to customers
