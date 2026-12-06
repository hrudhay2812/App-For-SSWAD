from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0003_month_warehouse'),
    ]

    operations = [
        migrations.AddField(
            model_name='profile',
            name='address',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='profile',
            name='latitude',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='profile',
            name='longitude',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='profile',
            name='miles',
            field=models.DecimalField(blank=True, decimal_places=1, help_text='One-way road miles from the warehouse', max_digits=6, null=True),
        ),
    ]
