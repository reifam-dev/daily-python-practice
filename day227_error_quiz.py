"""Day 227 - Schema Migrations: Error Quiz. Find and fix three bugs."""
import tempfile
from pathlib import Path

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations

_DB = Path(tempfile.gettempdir()) / "day227_quiz.db"
_DB.unlink(missing_ok=True)
ENGINE = sa.create_engine(f"sqlite:///{_DB}")
VERSION_TABLE = "quiz_version"


def seed(table):
    with ENGINE.begin() as conn:
        conn.exec_driver_sql(f"DROP TABLE IF EXISTS {table}")
        conn.exec_driver_sql(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY, name VARCHAR(200))")
        conn.exec_driver_sql(f"INSERT INTO {table} (name) VALUES ('Riverside'), ('Northgate')")


def columns_of(table):
    return [column["name"] for column in sa.inspect(ENGINE).get_columns(table)]


def add_sector(table):
    with ENGINE.begin() as conn:
        op = Operations(MigrationContext.configure(conn))
        op.add_column(table, sa.Column("sector", sa.String(20), nullable=True))
        with op.batch_alter_table(table) as batch:
            batch.alter_column("sector", existing_type=sa.String(20), nullable=False)


def drop_sector(table):
    with ENGINE.begin() as conn:
        op = Operations(MigrationContext.configure(conn))
        with op.batch_alter_table(table) as batch:
            batch.alter_column("sector", existing_type=sa.String(20), nullable=True)


def ensure_version_table():
    with ENGINE.begin() as conn:
        conn.exec_driver_sql(
            f"CREATE TABLE IF NOT EXISTS {VERSION_TABLE} (revision_id VARCHAR(32) PRIMARY KEY)"
        )
        conn.exec_driver_sql(f"DELETE FROM {VERSION_TABLE}")


def applied():
    with ENGINE.begin() as conn:
        return [r[0] for r in conn.exec_driver_sql(
            f"SELECT revision_id FROM {VERSION_TABLE}").fetchall()]


def apply_once(table, revision_id):
    if revision_id in applied():
        return "skipped"
    with ENGINE.begin() as conn:
        op = Operations(MigrationContext.configure(conn))
        op.add_column(table, sa.Column("scenario_count", sa.Integer,
                                       nullable=False, server_default="0"))
    return "applied"


if __name__ == "__main__":
    seed("mig_a")
    try:
        add_sector("mig_a")
        with ENGINE.begin() as conn:
            rows = conn.exec_driver_sql("SELECT name, sector FROM mig_a").fetchall()
        print(f"sector backfilled: {[tuple(r) for r in rows]}")
    except sa.exc.IntegrityError as exc:
        print(f"Crashed adding sector: {type(exc).__name__}")

    seed("mig_b")
    with ENGINE.begin() as conn:
        op = Operations(MigrationContext.configure(conn))
        op.add_column("mig_b", sa.Column("sector", sa.String(20), nullable=True))
    drop_sector("mig_b")
    print(f"columns after downgrade: {columns_of('mig_b')}")

    seed("mig_c")
    ensure_version_table()
    first = apply_once("mig_c", "r2")
    try:
        second = apply_once("mig_c", "r2")
    except sa.exc.OperationalError:
        second = "crashed on re-apply"
    print(f"apply_once twice: {first}, then {second}")