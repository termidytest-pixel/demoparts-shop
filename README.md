# DemoParts

A demo shop for PC parts that stops an order when the parts do not fit together. It is the practice project of a course: how does a team work when Claude, an AI model, writes the code and a person decides?

**Open it:** https://d2xhdmhluo68he.cloudfront.net (version 1.1, the assistant is switched off there). Nothing is sold: there are no real customers, and every order is a test.

## The problem
Somebody who builds their first PC does not know which parts fit together. An ordinary shop sells them a processor and a motherboard that do not fit. Ours did too at the start ([base check](docs/base-check.md)).

## What we decided, and why
- **Use a ready shop, write only what is missing.** Django Oscar has the catalogue, cart and accounts. We added the fit checks, the page "Build your PC" and an assistant, "Help me choose".
- **The cart warns, the checkout stops.** People can try parts out, but "Place order" always checks again ([decision 0001](docs/decisions/0001-where-the-fit-check-runs.md)).
- **The assistant suggests, the shop checks.** An AI model can invent a part or a price, so the shop checks its builds and dollar amounts first. Two kinds of mistake can still get through ([decision 0002](docs/decisions/0002-where-the-assistant-lives.md)).

## How we know that it works
- **Rules:** 34 [written rules](docs/fsd.md) with examples, and a [table](docs/traceability.md) from each wish to its tests.
- **Tests:** 484 automatic tests pass. They never use the real AI model.
- **The assistant, with the real model:** 20 fixed questions; the goal is at least 18 right in every run. One of the first four runs had only 17. After one clearer instruction, three runs had 19, 18 and 20. That is few: [the results](docs/plans/SHOP-68/results.md) say what they do not prove. The shop has changed since then, and we have not asked the questions again.

## One failure
Version 1.0 did not check whether the motherboard fits into the case. We knew that 9 of the 30 pairs in our catalogue do not fit, and wrote "not in version 1.0". All tests were green, because no rule asked for this.

Then our tester, a Claude agent that tries the shop like a customer, bought such a PC: a large motherboard in a case for smaller ones. The shop said nothing and took the order. That PC cannot be built, and preventing this is the reason for the shop.

The product owner changed the decision. It is now [rule R-27](docs/fsd.md), checked on the build page, in the cart and at the checkout ([plan](docs/plans/SHOP-33/plan.md)).

## What is test data
- **Parts:** 31 real products. The data and 30 of the prices come from the makers' pages, read on 2026-12-27; one price is invented ([list](data/parts.csv)). We have no connection with the makers.
- **Invented:** the stock, the customers, their orders and the reviews in the 20 questions.
- **An exercise:** we released a bad parts list on purpose, and went back.

## Who did what
- **Claude** wrote the code, the tests and the drafts of the documents, including this page. Three of its instructions in `.claude/skills/` are borrowed, with their licences.
- **A person** decided what the shop must do, said yes or no to the plans, judged the assistant's answers where a program cannot, and merged the changes.
- Product owner, architect, developer and tester are roles of this one person.

## What is next
- The size of the power supply is not checked against the case. Such a PC can still be ordered.
- On "Build your PC", parts that fit could come first in the lists. It is an idea from a draft of Claude; nobody has decided it.
- The alert about a broken fit check is an email, and our server cannot send emails yet. There the error stands only in the log.

## Try it
```sh
git clone https://github.com/termidytest-pixel/demoparts-shop.git && cd demoparts-shop
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py oscar_populate_countries --initial-only
python manage.py import_parts
python manage.py runserver
```

Open http://127.0.0.1:8000/build-your-pc/. The assistant is off and needs your own key.

More: [our story](STORY.md), one line per stage.

## Licence
MIT, see [LICENSE](LICENSE). The files taken from Django Oscar keep its BSD licence (`licenses/django-oscar.txt`), and the three borrowed skills in `.claude/skills/` keep their own.
