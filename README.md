# DemoParts

A demo shop for PC parts that does not let you order parts that do not fit together. It is the practice project of a course: how does a team work when Claude, an AI model, writes the code and a person decides?

**There is no public address, and nothing was released.** The shop has run only on our own machine. It has had no real customers.

## The problem
Somebody who builds their first PC does not know which parts fit together. An ordinary shop sells them a processor and a motherboard that do not fit. Ours did too at the start: in a trial, such an order went through ([base check](docs/base-check.md)).

## What we decided, and why
- **Use a ready shop, write only what is missing.** Django Oscar has the catalogue, cart and accounts. The main things we added are five fit checks, the page "Build your PC" and an assistant, "Help me choose".
- **The cart warns, the checkout stops.** People can try parts out, but "Place order" always checks again. If the check itself breaks, nobody can order ([decision 0001](docs/decisions/0001-where-the-fit-check-runs.md)).
- **The assistant suggests, the shop checks.** An AI model can invent a part or a price. So the shop checks every build and every dollar amount before the customer sees them. Two kinds of mistake can still get through; they are named in [decision 0002](docs/decisions/0002-where-the-assistant-lives.md).

## How we know that it works
- **Rules first.** The shop has 34 [written rules](docs/fsd.md) with examples. A [table](docs/traceability.md) leads from the wishes to the rules and their tests.
- **Tests.** 459 automatic tests pass. They use a false AI model, never the real one.
- **The assistant, with the real model.** We asked it 20 fixed questions; the goal is at least 18 right in every run. One of the first four runs had only 17. After one clearer instruction, three runs had 19, 18 and 20. No run showed a build that does not fit or a wrong price. Three runs are few: [the results](docs/plans/SHOP-68/results.md) say what they do not prove. The shop has changed since then, and we have not asked the questions again.

## One failure
We practised a release on a stand-in for the public shop, on our machine. The new parts list had no socket for any of its six motherboards. **This mistake was planted, as an exercise. What we did with it was not.** The shop took the gap as "we do not know", which does not stop an order, so a processor opened the checkout with a motherboard that it does not fit. All tests were green, because they read a different list. The automatic review had named the gap, but the person who released did not read it, and skipped the check on the test copy.

We went back to the version before. Now the import refuses a list with such a gap, and a test reads the same list as the release ([SHOP-46](docs/plans/SHOP-46/plan.md)). A value that is there but wrong would still get in.

## What is test data
- **Parts:** 31 real products. Names, technical data and 30 of the prices come from the makers' pages, read on 2026-12-27; one price is invented. [The list](data/parts.csv) has the source of each. We have no connection with the makers.
- **Stock:** invented, 50 of each part.
- **Customers, orders and the reviews in the 20 questions:** invented. Where our documents speak of customers or of "the public shop", it was practice.

## Who did what
- **Claude** wrote the code, the tests and the drafts of the documents, including this page. It also reviewed designs and code.
- **A person** decided what the shop must do, said yes or no to the plans, chose the design, agreed the 20 questions, judged the answers that a program cannot judge, and merged the changes.
- Product owner, architect, developer and tester in our documents are four roles of one person. The commits do not mark what Claude wrote.
- Three of Claude's instructions in `.claude/skills/` are borrowed; their licences are next to them.

## What is next
- The shop does not check whether the power supply has the right size for the case. Such a PC can still be ordered.
- Beginners do not know where to start on "Build your PC". We have not decided what to change.
- The assistant often leaves out our exact text when it is asked about a power supply.
- A first real release, by the steps in [release.md](docs/release.md).

## Try it
You need Python 3.12.

```sh
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py oscar_populate_countries --initial-only
python manage.py import_parts
python manage.py runserver
```

Then open http://127.0.0.1:8000/build-your-pc/. The assistant is off at the start and needs a key of your own; everything else works without it.

The project in one line per stage: [STORY.md](STORY.md).
