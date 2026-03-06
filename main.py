import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(
    title="Verisma Demo Lookup API",
    description="Mock patient-record lookup for the Verisma Block Agent demo.",
    version="1.0.0",
)

# ---------------------------------------------------------------------------
# Demo data -- three patients covering every agent flow path
# ---------------------------------------------------------------------------

RECORDS = [
    # Patient 1 – single record
    {
        "first_name": "Sarah",
        "last_name": "Mitchell",
        "date_of_birth": "03/15/1985",
        "invoice_id": "1005200-35100",
        "facility_name": "Memorial Regional Hospital",
        "request_date": "11/01/2025",
        "status": "In Process",
        "status_message": (
            "Your request is currently in process. "
            "Please allow 5 to 7 business days for completion."
        ),
    },
    # Patient 2 – two records under different facilities
    {
        "first_name": "James",
        "last_name": "Rodriguez",
        "date_of_birth": "10/22/1975",
        "invoice_id": "1006300-38200",
        "facility_name": "Sunrise Medical Center",
        "request_date": "08/15/2025",
        "status": "Completed",
        "status_message": "Your records have been sent to the requester.",
    },
    {
        "first_name": "James",
        "last_name": "Rodriguez",
        "date_of_birth": "10/22/1975",
        "invoice_id": "1006300-40100",
        "facility_name": "Lakewood Community Hospital",
        "request_date": "10/20/2025",
        "status": "In Process",
        "status_message": (
            "Your request is currently in process. "
            "Please allow 5 to 7 business days for completion."
        ),
    },
    # Patient 3 – three records, same facility, different request dates
    {
        "first_name": "Henry",
        "last_name": "Pirtle",
        "date_of_birth": "07/04/1960",
        "invoice_id": "1007474-37503",
        "facility_name": "West Tennessee Healthcare - Hospitals",
        "request_date": "09/08/2025",
        "status": "Archived",
        "status_message": (
            "Your request has been archived. "
            "The records were previously sent to the requester."
        ),
    },
    {
        "first_name": "Henry",
        "last_name": "Pirtle",
        "date_of_birth": "07/04/1960",
        "invoice_id": "1007474-41902",
        "facility_name": "West Tennessee Healthcare - Hospitals",
        "request_date": "12/15/2025",
        "status": "Canceled",
        "status_message": (
            "This request has been canceled. "
            "Please contact us if you need to submit a new request."
        ),
    },
    {
        "first_name": "Henry",
        "last_name": "Pirtle",
        "date_of_birth": "07/04/1960",
        "invoice_id": "1007474-42434",
        "facility_name": "West Tennessee Healthcare - Hospitals",
        "request_date": "01/03/2026",
        "status": "Archived",
        "status_message": (
            "Your request has been archived. "
            "The records were previously sent to the requester."
        ),
    },
]


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class LookupRequest(BaseModel):
    date_of_birth: str
    first_name: str
    last_name: str
    facility_name: Optional[str] = None
    request_date: Optional[str] = None


class RecordOut(BaseModel):
    invoice_id: str
    facility_name: str
    request_date: str
    status: str
    status_message: str


class LookupResponse(BaseModel):
    count: int
    result_type: str
    records: list[RecordOut]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _normalize(value: str) -> str:
    return value.strip().lower()


def _name_matches(record_val: str, input_val: str) -> bool:
    return _normalize(record_val) == _normalize(input_val)


def _facility_matches(record_facility: str, input_facility: str) -> bool:
    """Partial, case-insensitive match so callers can say a shortened name."""
    return _normalize(input_facility) in _normalize(record_facility)


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

@app.post("/api/v1/lookup", response_model=LookupResponse)
def lookup(req: LookupRequest):
    matches = [
        r
        for r in RECORDS
        if r["date_of_birth"] == req.date_of_birth
        and _name_matches(r["first_name"], req.first_name)
        and _name_matches(r["last_name"], req.last_name)
    ]

    if req.facility_name:
        matches = [
            r for r in matches if _facility_matches(r["facility_name"], req.facility_name)
        ]

    if req.request_date:
        matches = [r for r in matches if r["request_date"] == req.request_date]

    count = len(matches)
    if count == 0:
        result_type = "no_results"
    elif count == 1:
        result_type = "single_result"
    else:
        result_type = "multiple_results"

    return LookupResponse(
        count=count,
        result_type=result_type,
        records=[
            RecordOut(
                invoice_id=r["invoice_id"],
                facility_name=r["facility_name"],
                request_date=r["request_date"],
                status=r["status"],
                status_message=r["status_message"],
            )
            for r in matches
        ],
    )


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
