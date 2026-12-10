"""Day 227 - Schema Migrations.

A migration runs against a table that already holds rows, which is what
makes it different from create_all. Three rules. Adding a NOT NULL column
in one step fails on a populated table, so the safe shape is expand,
backfill, contract: add it nullable, fill every row, then tighten the
constraint - three reversible steps instead of one that cannot run. Every
upgrade needs a downgrade that actually reverses it, and the only way to
know is to run upgrade, downgrade and compare the columns. And a data
migration addresses the table as it was AT THAT REVISION, with
sa.table() and sa.column() literals, never the application's ORM model:
the model keeps moving and an old migration that imports it breaks the
moment a field is renamed - PCPP1 standard.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import sqlalchemy as sa
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import Connection, Engine

VERSION_TABLE = "uw_schema_version"

# The table as it is at this revision, pinned here on purpose. A migration
# that imports the live ORM model breaks when that model is next renamed.
deals_at_r1 = sa.table(
    "mig_deals",
    sa.column("id", sa.Integer),
    sa.column("name", sa.String),
    sa.column("sector", sa.String),
)


@dataclass(frozen=True)
class Revision:
    """One migration: an id, a way forward and a way back."""

    revision_id: str
    description: str
    upgrade: Callable[[Operations, Connection], None]
    downgrade: Callable[[Operations, Connection], None]


def _upgrade_add_sector(op: Operations, conn: Connection) -> None:
    """Expand, backfill, contract - the only shape that works on live rows."""
    op.add_column("mig_deals", sa.Column("sector", sa.String(20), nullable=True))
    conn.execute(
        deals_at_r1.update().where(deals_at_r1.c.sector.is_(None)).values(sector="logistics")
    )
    with op.batch_alter_table("mig_deals") as batch:
        batch.alter_column("sector", existing_type=sa.String(20), nullable=False)


def _downgrade_add_sector(op: Operations, conn: Connection) -> None:
    """Reverses the column, not merely the constraint."""
    with op.batch_alter_table("mig_deals") as batch:
        batch.drop_column("sector")


def _upgrade_add_scenario_count(op: Operations, conn: Connection) -> None:
    """A server_default lets a NOT NULL column be added in one step."""
    op.add_column(
        "mig_deals",
        sa.Column("scenario_count", sa.Integer, nullable=False, server_default="0"),
    )


def _downgrade_add_scenario_count(op: Operations, conn: Connection) -> None:
    with op.batch_alter_table("mig_deals") as batch:
        batch.drop_column("scenario_count")


REVISIONS: tuple[Revision, ...] = (
    Revision("r1", "add sector, not null, backfilled", _upgrade_add_sector, _downgrade_add_sector),
    Revision(
        "r2",
        "add scenario_count with a server default",
        _upgrade_add_scenario_count,
        _downgrade_add_scenario_count,
    ),
)


def _ensure_version_table(conn: Connection) -> None:
    conn.exec_driver_sql(
        f"CREATE TABLE IF NOT EXISTS {VERSION_TABLE} (revision_id VARCHAR(32) PRIMARY KEY)"
    )


def applied_revisions(engine: Engine) -> list[str]:
    """Which revisions this database has already seen."""
    with engine.begin() as conn:
        _ensure_version_table(conn)
        rows = conn.exec_driver_sql(
            f"SELECT revision_id FROM {VERSION_TABLE} ORDER BY revision_id"
        ).fetchall()
    return [row[0] for row in rows]


def columns_of(engine: Engine, table: str) -> list[str]:
    """The live column names, which is how a downgrade is proved."""
    return [column["name"] for column in sa.inspect(engine).get_columns(table)]


def upgrade(engine: Engine, target: str | None = None) -> list[str]:
    """Apply every pending revision up to and including target, in order."""
    done = set(applied_revisions(engine))
    applied = []
    for revision in REVISIONS:
        if revision.revision_id in done:
            continue
        with engine.begin() as conn:
            op = Operations(MigrationContext.configure(conn))
            revision.upgrade(op, conn)
            conn.exec_driver_sql(
                f"INSERT INTO {VERSION_TABLE} (revision_id) VALUES ('{revision.revision_id}')"
            )
        applied.append(revision.revision_id)
        if revision.revision_id == target:
            break
    return applied


def downgrade(engine: Engine, steps: int = 1) -> list[str]:
    """Revert the most recent revisions, newest first."""
    done = applied_revisions(engine)
    reverted = []
    for revision in reversed(REVISIONS):
        if steps <= 0:
            break
        if revision.revision_id not in done:
            continue
        with engine.begin() as conn:
            op = Operations(MigrationContext.configure(conn))
            revision.downgrade(op, conn)
            conn.exec_driver_sql(
                f"DELETE FROM {VERSION_TABLE} WHERE revision_id = '{revision.revision_id}'"
            )
        reverted.append(revision.revision_id)
        steps -= 1
    return reverted


def _seed(engine: Engine) -> None:
    with engine.begin() as conn:
        conn.exec_driver_sql("DROP TABLE IF EXISTS mig_deals")
        conn.exec_driver_sql(f"DROP TABLE IF EXISTS {VERSION_TABLE}")
        conn.exec_driver_sql(
            "CREATE TABLE mig_deals (id INTEGER PRIMARY KEY, name VARCHAR(200))"
        )
        conn.exec_driver_sql(
            "INSERT INTO mig_deals (name) VALUES ('Riverside Estate'), ('Northgate Retail')"
        )


if __name__ == "__main__":
    engine = sa.create_engine("sqlite:////tmp/day227_migrations.db")
    _seed(engine)
    print(f"before:          {columns_of(engine, 'mig_deals')}")

    with engine.begin() as conn:
        op = Operations(MigrationContext.configure(conn))
        try:
            op.add_column("mig_deals", sa.Column("sector", sa.String(20), nullable=False))
            print("one-step NOT NULL add: succeeded")
        except sa.exc.OperationalError as exc:
            print(f"one-step NOT NULL add rejected: {str(exc.orig).strip()}")

    print(f"applied:         {upgrade(engine)}")
    print(f"after upgrade:   {columns_of(engine, 'mig_deals')}")

    with engine.begin() as conn:
        rows = conn.exec_driver_sql("SELECT name, sector, scenario_count FROM mig_deals").fetchall()
    print(f"backfilled rows: {[tuple(row) for row in rows]}")

    print(f"reverted:        {downgrade(engine, steps=2)}")
    print(f"after downgrade: {columns_of(engine, 'mig_deals')}")
    print(f"version table:   {applied_revisions(engine)}")