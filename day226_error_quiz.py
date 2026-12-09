"""Day 226 - Persisting Deals and Scenarios: Error Quiz. Find and fix three bugs."""
import tempfile
from pathlib import Path

from sqlalchemy import ForeignKey, String, create_engine, func, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    sessionmaker,
)

_DB = Path(tempfile.gettempdir()) / "day226_quiz.db"
_DB.unlink(missing_ok=True)
_engine = create_engine(f"sqlite:///{_DB}")
_SessionLocal = sessionmaker(bind=_engine)


class Base(DeclarativeBase):
    pass


class StoredDeal(Base):
    __tablename__ = "quiz_deals"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    scenarios: Mapped[list["StoredScenario"]] = relationship(back_populates="deal")


class StoredScenario(Base):
    __tablename__ = "quiz_scenarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(50))
    deal_id: Mapped[int] = mapped_column(ForeignKey("quiz_deals.id"))
    deal: Mapped["StoredDeal"] = relationship(back_populates="scenarios")


Base.metadata.create_all(_engine)


def seed(name, labels):
    """Correct on purpose: the quiz needs data to exist before you start."""
    with Session(_engine) as session:
        deal = StoredDeal(name=name)
        deal.scenarios = [StoredScenario(label=label) for label in labels]
        session.add(deal)
        session.commit()


def save_deal(name, labels):
    session = _SessionLocal()
    deal = StoredDeal(name=name)
    deal.scenarios = [StoredScenario(label=label) for label in labels]
    session.add(deal)
    session.close()


def deal_count():
    with Session(_engine) as session:
        return session.execute(select(func.count()).select_from(StoredDeal)).scalar_one()


def all_deal_names():
    with Session(_engine) as session:
        deals = session.execute(select(StoredDeal)).all()
        return [deal.name for deal in deals]


def first_deal_scenarios():
    with Session(_engine) as session:
        deal = session.execute(select(StoredDeal)).scalars().first()
    return [scenario.label for scenario in deal.scenarios] if deal else []


if __name__ == "__main__":
    seed("Riverside Estate", ["base", "upside", "downside"])
    seed("Northgate Retail", ["base"])
    before = deal_count()

    save_deal("Eastside Industrial", ["base"])
    print(f"deals before {before}, after save_deal {deal_count()}")

    try:
        print(f"deal names: {all_deal_names()}")
    except AttributeError as exc:
        print(f"Crashed on names: {type(exc).__name__}")

    try:
        print(f"first deal scenarios: {first_deal_scenarios()}")
    except Exception as exc:
        print(f"Crashed on scenarios: {type(exc).__name__}")