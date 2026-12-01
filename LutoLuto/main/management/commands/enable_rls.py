from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = (
        "Enable Row Level Security on every table in the Supabase 'public' schema. "
        "Django connects as the 'postgres' role, which bypasses RLS, so the site keeps "
        "working, but Supabase's public REST API (anon key) can no longer read your tables. "
        "Run this after every 'migrate' that creates new tables."
    )

    def handle(self, *args, **options):
        if connection.vendor != "postgresql":
            raise CommandError("This command only works with PostgreSQL.")
        with connection.cursor() as cursor:
            cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
            tables = [row[0] for row in cursor.fetchall()]
            for table in tables:
                cursor.execute(
                    "ALTER TABLE public.%s ENABLE ROW LEVEL SECURITY"
                    % connection.ops.quote_name(table)
                )
                self.stdout.write(f"RLS enabled: {table}")
        self.stdout.write(self.style.SUCCESS(f"Done ({len(tables)} tables)."))
