"""
Schema half of the functional revamp.

Three changes, in order:

1. Drop the Friends and Chat feature tables. Both were fully implemented on the
   server but had no UI, and the README no longer claims either feature.

2. Rebuild Occupancy. `occupant` was a OneToOneField(primary_key=True), which
   capped every user at a single occupancy row for all time -- so closing an old
   occupancy and creating a replacement raised a duplicate-key IntegrityError
   and room reassignment silently failed. It now has a surrogate primary key and
   a plain ForeignKey occupant, with a partial unique constraint enforcing at
   most one *active* (to_date IS NULL) occupancy per user. Existing occupancy
   rows are discarded: the table is dev-only demo data, re-creatable with
   `manage.py seed_demo`.

3. Drop Hostel.total_rooms, which was set by hand at creation and never
   reconciled with the Room rows. It is now a property counting them.
"""

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('api', '0001_initial'),
    ]

    operations = [
        # --- 1. Remove the Friends and Chat features -----------------------
        migrations.DeleteModel(name='Message'),
        migrations.DeleteModel(name='GroupChat'),
        migrations.DeleteModel(name='Chat'),
        migrations.DeleteModel(name='Friend'),
        migrations.DeleteModel(name='FriendRequest'),

        # --- 2. Rebuild Occupancy with a surrogate primary key -------------
        migrations.DeleteModel(name='Occupancy'),
        migrations.CreateModel(
            name='Occupancy',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True,
                                           serialize=False, verbose_name='ID')),
                ('from_date', models.DateField()),
                ('to_date', models.DateField(blank=True, null=True)),
                ('occupant', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='occupancies',
                    to=settings.AUTH_USER_MODEL)),
                ('room', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='occupants',
                    to='api.room')),
            ],
            options={
                'verbose_name_plural': 'Occupancies',
                'ordering': ['-from_date'],
            },
        ),
        migrations.AddConstraint(
            model_name='occupancy',
            constraint=models.UniqueConstraint(
                condition=models.Q(('to_date__isnull', True)),
                fields=('occupant',),
                name='unique_active_occupancy'),
        ),

        # --- 3. Hostel.total_rooms becomes a derived property --------------
        migrations.RemoveField(model_name='hostel', name='total_rooms'),

        # --- Housekeeping: model-level Meta / validator changes ------------
        migrations.AlterModelOptions(
            name='event',
            options={'ordering': ['date_time']},
        ),
        migrations.AlterField(
            model_name='event',
            name='date_time',
            field=models.DateTimeField(),
        ),
    ]
