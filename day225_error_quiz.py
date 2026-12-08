"""Day 225 - Underwrite Endpoint: Error Quiz. Find and fix three bugs."""
from decimal import Decimal

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, ConfigDict, Field, computed_field


class DealIn(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1)
    price: Decimal = Field(gt=0)
    hold_years: int = Field(ge=1, le=30)
    exit_cap_rate: Decimal = Field(gt=0)


class Result(BaseModel):
    deal_name: str
    exit_value: float
    unlevered_irr: float

    @computed_field
    @property
    def verdict(self) -> str:
        return "proceed" if self.unlevered_irr > 0.05 else "decline"


app = FastAPI()


def field_path(loc):
    return str(loc[0])


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=200,
        content={"errors": [{"field": field_path(e["loc"]), "message": e["msg"]}
                            for e in exc.errors()]},
    )


@app.post("/underwrite")
def underwrite_deal(deal: DealIn) -> dict:
    rent = float(deal.price) * 0.055
    exit_value = rent / float(deal.exit_cap_rate)
    return {
        "deal_name": deal.name,
        "exit_value": exit_value,
        "unlevered_irr": (exit_value / float(deal.price)) ** (1 / deal.hold_years) - 1,
    }


if __name__ == "__main__":
    client = TestClient(app)
    good = {"name": "Riverside", "price": "8000000", "hold_years": 5, "exit_cap_rate": "0.06"}

    ok = client.post("/underwrite", json=good)
    print(f"valid   -> {ok.status_code}, keys {sorted(ok.json())}")

    bad = client.post("/underwrite", json=dict(good, price="-1", exit_cap_rate="0"))
    print(f"invalid -> {bad.status_code}")
    print(f"fields  -> {[e['field'] for e in bad.json()['errors']]}")