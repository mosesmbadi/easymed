from django.db import migrations, models


class Migration(migrations.Migration):
    """Adds 'Partially paid'. Existing rows keep their status until their invoice next changes."""

    dependencies = [
        ('billing', '0019_accounttransfer'),
    ]

    operations = [
        migrations.AlterField(
            model_name='invoice',
            name='status',
            field=models.CharField(
                choices=[('pending', 'Unpaid'), ('partial', 'Partially paid'), ('paid', 'Paid')],
                default='pending', max_length=10),
        ),
    ]
