# SHOP-47: The build page is easier for a beginner

**Status: only a plan, no code. The product owner must first answer the question under "Left to do".**

## Context
Three people who had never built a PC opened "Build your PC" and did not know where to start. The ticket asks to make it easier, but does not say what the customer should see.

What the page does today, read from the code:
- It opens with the list of processors, and no text says that this is a good place to start.
- Only one list is open at a time. The six things that a beginner sees together are the places under "Your build", all with "Still missing".
- No text says what a part is for. The lists show only data, such as "LGA1700, 117 W".
- After a choice the same list stays open. The customer must find the next place alone.

**Ticket and FSD:** R-06 has no text or example for a beginner. New text also needs a yes in two rules: the FSD holds the exact words that the customer reads, and R-15 asks for the same blocks as in the mockup. "Filled in any order" (R-06) must stay true.

## Steps
These are for the answer that I would choose, A. They start only after a yes.

1. **`docs/fsd.md`**: R-06 gets the texts and examples from "Left to do". **`docs/mockups/build-page.html`** gets the same two lines, so that R-15 stays true.

2. **`demoparts/tests/test_build.py`**, each test red first:
   - `test_r06_empty_page_says_where_to_start`
   - `test_r06_start_text_goes_after_the_first_choice` (and comes back after "Remove")
   - `test_r06_open_list_says_what_the_part_is_for` (all six places, exact texts)
   - `test_r06_places_can_still_be_filled_in_any_order` (the case first)

3. **`demoparts/build/parts.py`**: the six explanations, next to `PLACES`. **`demoparts/build/views.py`** passes on the one for the open place; `has_parts` is already there for the start text.

4. **`demoparts/templates/oscar/build/build_page.html`** and **`build.css`**: the start text under the title, the explanation under the heading of the open list. Neither uses the class `problem`: they are not warnings, and a laptop hides most texts with that class.

5. **`docs/traceability.md`** and **`docs/release-notes.md`**: the new tests and the change for customers.

## Verification
`python manage.py check`, `python manage.py test`. Then the empty page and all six lists in the running shop, at 1280 and at 390 pixels.

## Not in this ticket
- **Ready-made builds** and help for people who upgrade a PC: `docs/brd.md` keeps both out of version 1.0.
- **A fixed order of steps**: it would break "filled in any order" (R-06, B-1).
- **The fit checks and their texts** (R-01 to R-05).

## Left to do

### The question, for the product owner
**What should a beginner see on the build page that is not there today?**

| | What changes | For | Against |
|---|---|---|---|
| **A (my choice)** | One line says where to start, and one or two sentences in each list say what the part is for | Answers "where do I start" directly. No click works differently | A little more to read, also for people who know PCs |
| **B** | After a choice, the page opens the next missing place by itself | Leads through all six places | Changes what every click does. The customer no longer sees the list they chose from, so comparing parts takes an extra click |
| **C** | A and B together | The most help | Two changes at once: we would not know which one helped |

I would choose A, show it to beginners again, and do B as its own ticket if they still get lost after the first part.

### The texts for A, to approve or change
While no part is chosen, under the title:
- **"New to this? Start with the processor, then choose the other parts in any order. We tell you at once if two parts do not fit."**

In the open list, under its heading, always:
- Processor: **"The processor does the computing. It needs a motherboard with the same socket."**
- Motherboard: **"The motherboard connects all the parts. It needs the same socket as the processor and takes one type of memory."**
- Memory: **"The memory holds what the PC is working on. It must be the type that the motherboard takes."**
- Graphics card: **"The graphics card makes the picture on your screen. It must not be too long for the case."**
- Case: **"The case holds all the parts. The graphics card must fit into it."**
- Power supply: **"The power supply gives all the parts their power. It must be strong enough for the processor and the graphics card, with a reserve."**

Examples for R-06:
- Open the page with no part chosen: the start text is there, and the processor list with its explanation. Choose CPU-0101: the start text is gone. Click "Remove" next to it: the start text is back.
- Open the page and choose CASE-0502 first: it takes its place as before, and the start text is gone.

One thing to know: "if two parts do not fit" promises only the four checks of B-3. We do not check the motherboard against the case, so if that is too much of a promise, take the last sentence out.

### What ran
- **Nothing ran.** Every command failed before it started, also `git status`: `apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied`. So `manage.py check` and the tests have no result, and this plan comes only from reading the files.
- **Before this ticket starts again**, somebody must repair the sandbox on the computer that runs `.github/workflows/ticket.yml`. Otherwise Claude cannot run a test for any ticket there. The message says that the system does not let the sandbox make its own user namespace. I did not look for a way around it.
- No test was written, so no new test is red.

### What a person must look at
Nothing in the running shop yet: the shop has not changed.
