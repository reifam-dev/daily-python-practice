"""Day 225 - Underwrite Endpoint.

Phase A ended with one validated domain model. The API's job is to expose
it, not to describe it a second time: DealIn IS the request body and
UnderwritingResult IS the response model, so the HTTP layer cannot drift
from the engine. That choice buys 422 for free - FastAPI validates the
body against the model before the handler runs, and a bad field comes
back as a machine-readable error with its location. Three rules follow.
Never catch ValidationError and answer 200 with an error payload, because
a client that checks the status code will treat rubbish as a result.
Always declare response_model, or computed fields such as
leverage_effect are silently dropped. And when reshaping the 422 body,
the field name is the LAST element of loc, not the first, which is always
"body". Note the 422 constant is written as a plain int: Starlette renamed
it, so the name is a moving target while the number is not - PCPP1 standard.
"""
from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from day224_underwriting_tool import DealIn, UnderwritingResult, underwrite

# Spelled as an int on purpose: Starlette renamed its 422 constant, and a
# module that hard-codes the name breaks on one side of that rename or the other.
HTTP_422_UNPROCESSABLE = 422

app = FastAPI(title="Underwriting API", version="1.0")


def field_path(loc: tuple[Any, ...]) -> str:
    """The field a validation error points at: the last element, never the first.

    loc for a body field is ("body", "price"); loc[0] is always "body", so
    reporting it tells the client nothing about what to fix.
    """
    parts = [str(part) for part in loc if part != "body"]
    return ".".join(parts) if parts else "body"


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Reshape 422 into a flat list of field, message pairs - still a 422."""
    return JSONResponse(
        status_code=HTTP_422_UNPROCESSABLE,
        content={
            "detail": "the deal could not be underwritten as submitted",
            "errors": [
                {"field": field_path(error["loc"]), "message": error["msg"]}
                for error in exc.errors()
            ],
        },
    )


@app.post("/underwrite", response_model=UnderwritingResult)
def underwrite_deal(deal: DealIn) -> UnderwritingResult:
    """Underwrite a deal. The body is the domain model, so validation is free."""
    return underwrite(deal)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness endpoint for container orchestration."""
    return {"status": "ok"}


SAMPLE_BODY: dict[str, Any] = {
    "name": "Riverside Estate",
    "price": "8000000",
    "hold_years": 5,
    "exit_cap_rate": "0.060",
    "ltv": "0.55",
    "debt_rate": "0.055",
    "leases": [
        {"tenant": "Acme Logistics", "sector": "logistics", "annual_rent": "250000"},
        {"tenant": "Beta Retail", "sector": "retail", "annual_rent": "180000", "void_months": 3},
        {"tenant": "Gamma Office", "sector": "office", "annual_rent": "120000", "void_months": 6},
    ],
}


if __name__ == "__main__":
    from fastapi.testclient import TestClient

    client = TestClient(app)

    ok = client.post("/underwrite", json=SAMPLE_BODY)
    print(f"valid request   -> {ok.status_code}")
    body = ok.json()
    print(f"  unlevered IRR   {body['unlevered_irr']:.2%}")
    print(f"  levered IRR     {body['levered_irr']:.2%}")
    print(f"  leverage_effect {body['leverage_effect']} (a computed field)")

    bad = dict(SAMPLE_BODY, price="-1", hold_years=99, exit_cap_rate="0")
    rejected = client.post("/underwrite", json=bad)
    print(f"invalid request -> {rejected.status_code}")
    for error in rejected.json()["errors"]:
        print(f"  {error['field']}: {error['message']}")

    missing = client.post("/underwrite", json={"name": "No Price"})
    print(f"missing fields  -> {missing.status_code}, "
          f"{len(missing.json()['errors'])} errors")

    print(f"health          -> {client.get('/health').json()}")