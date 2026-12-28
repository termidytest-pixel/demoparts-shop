"""Put the reviews that are online back to waiting (SHOP-69, R-29).

They went online before anybody checked them. Run update_index after this:
sorting by "Customer rating" reads the stars from the search index.
"""
from django.db import migrations

FOR_MODERATION, APPROVED = 0, 1


def put_back_to_waiting(apps, schema_editor):
    ProductReview = apps.get_model('reviews', 'ProductReview')
    Product = apps.get_model('catalogue', 'Product')
    ProductReview.objects.filter(status=APPROVED).update(status=FOR_MODERATION)
    # The stars count only approved reviews, and now there are none.
    Product.objects.exclude(rating=None).update(rating=None)


class Migration(migrations.Migration):
    dependencies = [
        ('reviews', '0005_productreview_code'),
        ('catalogue', '0032_category_exclude_from_menu_category_long_description'),
    ]

    operations = [
        # Undoing it does not put them online again.
        migrations.RunPython(put_back_to_waiting, migrations.RunPython.noop),
    ]
