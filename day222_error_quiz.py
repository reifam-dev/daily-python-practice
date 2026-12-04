"""Day 222 - Underwriting Memo Rendering: Error Quiz. Find and fix three bugs."""
from string import Template

MEMO = Template(
    """Deal:          $deal_name
Net initial yield: $net_initial_yield
Levered IRR:       $levered_irr
Leverage:          $leverage_effect
"""
)


def to_fields(deal_name, net_initial_yield, unlevered_irr, levered_irr):
    return {
        "deal_name": deal_name,
        "net_initial_yield": net_initial_yield,
        "levered_irr": f"{levered_irr:.2%}",
        "leverage_effect": "positive" if levered_irr < unlevered_irr else "negative",
    }


def missing_placeholders(fields, template=MEMO):
    return sorted(set(fields) - set(template.get_identifiers()))


if __name__ == "__main__":
    fields = to_fields("Riverside Estate", 0.0503, 0.0763, 0.0712)

    print(MEMO.substitute(fields).strip())

    short = dict(fields)
    del short["levered_irr"]
    print(f"missing: {missing_placeholders(short)}")