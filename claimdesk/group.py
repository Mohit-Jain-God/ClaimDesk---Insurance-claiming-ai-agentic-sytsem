"""Company-scoped enrollment and explicit review requests in the records workspace."""

import asyncio
import csv
import io
import json
from datetime import date as Date
from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    Response,
    UploadFile,
)
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
)
from starlette.concurrency import run_in_threadpool

from . import care_route, guided, investigation, policy
from .documents import Document, parse_inr
from .group_store import COOKIE, PATH, authenticate, current, digest, issue, now, store
from .records import policy_db


def group_request(request: Request):
    if request.headers.get("X-ClaimDesk") != "group":
        raise HTTPException(403, "Use the group workspace.")


router = APIRouter(prefix=PATH, dependencies=[Depends(group_request)])
Name = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$",
    ),
]
Member = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)
]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    email: Email
    password: str = Field(min_length=12, max_length=128)

    @field_validator("password")
    @classmethod
    def check_password(cls, password):
        if not password.strip():
            raise ValueError("Enter a password.")
        return password


class Activation(Credentials):
    token: str = Field(min_length=20, max_length=100)


class Company(Input):
    name: Name
    hr: Email
    edition: str = Field(pattern=r"^[a-f0-9]{64}$")
    reference: Name
    start: Date
    end: Date
    limit: str = Field(default="", max_length=32)
    terms: str = Field(default="", max_length=1600)


class Person(Input):
    name: Name
    email: Email
    member: Member


class Enrollment(Input):
    people: list[Person] = Field(min_length=1, max_length=100)


class Target(Input):
    id: int = Field(gt=0)


class Dependent(Target):
    name: Name
    member: Member
    relation: Literal["Parent", "Spouse", "Child", "Other"]


class Inquiry(Input):
    member: int = Field(gt=0)
    treatment: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=100)
    ] = ""
    question: str = Field(default="", max_length=500)
    date: Date
    amount: str = Field(default="", max_length=32)
    share: bool = Field(default=False, strict=True)
    statement: guided.Statement | None = None


class Reply(Target):
    reviewed: bool | None = None
    reply: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)
    ]


@router.post("/setup")
def setup(body: Credentials, request: Request, response: Response):
    return authenticate(body.email, body.password, request, response, setup=True)


@router.post("/activate")
def activate(body: Activation, request: Request, response: Response):
    return authenticate(body.email, body.password, request, response, token=body.token)


@router.post("/login")
def login(body: Credentials, request: Request, response: Response):
    return authenticate(body.email, body.password, request, response)


@router.post("/logout")
def logout(request: Request, response: Response):
    with store(True) as db:
        current(db, request, optional=True)
        db.execute(
            "DELETE FROM sessions WHERE hash=?",
            (digest(request.cookies.get(COOKIE, "")),),
        )
    response.delete_cookie(COOKIE, path=PATH)
    return {"ok": True}


def editions():
    return [p for p in policy.catalog(policy_db()) if p["profile"] != "synthetic"]


def reviews(db, uid=None):
    query = """SELECT r.id,r.treatment,r.question,r.date,r.amount,r.citations,r.created,r.reply,r.answered,
        m.name,m.member,c.name AS company,c.reference,c.edition,c.product,c.version
        FROM reviews r JOIN members m ON m.id=r.beneficiary JOIN companies c ON c.id=m.company"""
    args = ()
    if uid is not None:
        query += " WHERE r.user=?"
        args = (uid,)
    rows = db.execute(query + " ORDER BY r.reply IS NULL DESC,r.id DESC", args)
    return [dict(dict(r), citations=json.loads(r["citations"])) for r in rows]


@router.get("/session")
def session(request: Request):
    with store() as db:
        user = current(db, request, optional=True)
        if not user:
            return {
                "user": None,
                "setup": not db.execute("SELECT 1 FROM users").fetchone(),
            }
        result = {"user": user, "setup": False}
        if user["role"] == "insurer":
            result["companies"] = [
                dict(row)
                for row in db.execute("""SELECT c.*,u.id AS hr_id,u.email AS hr,
                u.password IS NOT NULL AS activated,
                (SELECT count(*) FROM users e WHERE e.company=c.id AND e.role='employee' AND NOT e.disabled) AS employees
                FROM companies c JOIN users u ON c.id=u.company AND u.role='hr' ORDER BY c.id DESC""")
            ]
            result["editions"] = editions()
            result["reviews"] = reviews(db)
        else:
            result["company"] = dict(
                db.execute(
                    "SELECT * FROM companies WHERE id=?", (user["company"],)
                ).fetchone()
            )
            if user["role"] == "hr":
                result["roster"] = [
                    dict(row)
                    for row in db.execute(
                        """SELECT u.id,u.email,u.name,m.member,u.disabled,u.password IS NOT NULL AS activated FROM users u JOIN members m ON m.user=u.id
                    WHERE u.company=? AND m.relation='Employee' ORDER BY u.id DESC""",
                        (user["company"],),
                    )
                ]
                result["members"] = [
                    dict(row)
                    for row in db.execute(
                        "SELECT * FROM members WHERE company=?", (user["company"],)
                    )
                ]
            else:
                result["members"] = [
                    dict(row)
                    for row in db.execute(
                        "SELECT * FROM members WHERE user=? ORDER BY id", (user["id"],)
                    )
                ]
                result["reviews"] = reviews(db, user["id"])
        return result


@router.post("/companies")
def company(body: Company, request: Request):
    with store(True) as db:
        current(db, request, "insurer")
        if body.start > body.end:
            raise ValueError("The end date must be on or after the start date.")
        edition = next((p for p in editions() if p["id"] == body.edition), None)
        if not edition:
            raise ValueError("Select a policy edition from the local library.")
        limit = parse_inr(body.limit) if body.limit.strip() else None
        cid = db.execute(
            """INSERT INTO companies(name,edition,insurer,product,version,reference,start,end,limit_paise,terms)
        VALUES(?,?,?,?,?,?,?,?,?,?)""",
            (
                body.name,
                body.edition,
                edition["insurer"],
                edition["product"],
                edition["version"],
                body.reference,
                body.start.isoformat(),
                body.end.isoformat(),
                limit,
                body.terms.strip(),
            ),
        ).lastrowid
        uid = db.execute(
            "INSERT INTO users(company,email,name,role) VALUES(?,?,?,'hr')",
            (cid, body.hr, body.name + " HR"),
        ).lastrowid
        return {"invites": [issue(db, uid, body.hr)]}


@router.post("/roster")
def roster(request: Request, file: Annotated[UploadFile, File()]):
    """Preview a UTF-8 export before the separate atomic enrollment step."""
    with store() as db:
        current(db, request, "hr")
    if not 0 < (file.size or 0) <= 256 * 1024:
        raise ValueError("Upload a CSV up to 256 KB.")
    try:
        rows = csv.reader(
            io.StringIO(file.file.read(256 * 1024).decode("utf-8-sig")), strict=True
        )
        headers = [s.strip().lower() for s in next(rows)]
        if sorted(headers) != ["email", "member", "name"]:
            raise ValueError("Use the columns name, email, member in a UTF-8 CSV.")
        people = []
        for i, values in enumerate(rows, 2):
            if not values:
                continue
            if len(values) != 3 or len(people) >= 100:
                raise ValueError(
                    f"Check row {i}. Use three columns and up to 100 people."
                )
            try:
                people.append(
                    Person.model_validate(dict(zip(headers, values, strict=True)))
                )
            except ValidationError as exc:
                raise ValueError(
                    f"Check the name, email and member ID on row {i}."
                ) from exc
        if not people:
            raise ValueError("Add at least one employee below the header.")
        return {"people": people}
    except (StopIteration, UnicodeError, csv.Error) as exc:
        raise ValueError(
            "Save the spreadsheet as a CSV UTF-8 file and try again."
        ) from exc


@router.post("/enroll")
def enroll(body: Enrollment, request: Request):
    invites = []
    with store(True) as db:
        cid = current(db, request, "hr")["company"]
        for person in body.people:
            uid = db.execute(
                "INSERT INTO users(company,email,name,role) VALUES(?,?,?,'employee')",
                (cid, person.email, person.name),
            ).lastrowid
            db.execute(
                "INSERT INTO members(company,user,name,member,relation) VALUES(?,?,?,?,'Employee')",
                (cid, uid, person.name, person.member),
            )
            invites.append(issue(db, uid, person.email))
    return {"invites": invites}


def employee(db, request, uid):
    cid = current(db, request, "hr")["company"]
    if not db.execute(
        "SELECT 1 FROM users WHERE id=? AND company=? AND role='employee' AND NOT disabled",
        (uid, cid),
    ).fetchone():
        raise HTTPException(404, "Employee unavailable.")
    return cid


@router.post("/dependents")
def dependents(body: Dependent, request: Request):
    with store(True) as db:
        cid = employee(db, request, body.id)
        db.execute(
            "INSERT INTO members(company,user,name,member,relation) VALUES(?,?,?,?,?)",
            (cid, body.id, body.name, body.member, body.relation),
        )
    return {"ok": True}


@router.post("/disable")
def disable(body: Target, request: Request):
    with store(True) as db:
        employee(db, request, body.id)
        db.execute(
            "UPDATE users SET disabled=1,invite=NULL,expires=NULL WHERE id=?",
            (body.id,),
        )
        db.execute("DELETE FROM sessions WHERE user=?", (body.id,))
    return {"ok": True}


@router.post("/invite")
def renew(body: Target, request: Request):
    with store(True) as db:
        user = current(db, request)
        if user["role"] == "employee":
            raise HTTPException(403, "Access denied.")
        if user["role"] == "hr":
            employee(db, request, body.id)
        target_role = "hr" if user["role"] == "insurer" else "employee"
        target = db.execute(
            "SELECT email FROM users WHERE role=? AND id=? AND password IS NULL AND NOT disabled",
            (target_role, body.id),
        ).fetchone()
        if not target:
            raise HTTPException(404, "No pending invitation.")
        return {"invites": [issue(db, body.id, target["email"])]}


def open_request(request, review_id):
    with store() as db:
        officer = current(db, request, "insurer")
        row = db.execute(
            """SELECT r.treatment,r.question,c.edition,c.terms,c.limit_paise
               FROM reviews r JOIN members m ON m.id=r.beneficiary AND m.user=r.user
               JOIN companies c ON c.id=m.company
               WHERE r.id=? AND r.reply IS NULL""",
            (review_id,),
        ).fetchone()
        if not row:
            raise HTTPException(409, "Review no longer open. Refresh the queue.")
        return officer["id"], dict(row)


@router.post("/investigate")
async def investigate(body: Target, request: Request):
    officer, case = open_request(request, body.id)
    try:
        report = await asyncio.wait_for(
            run_in_threadpool(investigation.run, case, policy_db()), timeout=45
        )
    except TimeoutError:
        raise HTTPException(
            504, "Investigation timed out. Retry or review manually."
        ) from None
    except (ValueError, RuntimeError):
        raise HTTPException(
            422,
            "Could not verify the policy or load the local model. Check the policy library.",
        ) from None
    if open_request(request, body.id) != (officer, case):
        raise HTTPException(409, "The review changed. Refresh the queue.")
    return report


@router.post("/reply")
def reply(body: Reply, request: Request):
    with store(True) as db:
        officer = current(db, request, "insurer")
        if body.reviewed is False:
            raise HTTPException(
                422, "Check the evidence and review the response first."
            )
        if (
            db.execute(
                "UPDATE reviews SET reply=?, answered=? WHERE id=? AND reply IS NULL",
                (body.reply, now(), body.id),
            ).rowcount
            != 1
        ):
            raise HTTPException(409, "Review no longer open. Refresh the queue.")
        if body.reviewed:
            db.execute(
                "INSERT INTO reviewer_confirmations(review,officer,checked) VALUES(?,?,?)",
                (body.id, officer["id"], now()),
            )
    return {"ok": True}


def run_review(company, member, body, files):
    if not company["start"] <= body.date.isoformat() <= company["end"]:
        raise ValueError(
            "The treatment date is outside the assigned schedule. Check with HR."
        )
    treatment = body.treatment
    if (
        not treatment
        and body.question.strip()
        and not files
        and not body.statement
        and not guided.interpret(body.question).treatments
    ):
        treatment = care_route.GENERAL
    try:
        check = guided.Check(
            mode="personal",
            plans=[guided.Selection(key=company["edition"], role="primary")],
            date=body.date,
            question=body.question,
            treatment=treatment,
            amount=body.amount,
            statement=body.statement,
        )
    except ValidationError as e:
        raise ValueError(
            "Use a single assigned plan and confirmed statement amounts."
        ) from e
    report = guided.final_result({"check": check, "files": files})

    def identity(value):
        return " ".join(value.casefold().split())

    for record in report["records"]:
        for f in record["fields"]:
            if f["field"] in ("patient", "member"):
                expected = member["name" if f["field"] == "patient" else "member"]
                if identity(f["value"]) != identity(expected):
                    raise ValueError(
                        "The patient or member ID differs from the enrolled person. Verify the document."
                    )
    if not report["cost"]:
        case = {k: company[k] for k in ("edition", "limit_paise", "terms")}
        brief = investigation.run(
            {**case, "treatment": report["treatment"], "question": body.question},
            policy_db(),
        )
        report["guidance"] = {
            key: brief[key] for key in ("route", "direct_match", "findings")
        }
        if brief["route"]["kind"] in {"reimbursement", "alternative", "outpatient"}:
            report["letters"] = []
    return report


@router.post("/check")
async def check_group(
    request: Request,
    payload: Annotated[str, Form(alias="request", max_length=8000)],
    files: Annotated[list[UploadFile] | None, File()] = None,
):
    with store() as db:
        user = current(db, request, "employee")
        try:
            body = Inquiry.model_validate_json(payload)
        except ValidationError as exc:
            raise HTTPException(
                422, "Check the treatment, date, member and entered amounts."
            ) from exc
        member = db.execute(
            "SELECT * FROM members WHERE id=? AND user=?", (body.member, user["id"])
        ).fetchone()
        if not member:
            raise HTTPException(404, "Member unavailable.")
        company = db.execute(
            "SELECT * FROM companies WHERE id=?", (user["company"],)
        ).fetchone()
    attachments = []
    if files and len(files) > 3:
        raise ValueError("Use up to three documents.")
    for file in files or []:
        if (
            file.content_type not in {"application/pdf", "image/png", "image/jpeg"}
            or not 0 < (file.size or 0) <= 5 * 1024**2
        ):
            raise ValueError("Use PDF, JPG or PNG files up to 5 MB each.")
        attachments.append(
            ("attachment", Document(file.content_type, await file.read()))
        )
    try:
        report = await asyncio.wait_for(
            run_in_threadpool(
                run_review, dict(company), dict(member), body, attachments
            ),
            timeout=110,
        )
    except TimeoutError:
        raise HTTPException(
            504, "The coverage check timed out. Retry with fewer pages."
        ) from None
    with store(True) as db:
        if current(db, request, "employee")["id"] != user["id"]:
            raise HTTPException(401, "Please sign in again.")
        if body.share:
            pages = [
                {"page": e["page"], "clause": e.get("clause")}
                for e in report["plans"][0]["evidence"]
            ]
            if report.get("guidance"):
                pages = [
                    {"page": s["page"], "clause": s["clause"]}
                    for f in report["guidance"]["findings"]
                    for s in f["sources"]
                ]
            report["review_id"] = db.execute(
                """INSERT INTO reviews(user,beneficiary,treatment,date,question,amount,citations,created)
             VALUES(?,?,?,?,?,?,?,?)""",
                (
                    user["id"],
                    body.member,
                    report["treatment"],
                    body.date.isoformat(),
                    body.question,
                    report["amount"],
                    json.dumps(pages),
                    now(),
                ),
            ).lastrowid
    return report
