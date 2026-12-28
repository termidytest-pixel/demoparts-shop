# SHOP-18: The search finds parts by their kind and data

## Context
The search reads one text per part, and Oscar fills it with the part number, the title and the description. After this ticket the text also has the kind's name in the menu, the socket and the memory type (R-28), so "AM5" and "motherboard" find parts.

## Decisions

1. **We override Oscar's template for that text**, `oscar/search/indexes/product/item_text.txt`. No forked search app, no new index field. Large and small letters, "motherboard" for "Motherboards", all words of a search together, and each part once: the index does this already for the text.
2. **The kind's name is the name of the part's menu categories**, as R-28 says "in the menu", not the name of the product class. Staff can change each of them separately.
3. **A renamed category updates its parts in the index.** Today only saving a product does. Without this, the search would know the old menu name until the next import. Haystack has a place for it: `HAYSTACK_SIGNAL_PROCESSOR`.

## Steps

1. **`demoparts/tests/test_search.py`** (new), through the search page. Each compares the full list of part numbers, so a part that is too much, missing or there twice fails:
   - `test_r28_socket_finds_its_parts`: "AM5" and "am5"
   - `test_r28_kind_finds_its_parts`: "motherboard" and "processor"
   - `test_r28_memory_type_finds_its_parts`: "DDR4"
   - `test_r28_memory_type_and_kind_together`: "DDR4 motherboard"
   - `test_r28_name_and_part_number_as_before`: "ryzen" and "CPU-0101"; green before the change too
   - `test_r28_renamed_category_is_found_by_its_new_name`
   - `test_r28_unknown_value_is_not_a_word`: a part without a socket is not found by "None"
2. **`demoparts/templates/oscar/search/indexes/product/item_text.txt`** (new): Oscar's three lines, the categories, the socket and the memory type.
3. **`demoparts/search_backend.py`** and **`demoparts/settings.py`**: the signal processor of decision 3.
4. **`CLAUDE.md`**: the search index part, and the example setting that is no longer only in Oscar's `defaults.py`.

## Verification
`python manage.py check` and all tests. No model changes, so there is no migration to look for.

## Not in this ticket
- **Other data**, such as form factor or length: R-28 does not name them.
- **A new part that staff add on the staff pages**: Oscar saves its category after the part, so the index misses the category until the part is saved again or `update_index` runs. The category page has the same gap today.

## Left to do
**What I ran**
- The new tests before the code: 6 of 7 red, as expected; `test_r28_name_and_part_number_as_before` was green. With the template alone, only the renamed category was still red.
- After the change: `manage.py check` finds nothing, and all 189 tests are green (182 old, 7 new), run in four groups by test file. No test is red.
- Not run: `makemigrations --check`, because `CLAUDE.md` asks for a question first; and the running shop, because this copy has no database.

**What a person must do**
1. In every shop that already has an index, run `python manage.py update_index` once after the update. Until then "AM5" and "motherboard" still find nothing.
2. In the running shop, search for "AM5", "motherboard" and "DDR4 motherboard", and compare with R-28.
3. On the staff pages, rename "Motherboards" and search for the new name: the six motherboards are there at once. Then change the name back.
