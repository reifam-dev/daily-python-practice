"""Day 226 - Persisting Deals and Scenarios.

A deal has many scenarios, which is a one-to-many relationship and three
traps. Session scope: an ORM object outlives its session, but its
UNLOADED relationships do not, so touching deal.scenarios after the
session closes raises DetachedInstanceError - the fix is to load what the
caller will need while the session is open, with selectinload, not to
keep the session open indefinitely. Loading strategy: lazy loading inside
a loop issues one query per row, the N+1 problem, which selectinload
turns into two queries whatever the row count. And select() returns Rows,
so .scalars() is what unwraps them into entities; .all() on its own hands
back tuples whose attributes do not exist. Tables are named uw_ to keep
this service's schema clear of the Day 99 and Day 100 tables - PCPP1
standard.
"""
from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal

from dotenv import load_dotenv
from sqlalchemy import ForeignKey, Numeric, String, create_engine, func, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    selectinload,
    sessionmaker,
)

load_dotenv()

_DATABASE_URL = os.environ.get("DATABASE_URL")
if not _DATABASE_URL:
    raise ValueError("DATABASE_URL not set - check your .env file")

_engine = create_engine(_DATABASE_URL)
_SessionLocal = sessionmaker(bind=_engine)


class Base(DeclarativeBase):
    """Declarative base for the underwriting service's own tables."""


class StoredDeal(Base):
    """A deal as persisted, with the scenarios run against it."""

    __tablename__ = "uw_deals"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    price: Mapped[Decimal] = mapped_column(Numeric(16, 2))
    scenarios: Mapped[list["StoredScenario"]] = relationship(
        back_populates="deal", cascade="all, delete-orphan"
    )


class StoredScenario(Base):
    """One scenario run against a deal."""

    __tablename__ = "uw_scenarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(50))
    exit_cap_rate: Mapped[Decimal] = mapped_column(Numeric(8, 4))
    unlevered_irr: Mapped[float]
    deal_id: Mapped[int] = mapped_column(ForeignKey("uw_deals.id"))
    deal: Mapped["StoredDeal"] = relationship(back_populates="scenarios")


Base.metadata.create_all(_engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    """One unit of work: commit on success, roll back on failure, always close."""
    session = _SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def save_deal(name: str, price: Decimal, scenarios: list[tuple[str, Decimal, float]]) -> int:
    """Persist a deal and its scenarios in one transaction, returning the new id."""
    with session_scope() as session:
        deal = StoredDeal(name=name, price=price)
        deal.scenarios = [
            StoredScenario(label=label, exit_cap_rate=cap_rate, unlevered_irr=irr)
            for label, cap_rate, irr in scenarios
        ]
        session.add(deal)
        session.flush()
        return deal.id


def load_deal_with_scenarios(deal_id: int) -> tuple[str, list[str]] | None:
    """Read a deal and its scenarios, eagerly, so the caller gets plain values.

    selectinload is what makes this safe after the session closes; returning
    the ORM objects themselves would hand the caller a detached instance.
    """
    with session_scope() as session:
        statement = (
            select(StoredDeal)
            .options(selectinload(StoredDeal.scenarios))
            .where(StoredDeal.id == deal_id)
        )
        deal = session.execute(statement).scalars().one_or_none()
        if deal is None:
            return None
        return deal.name, [
            f"{scenario.label} @ {scenario.exit_cap_rate} -> {scenario.unlevered_irr:.2%}"
            for scenario in sorted(deal.scenarios, key=lambda s: s.label)
        ]


def best_scenario_per_deal() -> list[tuple[str, str, float]]:
    """One query with a join, rather than one query per deal."""
    with session_scope() as session:
        statement = (
            select(StoredDeal.name, StoredScenario.label, StoredScenario.unlevered_irr)
            .join(StoredScenario, StoredScenario.deal_id == StoredDeal.id)
            .order_by(StoredDeal.name, StoredScenario.unlevered_irr.desc())
        )
        rows = session.execute(statement).all()
        best: dict[str, tuple[str, str, float]] = {}
        for name, label, irr in rows:
            best.setdefault(name, (name, label, irr))
        return list(best.values())


def deal_count() -> int:
    """Rows actually committed, which is the only proof a save worked."""
    with session_scope() as session:
        return session.execute(select(func.count()).select_from(StoredDeal)).scalar_one()


def _reset() -> None:
    """Drop and recreate, so the demo is repeatable."""
    Base.metadata.drop_all(_engine)
    Base.metadata.create_all(_engine)


if __name__ == "__main__":
    _reset()

    deal_id = save_deal(
        "Riverside Estate",
        Decimal("8000000.00"),
        [
            ("base", Decimal("0.0600"), 0.0466),
            ("upside", Decimal("0.0550"), 0.0612),
            ("downside", Decimal("0.0675"), 0.0281),
        ],
    )
    save_deal("Northgate Retail", Decimal("5200000.00"), [("base", Decimal("0.0700"), 0.0725)])
    print(f"committed deals: {deal_count()}")

    loaded = load_deal_with_scenarios(deal_id)
    if loaded is not None:
        name, lines = loaded
        print(f"{name}")
        for line in lines:
            print(f"  {line}")

    print(f"missing id returns {load_deal_with_scenarios(9999)}")

    for name, label, irr in best_scenario_per_deal():
        print(f"best for {name}: {label} at {irr:.2%}")

    with session_scope() as session:
        detached = session.execute(select(StoredDeal)).scalars().first()
    try:
        _ = detached.scenarios if detached else None
        print("relationship read after close: worked (it was already loaded)")
    except Exception as exc:
        print(f"Rejected: {type(exc).__name__} - a relationship needs the session")