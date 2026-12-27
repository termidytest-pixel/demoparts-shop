from django.db import migrations

CONDITION = 'demoparts.discount.models.FullSetCondition'
BENEFIT = 'demoparts.discount.models.FullSetBenefit'


def create_offer(apps, schema_editor):
    apps.get_model('offer', 'ConditionalOffer').objects.create(
        name='5% off for a full set',  # the customer reads it in the cart (R-31)
        slug='full-set',
        description=(
            'One part of each of the six kinds, and they all fit each other: '
            '5% off these parts.'),
        offer_type='Site',
        exclusive=True,
        max_basket_applications=1,
        condition=apps.get_model('offer', 'Condition').objects.create(
            proxy_class=CONDITION),
        benefit=apps.get_model('offer', 'Benefit').objects.create(
            proxy_class=BENEFIT))


def delete_offer(apps, schema_editor):
    # The offer goes with its condition and its benefit.
    apps.get_model('offer', 'Condition').objects.filter(proxy_class=CONDITION).delete()
    apps.get_model('offer', 'Benefit').objects.filter(proxy_class=BENEFIT).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('discount', '0001_full_set_classes'),
    ]

    operations = [
        migrations.RunPython(create_offer, delete_offer),
    ]
