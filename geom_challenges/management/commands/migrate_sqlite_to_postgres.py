import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.utils.dateparse import parse_datetime


class Command(BaseCommand):
    help = "Copy challenge and Django session records from data/db.sqlite3 into PostgreSQL."

    def add_arguments(self, parser):
        parser.add_argument(
            "--sqlite",
            default="data/db.sqlite3",
            help="Path to the legacy SQLite database.",
        )

    def handle(self, *args, **options):
        sqlite_path = Path(options["sqlite"])
        if not sqlite_path.is_absolute():
            sqlite_path = Path(__file__).resolve().parents[3] / sqlite_path

        if not sqlite_path.exists():
            raise CommandError(f"SQLite database not found: {sqlite_path}")

        if connection.vendor != "postgresql":
            raise CommandError("The active Django database is not PostgreSQL.")

        source = sqlite3.connect(sqlite_path)
        source.row_factory = sqlite3.Row

        try:
            challenge_rows = list(source.execute(
                "SELECT id, prompt, status, correct_answer, image_file, image_url "
                "FROM geom_challenges_imagetask"
            ))
            session_rows = list(source.execute(
                "SELECT session_key, session_data, expire_date FROM django_session"
            ))
        except sqlite3.DatabaseError as exc:
            raise CommandError(f"Could not read the legacy SQLite database: {exc}") from exc
        finally:
            source.close()

        challenge_count = 0
        session_count = 0

        with connection.cursor() as cursor:
            for row in challenge_rows:
                cursor.execute(
                    """
                    INSERT INTO geom_challenges_imagetask
                        (id, prompt, status, correct_answer, image_file, image_url)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (id) DO NOTHING
                    """,
                    (
                        row["id"],
                        row["prompt"],
                        row["status"],
                        row["correct_answer"],
                        row["image_file"] or "",
                        row["image_url"] or "",
                    ),
                )
                challenge_count += cursor.rowcount

            for row in session_rows:
                expire_date = parse_datetime(row["expire_date"])
                if expire_date is None:
                    raise CommandError(
                        f"Invalid expiration date in legacy session {row['session_key']}."
                    )

                cursor.execute(
                    """
                    INSERT INTO django_session
                        (session_key, session_data, expire_date)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (session_key) DO NOTHING
                    """,
                    (row["session_key"], row["session_data"], expire_date),
                )
                session_count += cursor.rowcount

        self.stdout.write(
            self.style.SUCCESS(
                f"Migrated {challenge_count} challenges and {session_count} sessions."
            )
        )
