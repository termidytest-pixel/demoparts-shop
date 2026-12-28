# Release notes

What is new for the people who use the shop, the newest release first. Each line comes from a ticket. For the next release, take the tickets named in the commits between the two releases (`git log --no-merges OLD..NEW`) and leave out those with R-00: customers do not notice them.

## 1.0

**Build your PC**
- The build page opens from the menu, with six places, the total and what is missing. (SHOP-12)
- It shows at once what does not fit among the chosen parts, on a laptop and on a phone. (SHOP-14, SHOP-17)
- The lists show the reason or "Sold out" next to each part. (SHOP-15)
- One click puts the build in the cart. (SHOP-13)
- An old link with a part number that we do not sell says so. (SHOP-42)

**The parts fit together**, checked from the cart to the checkout
- The processor and the memory fit the motherboard. (SHOP-3, SHOP-4)
- The graphics card fits the case. (SHOP-5)
- The motherboard fits the case. (SHOP-33)
- The power supply is strong enough. (SHOP-6)
- If we do not know a value of a part, the cart says so and the order still goes through. (SHOP-7)
- One cart is one PC: a second part of a kind is named and stopped at the checkout. (SHOP-8)
- Products of other kinds are not checked. (SHOP-9)
- If our check itself breaks, the cart and the build page still work, but nobody can check out. (SHOP-16)

**Order**
- You pay in cash when the parcel arrives. (SHOP-10)
- The last page shows the order number and says that we send no emails. (SHOP-29)

**This is a demo**
- Every page says so. Nothing is sold, and accounts, carts and orders disappear after a while. (SHOP-11, SHOP-43)
