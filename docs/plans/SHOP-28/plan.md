# SHOP-28: After a rename, the import keeps one menu category

## Context
`import_parts` finds a menu category by its name. After staff rename "Motherboards" to "Mainboards", the next import makes "Motherboards" again and puts the same six parts in it too. The same can happen to all six categories.

## Decisions

1. **The import recognises a renamed category by Oscar's `code` field.** It writes a fixed code such as `motherboard` on each category and looks for that code first.
   - The field already exists, is unique and was empty, so there is no migration.
   - The staff form doesn't show it, so a rename cannot change it. The `slug` is less safe: staff can edit it, and if they clear it, Oscar builds a new one from the new name.
   - **Shops without codes yet:** the first import takes the oldest category with the original slug or name (`motherboards` or "Motherboards") and gives it the code. A normal rename keeps the slug, so a category renamed before this fix is found too.

2. **In a shop that already has the second category, the import warns and deletes nothing.** It gives the code to the older category, which has the staff's name, and adds no parts to the second one. It then prints: `Category "Motherboards" looks like a copy of "Mainboards". If you do not need it, delete it on the staff pages.`
   - Deleting a category there does not delete its parts.
   - No automatic deletion, because the import cannot know whether staff now use the second category.
   - Until staff delete it, such a shop still shows the parts twice.

## Steps

1. **`demoparts/management/commands/import_parts.py`**
   - Find each category by code, then by the oldest matching slug or name, and otherwise create it. This replaces `create_from_breadcrumbs`.
   - Set the name only on creation, so the staff's name stays.
   - Print the warning once for each second category.

2. **`demoparts/tests/base.py`**: a helper that renames a category through the real staff page, like `rename_kind`.

3. **`demoparts/tests/test_import.py`**, each test counting the categories and their parts:
   - `test_r00_import_creates_six_categories_with_codes`
   - `test_r00_import_after_category_rename_keeps_one_category`: for all six, the staff's name stays and no part is in two categories
   - `test_r00_import_after_rename_with_cleared_slug_keeps_one_category`
   - `test_r00_first_import_with_codes_finds_a_renamed_category`: the codes are empty, as in a shop from before this fix
   - `test_r00_second_category_is_reported_and_not_deleted`: the older one gets the code, and importing again after the second is deleted does not bring it back

4. **`CLAUDE.md`**, "Catalogue import": one line saying that categories are found by `code` and keep the staff's name.

## Verification
Run the new rename test before the fix, to see it fail. Then `python manage.py check`, `python manage.py makemigrations --check --dry-run` and `python manage.py test`. Last, the ticket's example in a temporary copy with its own database and index: rename, import, and look at the menu and the category page. Then the copy with a second category already in it.

## Ticket and FSD
- They agree: no FSD rule covers menu categories, so the label R-00 is right and `docs/fsd.md` does not change.
- The development database has the six original categories and no second one, so it needs no repair. Its next import adds the codes.

## Not in this ticket
- **Renamed and slug also changed before the first import with this fix**: nothing recognisable is left, so that import would still make a second category. Running the import once after the update prevents this.
- **Parts that staff move to another category**: the import still puts them back in their own category too, as today.
- **The names of the kinds** (SHOP-9, done) and **the fit check**, which does not use categories.
