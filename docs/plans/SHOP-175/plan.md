# SHOP-175: Sign 2 of a bad release knows the price before and with the discount

## Context
Sign 2 says that the good build is ordered for $972.96. Since R-31 the customer pays $924.31. The smoke check stayed green only because the cart also shows the price before the discount, so a shop that forgets the discount in the cart was GOOD.

## Steps
1. **`demoparts/tests/test_smoke_check.py`**, before the code: a good shop with and without the discount, two bad shops (the cart forgets the discount, the discount is wrong), and one test that `docs/release.md` and the check name the same two prices.
2. **`docs/release.md`**: sign 2 has both prices in one line.
3. **`tools/smoke_check.py`**: the build page says if the discount is on. Then the cart, the last page of the checkout and the confirmation must say $924.31 too. Without it, none of them may.

## Decision
- **Both states are good.** Staff can switch the offer off (R-31), and that is not a bad release. A price that differs between the pages is (R-33).

## Verification
`python manage.py test`, and the check against the shop on this machine: only sign 5, because debug is on here.
