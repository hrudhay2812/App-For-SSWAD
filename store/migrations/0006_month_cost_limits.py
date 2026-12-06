import django.core.validators
from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0005_order_orderline'),
    ]

    operations = [
        migrations.AlterField(
            model_name='month',
            name='driver_pay',
            field=models.DecimalField(decimal_places=2, default=Decimal('18'), max_digits=6, validators=[django.core.validators.MinValueValidator(Decimal('0'))]),
        ),
        migrations.AlterField(
            model_name='month',
            name='fuel_price',
            field=models.DecimalField(decimal_places=2, default=Decimal('3.20'), max_digits=5, validators=[django.core.validators.MinValueValidator(Decimal('0'))]),
        ),
        migrations.AlterField(
            model_name='month',
            name='loader_pay',
            field=models.DecimalField(decimal_places=2, default=Decimal('18'), max_digits=6, validators=[django.core.validators.MinValueValidator(Decimal('0'))]),
        ),
        migrations.AlterField(
            model_name='month',
            name='mpg',
            field=models.DecimalField(decimal_places=2, default=Decimal('16'), max_digits=5, validators=[django.core.validators.MinValueValidator(Decimal('0.1'))], verbose_name='Van MPG'),
        ),
    ]
