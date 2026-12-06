from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Item',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('picture', models.CharField(default='box.png', help_text='File name in static/img/items', max_length=100)),
                ('unit', models.CharField(max_length=50)),
                ('store_price', models.DecimalField(decimal_places=2, max_digits=8)),
                ('wholesale_price', models.DecimalField(decimal_places=2, max_digits=8)),
                ('weight', models.DecimalField(decimal_places=2, help_text='Pounds per unit', max_digits=6)),
                ('load_minutes', models.DecimalField(decimal_places=2, max_digits=5)),
                ('carry_minutes', models.DecimalField(decimal_places=2, max_digits=5)),
                ('shipping', models.DecimalField(decimal_places=2, default=0, help_text='Wholesaler shipping per unit', max_digits=8)),
                ('expected_qty', models.PositiveIntegerField(default=10, help_text='Expected units this month, used for the van weight')),
                ('depot_stock', models.PositiveIntegerField(default=0)),
                ('wholesaler_stock', models.PositiveIntegerField(default=0)),
                ('cancellable', models.BooleanField(default=True)),
                ('active', models.BooleanField(default=True)),
            ],
        ),
    ]
