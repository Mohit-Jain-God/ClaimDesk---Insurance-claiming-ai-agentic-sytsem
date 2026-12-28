"""Read-only fixtures. Campus v1, clauses M1, T1, B1 and B2."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import Field

from . import benefits
from .benefits import Contract, Plan, Provider

router = APIRouter(prefix="/mock")
NAMES = {
    "M101": "Priya",
    "M102": "Aarav",
    "M103": "Zoya",
    "M104": "Noor",
    "M105": "Ravi",
    "M106": "Sana",
    "M107": "Uma",
    "M108": "Vik",
    "M109": "Mira",
    "M110": "Anil",
    "M111": "Lata",
    "M112": "Jai",
}
EMPLOYER = {key: ("cedar" if i % 2 == 0 else "harbour") for i, key in enumerate(NAMES)}
LABEL = {"cedar": "Cedar Health", "harbour": "Harbour Care"}


class MissingSchedule(LookupError):
    """Membership alone does not establish benefits."""


class Lookup(Contract):
    member_id: str
    treatment: str = ""
    service_date: date = date(2026, 6, 1)
    schedule: str = ""


class Evidence(Contract):
    issuer: str
    policyholder: str
    patient: str
    version: Literal["campus-v1"] = "campus-v1"
    effective: date = date(2026, 1, 1)
    expires: date = date(2026, 12, 31)
    status: Literal[
        "active",
        "inactive",
        "expired",
        "waiting",
        "schedule missing",
        "excluded",
        "unknown treatment",
    ]
    waiting_days: int = 30
    exclusion: str = "Cosmetic services"
    required: tuple[str, ...] = ("Invoice", "Clinical report")
    source: str
    terms: Plan


def treatment_status(name):
    if "cosmetic" in name:
        return "excluded"
    elif name and name not in (
        "physiotherapy",
        "acl reconstruction",
        "mri",
        "knee surgery",
        "hip replacement",
        "cataract surgery",
    ):
        return "unknown treatment"
    return "active"


def schedule_terms(provider, key, policy_id, role, name, used):
    cedar = provider == "cedar"
    limit = 30000000 if cedar else 40000000
    return Plan(
        provider=provider,
        policy_id=policy_id,
        member_id=key,
        relationship=role,
        limit=limit,
        used=used,
        deductible=500000 if cedar else 1000000,
        deductible_used=100000,
        copay=100000 if cedar else 50000,
        coinsurance_bps=1000 if cedar else 2000,
        oop=5000000 if cedar else None,
        oop_used=100000 if cedar else 0,
        sublimit=1800000 if name == "physiotherapy" else limit,
    )


class SelectedCover(Contract):
    provider: Provider
    relationship: benefits.Role
    treatment: str = Field(min_length=1, max_length=120)
    service_date: date


def check_selected(query: SelectedCover):
    """Simulated enrolment. Share T1/B1/B2 with the member lookup service."""
    name = query.treatment.casefold()
    if query.service_date.year != 2026:
        status = "outside_period"
    elif query.service_date < date(2026, 1, 31):
        status = "waiting"
    else:
        status = treatment_status(name)
    plan = schedule_terms(
        query.provider,
        "simulation",
        query.provider + "-simulation",
        query.relationship,
        name,
        2000000,
    )
    return {
        "issuer": LABEL[query.provider],
        "status": status,
        "role": query.relationship,
        "terms": plan,
        "source": "campus-v1 · M1, T1, B1, B2",
    }


def lookup(provider: Provider, query: Lookup) -> Evidence:
    key = query.member_id
    if key not in NAMES:
        raise LookupError("Unknown member")
    if provider == "cedar":
        if key == "M110":
            raise TimeoutError()
        if key == "M111":
            raise ConnectionError()
        if key == "M112":
            raise ValueError("Malformed schedule")
    employee = EMPLOYER[key] == provider or key == "M109"
    cedar = provider == "cedar"
    policy_id = f"{provider}-{key}"
    limit = 30000000 if cedar else 40000000
    used = limit if key == "M107" and employee else 2000000
    name = query.treatment.casefold()
    status = "active"
    if key == "M105" and cedar:
        status = "inactive"
    elif key == "M106" or not date(2026, 1, 1) <= query.service_date <= date(
        2026, 12, 31
    ):
        status = "expired"
    elif query.service_date < date(2026, 1, 31):
        status = "waiting"
    elif key == "M108" and cedar and query.schedule != "S108":
        raise MissingSchedule()
    else:
        status = treatment_status(name)
    plan = schedule_terms(
        provider, key, policy_id, "employee" if employee else "dependent", name, used
    )
    return Evidence(
        issuer=LABEL[provider],
        patient=NAMES[key],
        policyholder=NAMES[key] if employee else f"Sponsor {key}",
        status=status,
        terms=plan,
        source=f"{policy_id} / campus-v1 M1 T1 B1 B2",
    )


def fetch(provider, query):
    try:
        return lookup(provider, query)
    except MissingSchedule:
        raise HTTPException(409, "Benefit schedule required") from None
    except LookupError:
        raise HTTPException(404, "Unknown member") from None
    except TimeoutError:
        raise HTTPException(504, "Provider timeout") from None
    except ConnectionError:
        raise HTTPException(503, "Provider unavailable") from None
    except ValueError:
        raise HTTPException(502, "Invalid provider data") from None


@router.get("/{provider}/members/{member_id}")
def member(provider: Provider, member_id: str):
    return fetch(provider, Lookup(member_id=member_id))


@router.get("/{provider}/members/{member_id}/claims")
def history(provider: Provider, member_id: str):
    terms = member(provider, member_id).terms
    return [
        {
            "member_id": member_id,
            "paid": terms.used,
            "deductible": terms.deductible_used,
            "oop": terms.oop_used,
        }
    ]


@router.get("/{provider}/policies/{policy_id}")
@router.get("/{provider}/policies/{policy_id}/benefits")
def policy(provider: Provider, policy_id: str, treatment: str = ""):
    if not policy_id.startswith(provider + "-"):
        raise HTTPException(404, "Wrong issuer")
    return fetch(
        provider, Lookup(member_id=policy_id.split("-", 1)[1], treatment=treatment)
    )


@router.get("/{provider}/policies/{policy_id}/balances")
def balances(provider: Provider, policy_id: str):
    t = policy(provider, policy_id).terms
    return {
        "remaining": t.limit - t.used,
        "deductible": t.deductible - t.deductible_used,
        "oop": None if t.oop is None else t.oop - t.oop_used,
    }


@router.post("/{provider}/coverage/verify")
def coverage(provider: Provider, query: Lookup):
    return fetch(provider, query)
