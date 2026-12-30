# SHOP-18: The search finds parts by their kind and data

## Context
Today "AM5" finds nothing and "motherboard" finds no motherboard: the search reads one text for each part, and Oscar's template for that text has only the part number, the title and the description. After this ticket the text also has the name of the menu category, the socket and the memory type (R-28). The search page, its form and the search backend stay as they are.

## Decisions
- **We shadow Oscar's template `oscar/search/indexes/product/item_text.txt`; no fork of the search app.** Haystack loads it by name, and `demoparts` comes first in `INSTALLED_APPS`. The template has no blocks to extend, so ours repeats its three lines.
- **The name comes from the menu category, not from the kind (`ProductClass`).** R-28 says "the name of the kind in the menu". The index cuts words to their stem, so "motherboard" finds "Motherboards".
- **Socket and memory type are read through `object.attr`.** A product is indexed before its attributes are saved, and `attr` already has the new values then. A part without such a value adds nothing.

## Steps

1. **`demoparts/tests/test_search.py`** (new): asks the search page and compares the part numbers of all results, so a part that is missing, extra or there twice fails.
   *Proves:* R-28, all examples:
   - `test_r28_socket_finds_processors_and_motherboards` ("AM5" and "am5")
   - `test_r28_kind_finds_all_its_parts` ("motherboard" and "processor")
   - `test_r28_memory_type_finds_motherboards_and_memory` ("DDR4")
   - `test_r28_memory_type_and_kind_together` ("DDR4 motherboard")
   - `test_r28_name_and_part_number_as_before` ("ryzen" and "CPU-0101"); this one is already true today

   And one for "in the menu": `test_r28_kind_has_its_name_in_the_menu`, a category that staff renamed, after the next import.

2. **`demoparts/templates/oscar/search/indexes/product/item_text.txt`** (new): Oscar's three lines, then the category names, the socket and the memory type.

3. **`CLAUDE.md`**, "Search index": where the words come from, and that a renamed category needs `update_index`. "Templates": this one is a copy.

## Verification
`python manage.py check` and `python manage.py test`. In the running shop: `python manage.py update_index`, then the R-28 examples on the search page.

## Not in this ticket
- **Other data**, such as the form factor, the length or the power: R-28 names only the socket and the memory type.
- **The index right after staff rename a category.** The index does not follow categories today either; see "Left to do".

## Left to do
**Nothing was run. The code and the tests are written only from reading the code of Oscar, Haystack and Whoosh.** Every command, also `git status` and `true`, stopped before it started, because the sandbox could not start on this computer:

> apply-seccomp: write /proc/self/setgroups (nested userns is capability-restricted; caller must provide CAP_SYS_ADMIN): Permission denied

So these steps are open:
1. **Run `python manage.py check` and `python manage.py test`.** Checks runs all tests after "Approve workflows to run", but not `manage.py check` as a step of its own. No test is known to be red, and none is known to be green.
2. **See the new tests fail without the code.** Move `item_text.txt` away and run `python manage.py test demoparts.tests.test_search`. All should fail except `test_r28_name_and_part_number_as_before`, which is already true today.
3. **Look at the running shop.** After `python manage.py update_index`, search for the R-28 examples. An index made before this change finds nothing new until then; a build on Render makes a new one.
4. **Repair the sandbox of the ticket workflow**, or the next ticket ends the same way. The message says that the system does not give the sandbox the rights it needs. `ticket.yml` already turns off one Ubuntu setting for this (`kernel.apparmor_restrict_unprivileged_userns`); whether that step worked is in the log of the run. Not changed here, because it is in `.github/`.

**To know:** when staff rename a menu category, the search keeps the old name until the next `update_index` or import. R-28 has no example for this. I would leave it so: on Render, such a change is lost at the next sleep anyway.
