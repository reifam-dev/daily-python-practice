"""Day 224 - Milestone: Underwriting Package with Tests.

Phase A's point was to turn Days 177-223 from a folder of modules into one
package with a single way in. This is that entry point, and it closes the
seams the integration demo exposed. There is ONE domain model, validated
and frozen, so nothing downstream invents its own dict shape. Money enters
as Decimal built from strings and is converted to float ONCE, here, at the
boundary of the cash-flow engine - which is where the arithmetic lives, and
where Decimal would be the wrong tool. Results come back as a named model,
never a positional tuple, so a caller cannot silently read levered_irr
where unlevered_irr was meant. The waterfall runs per period, from Day 218.
Everything is exercised by day224_underwriting_tool_test.py; the test
code lives there and nowhere near this file - PCPP1 standard.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field

from day178_npv_irr import irr
from day206_levered_returns import loan_balance, monthly_payment
from day218_waterfall_catchup import WaterfallTerms, run_waterfall

Sector = Literal["logistics", "retail", "office"]


class LeaseIn(BaseModel):
    """One lease as it arrives from a file or an API."""

    model_config = ConfigDict(frozen=True)

    tenant: str = Field(min_length=1)
    sector: Sector
    annual_rent: Decimal = Field(gt=0)
    void_months: int = Field(ge=0, le=12, default=0)


class DealIn(BaseModel):
    """The one domain model: every input the package needs, validated once."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1)
    price: Decimal = Field(gt=0)
    purchaser_costs_pct: Decimal = Field(ge=0, default=Decimal("0.068"))
    opex_pct: Decimal = Field(ge=0, lt=1, default=Decimal("0.10"))
    hold_years: int = Field(ge=1, le=30)
    exit_cap_rate: Decimal = Field(gt=0)
    selling_costs_pct: Decimal = Field(ge=0, default=Decimal("0.015"))
    ltv: Decimal = Field(ge=0, lt=1, default=Decimal("0"))
    debt_rate: Decimal = Field(ge=0, default=Decimal("0"))
    amort_years: int = Field(ge=1, le=40, default=25)
    pref_rate: Decimal = Field(ge=0, default=Decimal("0.08"))
    carry_pct: Decimal = Field(ge=0, lt=1, default=Decimal("0.20"))
    leases: tuple[LeaseIn, ...] = ()

    @computed_field  # type: ignore[prop-decorator]
    @property
    def acquisition_cost(self) -> Decimal:
        """Price plus purchaser's costs: the real day-0 outlay."""
        return self.price * (Decimal("1") + self.purchaser_costs_pct)

    @computed_field  # type: ignore[prop-decorator]
    @property
    def passing_rent(self) -> Decimal:
        """Contracted rent before voids or costs."""
        return sum((lease.annual_rent for lease in self.leases), Decimal("0"))


class UnderwritingResult(BaseModel):
    """Named results, so no caller has to remember a tuple's order."""

    model_config = ConfigDict(frozen=True)

    deal_name: str
    acquisition_cost: float
    year_one_noi: float
    exit_value: float
    unlevered_flows: tuple[float, ...]
    levered_flows: tuple[float, ...]
    unlevered_irr: float
    levered_irr: float
    lp_total: float
    gp_promote: float

    @computed_field  # type: ignore[prop-decorator]
    @property
    def leverage_effect(self) -> str:
        """Positive only when borrowing improved the equity return."""
        if self.levered_irr > self.unlevered_irr:
            return "positive"
        if self.levered_irr < self.unlevered_irr:
            return "negative"
        return "neutral"


def year_one_noi(deal: DealIn) -> float:
    """Rent net of voids and operating costs, converted to float ONCE, here."""
    collected = sum(
        float(lease.annual_rent) * (12 - lease.void_months) / 12 for lease in deal.leases
    )
    return collected * (1.0 - float(deal.opex_pct))


def stabilised_noi(deal: DealIn) -> float:
    """Rent net of operating costs with the voids let: the exit is valued on this."""
    return float(deal.passing_rent) * (1.0 - float(deal.opex_pct))


def build_unlevered_flows(deal: DealIn) -> list[float]:
    """Day 0 outlay, NOI each year (year 1 carries the voids), sale in the last year."""
    exit_value = stabilised_noi(deal) / float(deal.exit_cap_rate) * (
        1.0 - float(deal.selling_costs_pct)
    )
    flows = [-float(deal.acquisition_cost)]
    flows.append(year_one_noi(deal))
    flows.extend([stabilised_noi(deal)] * (deal.hold_years - 1))
    flows[-1] += exit_value
    return flows


def build_levered_flows(deal: DealIn, unlevered: list[float]) -> list[float]:
    """Equity flows: the loan reduces day 0, debt service each year, balance at exit."""
    loan = float(deal.price) * float(deal.ltv)
    if loan == 0.0:
        return list(unlevered)

    service = monthly_payment(loan, float(deal.debt_rate), deal.amort_years) * 12
    flows = list(unlevered)
    flows[0] += loan
    for year in range(1, deal.hold_years + 1):
        flows[year] -= service
    flows[-1] -= loan_balance(
        loan, float(deal.debt_rate), deal.amort_years, deal.hold_years * 12
    )
    return flows


def underwrite(deal: DealIn) -> UnderwritingResult:
    """The single way in: one validated model in, one named result out."""
    unlevered = build_unlevered_flows(deal)
    levered = build_levered_flows(deal, unlevered)

    equity_in = -levered[0]
    terms = WaterfallTerms(
        committed_capital=equity_in,
        pref_rate=float(deal.pref_rate),
        carry_pct=float(deal.carry_pct),
    )
    distributions = [max(0.0, flow) for flow in levered[1:]]
    splits = run_waterfall(terms, distributions)

    return UnderwritingResult(
        deal_name=deal.name,
        acquisition_cost=float(deal.acquisition_cost),
        year_one_noi=year_one_noi(deal),
        exit_value=stabilised_noi(deal) / float(deal.exit_cap_rate)
        * (1.0 - float(deal.selling_costs_pct)),
        unlevered_flows=tuple(unlevered),
        levered_flows=tuple(levered),
        unlevered_irr=irr(unlevered, low=-0.9, high=2.0),
        levered_irr=irr(levered, low=-0.9, high=2.0),
        lp_total=sum(split.lp_total for split in splits),
        gp_promote=sum(split.gp_total for split in splits),
    )


SAMPLE_DEAL = DealIn(
    name="Riverside Estate",
    price=Decimal("8000000"),
    hold_years=5,
    exit_cap_rate=Decimal("0.060"),
    ltv=Decimal("0.55"),
    debt_rate=Decimal("0.055"),
    leases=(
        LeaseIn(tenant="Acme Logistics", sector="logistics", annual_rent=Decimal("250000")),
        LeaseIn(tenant="Beta Retail", sector="retail", annual_rent=Decimal("180000"), void_months=3),
        LeaseIn(tenant="Gamma Office", sector="office", annual_rent=Decimal("120000"), void_months=6),
    ),
)


if __name__ == "__main__":
    result = underwrite(SAMPLE_DEAL)
    print(f"{result.deal_name}")
    print(f"  acquisition cost  GBP {result.acquisition_cost:>12,.0f}")
    print(f"  passing rent      GBP {float(SAMPLE_DEAL.passing_rent):>12,.0f}")
    print(f"  year 1 NOI        GBP {result.year_one_noi:>12,.0f}")
    print(f"  exit value        GBP {result.exit_value:>12,.0f}")
    print(f"  unlevered IRR     {result.unlevered_irr:>15.2%}")
    print(f"  levered IRR       {result.levered_irr:>15.2%}")
    print(f"  leverage          {result.leverage_effect:>15s}")
    print(f"  LP total          GBP {result.lp_total:>12,.0f}")
    print(f"  GP promote        GBP {result.gp_promote:>12,.0f}")
    print(f"  unlevered flows   {[round(flow) for flow in result.unlevered_flows]}")
    print(f"  levered flows     {[round(flow) for flow in result.levered_flows]}")