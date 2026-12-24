from django.core.management import call_command
from django.db import migrations

TABLE = 'byro_cache'  # the name used in settings.CACHES


def create(apps, schema_editor):
    call_command('createcachetable', TABLE, database=schema_editor.connection.alias, verbosity=0)


def drop(apps, schema_editor):
    schema_editor.execute(f'DROP TABLE IF EXISTS {TABLE}')


class Migration(migrations.Migration):
    """The table several gunicorn workers share rate limits and passed bot checks through. Unused with one worker."""

    dependencies = [('bryo', '0094_ticket_phone')]

    operations = [migrations.RunPython(create, drop)]
