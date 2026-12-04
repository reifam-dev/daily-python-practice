"""Day 222 - Underwriting Memo Rendering.

The memo is the deliverable, so rendering it must be dull and predictable.
string.Template is the right size of tool: $placeholders, no expressions,
no loops, no imports inside the template. That forces the discipline the
topic is about - all formatting happens BEFORE substitution, so the
template never decides anything and the same numbers render the same way
everywhere. Two details bite. substitute() raises KeyError when a
placeholder has no value, while safe_substitute() leaves the raw
$placeholder sitting in the finished memo: for a document going to an
investment committee, failing loudly is the correct behaviour. And a
literal dollar or pound sign next to a digit must be escaped as $$, or
Template reads it as a placeholder - PCPP1 standard.
"""
from __future__ import annotations

from dataclasses import dataclass
from string import Template

MEMO = Template(
    """## Screening memo: $deal_name

Price:            $price
Acquisition cost: $acquisition_cost
Passing rent:     $passing_rent
Net initial yield: $net_initial_yield
Exit cap rate:    $exit_cap_rate
Unlevered IRR:    $unlevered_irr
Levered IRR:      $levered_irr
Leverage:         $leverage_effect

Fees quoted in $$ are net of VAT.
"""
)


@dataclass(frozen=True)
class MemoInputs:
    """The raw results, still numbers; the renderer turns them into strings."""

    deal_name: str
    price: float
    acquisition_cost: float
    passing_rent: float
    net_initial_yield: float
    exit_cap_rate: float
    unlevered_irr: float
    levered_irr: float


def to_fields(results: MemoInputs) -> dict[str, str]:
    """Every value formatted here, so the template holds no logic at all."""
    return {
        "deal_name": results.deal_name,
        "price": f"GBP {results.price:,.0f}",
        "acquisition_cost": f"GBP {results.acquisition_cost:,.0f}",
        "passing_rent": f"GBP {results.passing_rent:,.0f}",
        "net_initial_yield": f"{results.net_initial_yield:.2%}",
        "exit_cap_rate": f"{results.exit_cap_rate:.2%}",
        "unlevered_irr": f"{results.unlevered_irr:.2%}",
        "levered_irr": f"{results.levered_irr:.2%}",
        "leverage_effect": "positive" if results.levered_irr > results.unlevered_irr else "negative",
    }


def render(results: MemoInputs, template: Template = MEMO) -> str:
    """Render the memo, failing loudly if any placeholder has no value."""
    return template.substitute(to_fields(results))


def missing_placeholders(fields: dict[str, str], template: Template = MEMO) -> list[str]:
    """Which placeholders the fields do not cover, checked before rendering."""
    return sorted(set(template.get_identifiers()) - set(fields))


if __name__ == "__main__":
    results = MemoInputs(
        deal_name="Riverside Estate",
        price=8_000_000.0,
        acquisition_cost=8_544_000.0,
        passing_rent=430_000.0,
        net_initial_yield=0.0503,
        exit_cap_rate=0.0600,
        unlevered_irr=0.0763,
        levered_irr=0.0712,
    )
    print(render(results))

    fields = to_fields(results)
    print(f"missing before render: {missing_placeholders(fields)}")

    del fields["levered_irr"]
    print(f"missing after deletion: {missing_placeholders(fields)}")
    try:
        MEMO.substitute(fields)
    except KeyError as exc:
        print(f"Rejected: no value for {exc}")
    print(f"safe_substitute leaves: {'$levered_irr' in MEMO.safe_substitute(fields)}")