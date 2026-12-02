from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('laboratory', '0035_labtestrequest_lab_comment'),
    ]

    operations = [
        migrations.AddField(
            model_name='labtestrequestpanel',
            name='is_edited',
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name='LabResultEdit',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('previous_result', models.CharField(blank=True, max_length=45, null=True)),
                ('new_result', models.CharField(max_length=45)),
                ('reason', models.TextField()),
                ('edited_on', models.DateTimeField(auto_now_add=True)),
                ('edited_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='lab_result_edits', to=settings.AUTH_USER_MODEL)),
                ('panel', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='edits', to='laboratory.labtestrequestpanel')),
            ],
            options={
                'ordering': ['-edited_on', '-id'],
            },
        ),
    ]
