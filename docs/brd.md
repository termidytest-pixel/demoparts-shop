# DemoParts 1.0 and 1.1: business requirements

**What we want:** a shop where people put a PC together from our parts and do not buy parts that do not fit.

**Who buys:** the first-time builder. They buy a PC for themselves and are not sure which parts fit together.

## Goal
We check both numbers before we open, on a list of builds whose right answers the product owner has agreed. The agreed builds are the examples of R-01 to R-04 and R-27 in `docs/fsd.md`:

- **0** orders go through with parts that do not fit.
- **0** good builds are stopped. A false warning costs us a customer too.

"Fit" means the five checks in B-3.

## Wishes

**Build page**
- **B-1** One page has six places: processor, motherboard, memory, graphics card, case, power supply. The customer fills them in any order, sees the total price, and puts the whole build in the cart with one click. The page says where a beginner can start, and one click empties it.
- **B-2** Parts that do not fit the build stay visible, with the reason next to them.
- **B-3** We check five things:
  1. the processor fits the motherboard;
  2. the memory fits the motherboard;
  3. the graphics card fits the case;
  4. the power supply gives at least 30% more than the processor and the graphics card need together;
  5. the motherboard fits the case.
- **B-4** The build page says what is still missing, and says openly that we do not sell drives and coolers. An incomplete PC can be ordered.
- **B-5** The build page has our own, modern look.
- **B-13** A sold-out part stays in the list, says so, and cannot be chosen.
- **B-40** The customer sees at once how many parts of a list fit the build, without reading every line.

**Warn and stop**
- **B-6** The build page and the cart show at once what does not fit and why, in plain words with the numbers next to them.
- **B-7** If data for a check is missing, the build page and the cart say "we cannot check this". The customer can still order.
- **B-8** The cart is never blocked. It speaks only about the fit and about a second part of the same kind, not about missing parts.
- **B-9** Nobody checks out with parts that do not fit. The customer sees which parts and why.
- **B-10** One cart is one PC: one part of each of the six kinds. If there is a second part of a kind, the cart says it at once and the checkout stops the order; that part needs a second order. Everything in the cart is checked, wherever it was added.

**Shop**
- **B-11** The customer pays in cash when the parcel arrives. There is no other way to pay.
- **B-12** Every page says that this is a demo shop and nothing is sold.
- **B-33** The search also finds parts by their kind and by their socket or memory type, such as "motherboard" or "AM5".

**Second request**
- **B-30** A signed-in customer saves a build under a name and opens it again later. The list in the account shows the name of each saved build and its total at today's prices. The customer can change the name.
- **B-31** A full set, all six parts that fit each other, costs 5% less.
- **B-32** When only one piece of a part is left, the customer sees it before they choose it.

## Not in version 1.0
- Any other fit check, such as the power supply size against the case
- Several PCs in one order, or a "not for this PC" mark
- Help for people who upgrade a PC they already have
- Ready-made builds
- Selling drives and coolers
- Card or online payment
- A new look for the rest of the shop
- Parts of a cancelled order that go back to the stock
- Real emails to customers

## Version 1.1: "Help me choose"
First-time builders still do not know where to start. A small assistant in the shop helps them choose.

### Goal
We check a list of 20 questions that the product owner has agreed: 8 builds, 3 stock, 3 fit, 3 reviews, 3 traps. The list comes with its own ticket. Every question runs once after each change, and three times before we open.

- **0** builds that the fit check rejects, **0** totals over the customer's limit, **0** wrong prices, **0** promised discounts.
- At least **18 of 20** questions answered correctly, each time they run.

### Wishes
- **B-14** The customer writes what they need in their own words and gets a full build that fits, with the reason in one sentence.
- **B-15** The customer can ask if a part is in stock, if two parts fit and what buyers say in the reviews.
- **B-16** The assistant says openly what we do not know, such as speed or noise.
- **B-17** Nothing goes into the cart before the customer clicks.
- **B-18** It never promises a discount or a price that is not in the shop.
- **B-19** Every part it names is a link to the page of that part.
- **B-20** The outside AI service never gets the customer's name, address, email or cart from us.
- **B-21** It costs at most 1 dollar per day, and the product owner can switch it off without a new release.
- **B-22** Nobody sees a review, not the customers and not the assistant, until a person of our staff has approved it. The customer who writes one reads that we check it first.

### Not in version 1.1
- Other languages than English
- Help with orders or with upgrading an old PC
- Saved conversations
