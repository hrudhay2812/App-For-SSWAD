from decimal import Decimal
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0002_item'),
    ]

    operations = [
        migrations.CreateModel(
            name='Month',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('start', models.DateField(unique=True)),
                ('fuel_price', models.DecimalField(decimal_places=2, default=Decimal('3.20'), max_digits=5)),
                ('mpg', models.DecimalField(decimal_places=2, default=Decimal('16'), max_digits=5, verbose_name='Van MPG')),
                ('loader_pay', models.DecimalField(decimal_places=2, default=Decimal('18'), max_digits=6)),
                ('driver_pay', models.DecimalField(decimal_places=2, default=Decimal('18'), max_digits=6)),
                ('closed', models.BooleanField(default=False)),
            ],
        ),
        migrations.CreateModel(
            name='Warehouse',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('address', models.CharField(max_length=200)),
                ('latitude', models.FloatField()),
                ('longitude', models.FloatField()),
            ],
        ),
    ]
