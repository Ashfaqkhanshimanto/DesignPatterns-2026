"""Migration smoke test: empty PostgreSQL database -> ``alembic upgrade head``.

Run from ``backend`` with the project virtual environment:

    python scripts/migration_smoke.py

The script connects to the PostgreSQL server from ``DATABASE_URL``, creates a
temporary empty database, runs the real Alembic migration chain against it,
prints the resulting revision, and drops the database again.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[1]
SMOKE_DATABASE = f"greenhouse_migration_smoke_{os.getpid()}"


def main() -> int:
    # Make ``src`` importable and resolve ``../.env`` from the backend folder.
    sys.path.insert(0, str(BACKEND_DIR / "src"))
    os.chdir(BACKEND_DIR)

    from infrastructure.settings import settings

    base_url = make_url(settings.database_url)
    smoke_url = base_url.set(database=SMOKE_DATABASE)
    admin_engine = create_engine(
        base_url.set(database="postgres"),
        isolation_level="AUTOCOMMIT",
    )

    with admin_engine.connect() as connection:
        connection.execute(
            text(f'DROP DATABASE IF EXISTS "{SMOKE_DATABASE}"')
        )
        connection.execute(
            text(f'CREATE DATABASE "{SMOKE_DATABASE}"')
        )

    print(f"Created empty database: {SMOKE_DATABASE}")

    try:
        environment = os.environ.copy()
        environment["DATABASE_URL"] = smoke_url.render_as_string(
            hide_password=False
        )

        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=BACKEND_DIR,
            env=environment,
            check=True,
        )

        engine = create_engine(smoke_url)

        try:
            with engine.connect() as connection:
                revision = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar_one()
                table_count = connection.execute(
                    text(
                        "SELECT COUNT(*) FROM information_schema.tables "
                        "WHERE table_schema = 'public'"
                    )
                ).scalar_one()
        finally:
            engine.dispose()

        print("alembic upgrade head: OK")
        print(f"Revision: {revision}")
        print(f"Public tables: {table_count}")

        return 0
    finally:
        with admin_engine.connect() as connection:
            connection.execute(
                text(f'DROP DATABASE IF EXISTS "{SMOKE_DATABASE}"')
            )

        admin_engine.dispose()

        print(f"Dropped database: {SMOKE_DATABASE}")


if __name__ == "__main__":
    raise SystemExit(main())
