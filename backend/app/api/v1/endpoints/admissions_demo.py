from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, ConfigDict

from app.core.roles import normalize_role
from app.modules.renovation.api.deps import get_current_principal
from app.modules.renovation.core.security import Principal

def require_demo_roles(*roles: str):
    allowed_roles = {normalize_role(role) for role in roles}

    def checker(principal: Principal = Depends(get_current_principal)) -> Principal:
        if not principal.roles.intersection(allowed_roles):
            raise HTTPException(status_code=403, detail="Forbidden")
        return principal

    return checker


router = APIRouter(
    prefix="/admissions",
    tags=["admissions presentation demo"],
    dependencies=[Depends(require_demo_roles("sys_admin", "registrar", "dept_head"))],
)

DocumentStatus = Literal["pending", "valid", "invalid", "incomplete", "missing"]
_DOCUMENT_TYPES = (
    ("identity", "identity_card.pdf"),
    ("baccalaureate", "baccalaureate_transcript.pdf"),
    ("birth_certificate", "birth_certificate.pdf"),
    ("photo", "student_photo.jpg"),
    ("residence", "residence_certificate.pdf"),
    ("transcript", "previous_transcript.pdf"),
)
_PROGRAMS = [
    {"id": "admissions-cs-l1", "name": "Computer Science", "nameAr": "الإعلام الآلي", "level": "L1"},
    {"id": "admissions-civil-l1", "name": "Civil Engineering", "nameAr": "الهندسة المدنية", "level": "L1"},
    {"id": "admissions-management-l1", "name": "Management", "nameAr": "علوم التسيير", "level": "L1"},
    {"id": "admissions-data-m1", "name": "Data Science", "nameAr": "علوم البيانات", "level": "M1"},
]
_SAMPLES = (
    ("Amel Benali", "20260001", "amel.benali", "L1", "admissions-cs-l1", "submitted", 2),
    ("Yacine Haddad", "20260002", "yacine.haddad", "L1", "admissions-civil-l1", "under_review", 5),
    ("Lina Ouali", "20260003", "lina.ouali", "L1", "admissions-management-l1", "accepted", 9),
    ("Samir Cherif", "20260004", "samir.cherif", "M1", "admissions-data-m1", "rejected", 15),
    ("Nour Belkacem", "20260005", "nour.belkacem", "L1", "admissions-cs-l1", "needs_correction", 22),
    ("Riad Mansouri", "20260006", "riad.mansouri", "M1", "admissions-data-m1", "accepted", 34),
    ("Meriem Saidi", "20260007", "meriem.saidi", "L1", "admissions-civil-l1", "submitted", 1),
    ("Karim Toumi", "20260008", "karim.toumi", "L1", "admissions-cs-l1", "under_review", 7),
)


class DecisionBody(BaseModel):
    model_config = ConfigDict(alias_generator=lambda value: value.split("_")[0] + "".join(part.capitalize() for part in value.split("_")[1:]), populate_by_name=True)

    comment: str | None = None
    document_ids: list[str] | None = None


class DocumentReviewBody(BaseModel):
    status: DocumentStatus
    comment: str | None = None


def _demo_mode(request: Request) -> None:
    if request.app.state.settings.environment == "production":
        raise HTTPException(status_code=404, detail="Presentation demo data is unavailable")


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso_days_ago(days: int) -> str:
    return (_now() - timedelta(days=days)).isoformat()


def _make_documents(index: int, level: str, state: str, submitted_at: str) -> list[dict[str, Any]]:
    types = (
        tuple(document for document in _DOCUMENT_TYPES if document[0] != "transcript")
        if level == "L1"
        else _DOCUMENT_TYPES
    )
    docs: list[dict[str, Any]] = []
    for doc_index, (doc_type, file_name) in enumerate(types, start=1):
        if state == "accepted":
            doc_status: DocumentStatus = "valid"
        elif state == "submitted":
            doc_status = "missing" if doc_index == len(types) and index % 2 == 0 else "pending"
        elif state == "needs_correction" and doc_index == 2:
            doc_status = "incomplete"
        elif state == "rejected" and doc_index == 2:
            doc_status = "invalid"
        elif state == "under_review" and doc_index == 1:
            doc_status = "valid"
        else:
            doc_status = "pending"
        missing = doc_status == "missing"
        docs.append(
            {
                "id": f"DOC-{index:03d}-{doc_index}",
                "type": doc_type,
                "fileName": None if missing else file_name,
                "mimeType": None if missing else ("image/jpeg" if doc_type == "photo" else "application/pdf"),
                "size": None if missing else 384000 + 12000 * doc_index,
                "uploadedAt": None if missing else submitted_at,
                "status": doc_status,
                "reviewComment": (
                    "Please upload a complete, readable copy."
                    if doc_status in {"invalid", "incomplete"}
                    else None
                ),
                "reviewedBy": "Demo Registrar" if doc_status in {"valid", "invalid", "incomplete"} else None,
                "reviewedAt": submitted_at if doc_status in {"valid", "invalid", "incomplete"} else None,
                "url": None,
            }
        )
    return docs


def _application(index: int, sample: tuple[str, str, str, str, str, str, int]) -> dict[str, Any]:
    name, student_id, email_name, level, program_id, state, days_ago = sample
    program = next(item for item in _PROGRAMS if item["id"] == program_id)
    submitted_at = _iso_days_ago(days_ago)
    documents = _make_documents(index, level, state, submitted_at)
    history: list[dict[str, Any]] = [
        {
            "id": f"EV-{index}-1",
            "action": "submitted",
            "actor": name,
            "at": submitted_at,
        }
    ]
    decision_comment = None
    if state != "submitted":
        history.append(
            {
                "id": f"EV-{index}-2",
                "action": "review_started",
                "actor": "Demo Registrar",
                "at": _iso_days_ago(max(days_ago - 1, 0)),
            }
        )
    if state == "accepted":
        history.append(
            {
                "id": f"EV-{index}-3",
                "action": "accepted",
                "actor": "Demo Registrar",
                "at": _iso_days_ago(max(days_ago - 2, 0)),
                "comment": "Application documents reviewed and accepted.",
            }
        )
    elif state == "rejected":
        decision_comment = "The admission requirements were not met."
        history.append(
            {
                "id": f"EV-{index}-3",
                "action": "rejected",
                "actor": "Demo Registrar",
                "at": _iso_days_ago(max(days_ago - 2, 0)),
                "comment": decision_comment,
            }
        )
    elif state == "needs_correction":
        decision_comment = "Please provide a complete baccalaureate transcript."
        history.append(
            {
                "id": f"EV-{index}-3",
                "action": "correction_requested",
                "actor": "Demo Registrar",
                "at": _iso_days_ago(max(days_ago - 2, 0)),
                "comment": decision_comment,
            }
        )
    return {
        "id": f"APP-2026-{index:04d}",
        "reference": f"ADM-2026-{index:04d}",
        "studentName": name,
        "studentId": student_id,
        "email": f"{email_name}@student.example.test",
        "academicYear": "2026/2027",
        "programId": program_id,
        "programName": program["name"],
        "programNameAr": program["nameAr"],
        "level": level,
        "specialty": program["name"],
        "specialtyAr": program["nameAr"],
        "submittedAt": submitted_at,
        "updatedAt": history[-1]["at"],
        "status": state,
        "completion": {
            "required": len(documents),
            "uploaded": sum(document["fileName"] is not None for document in documents),
            "verified": sum(document["status"] == "valid" for document in documents),
        },
        "student": {
            "firstName": name.split()[0],
            "lastName": name.split()[-1],
            "sex": "F" if index % 2 else "M",
            "birthDate": f"{2003 + index % 3}-0{index % 8 + 1}-15",
            "birthPlace": "Batna",
            "nationality": "Algerian",
            "phone": f"+213 555 010 {index:02d}",
            "address": f"Demo Campus, Residence {index}",
        },
        "academic": {
            "baccalaureateYear": 2026 if level == "L1" else 2023,
            "baccalaureateStream": "Mathematics",
            "baccalaureateAverage": round(11.5 + index * 0.47, 2),
            "previousInstitution": "University of Batna 2" if level != "L1" else None,
            "previousDegree": "Licence" if level == "M1" else None,
            "choiceRank": index % 3 + 1,
        },
        "documents": documents,
        "history": history,
        "decisionComment": decision_comment,
        "submission": {"channel": "Presentation portal", "ip": "192.0.2.10"},
    }


_APPLICATIONS = [_application(index, sample) for index, sample in enumerate(_SAMPLES, start=1)]
_DECISIONS: list[dict[str, Any]] = []
_REGISTRATIONS: list[dict[str, Any]] = []
_ACTOR = "Demo Registrar"


def _list_item(application: dict[str, Any]) -> dict[str, Any]:
    return {
        key: application[key]
        for key in (
            "id",
            "reference",
            "studentName",
            "studentId",
            "email",
            "academicYear",
            "programId",
            "programName",
            "programNameAr",
            "level",
            "specialty",
            "specialtyAr",
            "submittedAt",
            "updatedAt",
            "status",
            "completion",
        )
    }


def _log_decision(
    application: dict[str, Any],
    decision: str,
    at: str,
    comment: str | None = None,
) -> None:
    _DECISIONS.append(
        {
            "id": f"DEC-{len(_DECISIONS) + 1:04d}",
            "applicationId": application["id"],
            "reference": application["reference"],
            "studentName": application["studentName"],
            "studentId": application["studentId"],
            "programName": application["programName"],
            "programNameAr": application["programNameAr"],
            "level": application["level"],
            "decision": decision,
            "comment": comment,
            "actor": _ACTOR,
            "at": at,
        }
    )


def _register(application: dict[str, Any], at: str) -> None:
    if any(row["applicationId"] == application["id"] for row in _REGISTRATIONS):
        return
    _REGISTRATIONS.append(
        {
            "id": f"REG-{application['id'][-4:]}",
            "applicationId": application["id"],
            "studentName": application["studentName"],
            "studentId": application["studentId"],
            "email": application["email"],
            "programId": application["programId"],
            "programName": application["programName"],
            "programNameAr": application["programNameAr"],
            "level": application["level"],
            "specialty": application["specialty"],
            "specialtyAr": application["specialtyAr"],
            "academicYear": application["academicYear"],
            "registeredAt": at,
            "enrollmentStatus": "enrolled",
            "certificateAvailable": True,
        }
    )


for application in _APPLICATIONS:
    if application["status"] == "accepted":
        accepted = application["history"][-1]
        _register(application, accepted["at"])
    for event in application["history"]:
        decision = {
            "review_started": "start_review",
            "accepted": "accept",
            "rejected": "reject",
            "correction_requested": "request_correction",
        }.get(event["action"])
        if decision:
            _log_decision(application, decision, event["at"], event.get("comment"))
_DECISIONS.sort(key=lambda decision: decision["at"], reverse=True)


def _find_application(application_id: str) -> dict[str, Any]:
    application = next((row for row in _APPLICATIONS if row["id"] == application_id), None)
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found")
    return application


def _page(
    rows: list[dict[str, Any]],
    *,
    q: str | None,
    filters: dict[str, str | None],
    page: int,
    page_size: int,
    sort: str,
    direction: str,
    search_fields: tuple[str, ...],
    sort_fields: tuple[str, ...],
    date_from: str | None = None,
    date_to: str | None = None,
) -> dict[str, Any]:
    selected = list(rows)
    needle = (q or "").strip().casefold()
    if needle:
        selected = [
            row
            for row in selected
            if any(needle in str(row.get(field, "")).casefold() for field in search_fields)
        ]
    for field, value in filters.items():
        if value:
            selected = [row for row in selected if str(row.get(field, "")) == value]
    if date_from:
        selected = [row for row in selected if row.get("submittedAt", "")[:10] >= date_from]
    if date_to:
        selected = [row for row in selected if row.get("submittedAt", "")[:10] <= date_to]
    sort_field = sort if sort in sort_fields else sort_fields[0]
    selected.sort(key=lambda row: str(row.get(sort_field, "")).casefold(), reverse=direction == "desc")
    start = (page - 1) * page_size
    return {
        "items": selected[start : start + page_size],
        "total": len(selected),
        "page": page,
        "pageSize": page_size,
    }


@router.get(
    "/dashboard",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def admissions_dashboard() -> dict[str, Any]:
    counts = {
        state: sum(application["status"] == state for application in _APPLICATIONS)
        for state in ("submitted", "under_review", "accepted", "rejected", "needs_correction")
    }
    now = _now()
    trend = []
    for month_offset in range(5, -1, -1):
        month_index = now.year * 12 + now.month - 1 - month_offset
        year, zero_month = divmod(month_index, 12)
        first_day = datetime(year, zero_month + 1, 1, tzinfo=timezone.utc)
        next_month_index = month_index + 1
        next_year, next_zero_month = divmod(next_month_index, 12)
        next_month = datetime(next_year, next_zero_month + 1, 1, tzinfo=timezone.utc)
        submissions = [
            application
            for application in _APPLICATIONS
            if first_day <= datetime.fromisoformat(application["submittedAt"]) < next_month
        ]
        trend.append(
            {
                "month": str(first_day.month),
                "submitted": len(submissions),
                "accepted": sum(application["status"] == "accepted" for application in submissions),
            }
        )
    return {
        "totals": {"total": len(_APPLICATIONS), **{
            "submitted": counts["submitted"],
            "underReview": counts["under_review"],
            "accepted": counts["accepted"],
            "rejected": counts["rejected"],
            "needsCorrection": counts["needs_correction"],
        }},
        "trend": trend,
        "byLevel": [
            {
                "level": level,
                "count": sum(application["level"] == level for application in _APPLICATIONS),
            }
            for level in ("L1", "L2", "L3", "M1", "M2")
        ],
        "recentApplications": [
            _list_item(application)
            for application in sorted(
                _APPLICATIONS, key=lambda row: row["submittedAt"], reverse=True
            )[:6]
        ],
        "recentActions": [
            decision for decision in _DECISIONS if decision["decision"] != "start_review"
        ][:6],
    }


@router.get(
    "/filters",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def admissions_filters() -> dict[str, Any]:
    return {
        "academicYears": sorted({application["academicYear"] for application in _APPLICATIONS}, reverse=True),
        "programs": _PROGRAMS,
    }


@router.get(
    "/applications",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def list_applications(
    q: str | None = None,
    academic_year: str | None = Query(default=None, alias="academicYear"),
    level: str | None = None,
    program_id: str | None = Query(default=None, alias="programId"),
    application_status: str | None = Query(default=None, alias="status"),
    date_from: str | None = Query(default=None, alias="dateFrom"),
    date_to: str | None = Query(default=None, alias="dateTo"),
    sort: str = "submittedAt",
    direction: str = Query(default="desc", alias="dir", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="pageSize"),
) -> dict[str, Any]:
    rows = [_list_item(application) for application in _APPLICATIONS]
    return _page(
        rows,
        q=q,
        filters={
            "academicYear": academic_year,
            "level": level,
            "programId": program_id,
            "status": application_status,
        },
        page=page,
        page_size=page_size,
        sort=sort,
        direction=direction,
        search_fields=("studentName", "studentId", "reference"),
        sort_fields=("studentName", "studentId", "academicYear", "programName", "level", "submittedAt", "status"),
        date_from=date_from,
        date_to=date_to,
    )


@router.get(
    "/applications/{application_id}",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def get_application(application_id: str) -> dict[str, Any]:
    return _find_application(application_id)


@router.get(
    "/decisions",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def list_decisions(
    q: str | None = None,
    decision: str | None = None,
    sort: str = "at",
    direction: str = Query(default="desc", alias="dir", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="pageSize"),
) -> dict[str, Any]:
    return _page(
        _DECISIONS,
        q=q,
        filters={"decision": decision},
        page=page,
        page_size=page_size,
        sort=sort,
        direction=direction,
        search_fields=("studentName", "studentId", "reference"),
        sort_fields=("at", "studentName", "decision", "actor"),
    )


@router.get(
    "/registrations",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def list_registrations(
    q: str | None = None,
    academic_year: str | None = Query(default=None, alias="academicYear"),
    program_id: str | None = Query(default=None, alias="programId"),
    level: str | None = None,
    enrollment_status: str | None = Query(default=None, alias="enrollmentStatus"),
    sort: str = "registeredAt",
    direction: str = Query(default="desc", alias="dir", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="pageSize"),
) -> dict[str, Any]:
    return _page(
        _REGISTRATIONS,
        q=q,
        filters={
            "academicYear": academic_year,
            "programId": program_id,
            "level": level,
            "enrollmentStatus": enrollment_status,
        },
        page=page,
        page_size=page_size,
        sort=sort,
        direction=direction,
        search_fields=("studentName", "studentId"),
        sort_fields=("studentName", "programName", "academicYear", "registeredAt", "enrollmentStatus", "level"),
    )


def _transition(
    application: dict[str, Any],
    *,
    new_status: str,
    action: str,
    decision: str,
    comment: str | None = None,
) -> dict[str, Any]:
    at = _now().isoformat()
    application["status"] = new_status
    application["updatedAt"] = at
    application["decisionComment"] = comment if new_status in {"rejected", "needs_correction"} else None
    application["history"].append(
        {
            "id": f"EV-{application['id']}-{len(application['history']) + 1}",
            "action": action,
            "actor": _ACTOR,
            "at": at,
            "comment": comment,
        }
    )
    _log_decision(application, decision, at, comment)
    _DECISIONS.sort(key=lambda row: row["at"], reverse=True)
    if new_status == "accepted":
        _register(application, at)
    return application


def _require_state(application: dict[str, Any], expected: str) -> None:
    if application["status"] != expected:
        raise HTTPException(status_code=409, detail=f"Application must be {expected} before this action")


@router.post(
    "/applications/{application_id}/start-review",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def start_review(application_id: str) -> dict[str, Any]:
    application = _find_application(application_id)
    _require_state(application, "submitted")
    return _transition(
        application,
        new_status="under_review",
        action="review_started",
        decision="start_review",
    )


@router.post(
    "/applications/{application_id}/accept",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def accept_application(application_id: str, body: DecisionBody) -> dict[str, Any]:
    application = _find_application(application_id)
    _require_state(application, "under_review")
    return _transition(
        application,
        new_status="accepted",
        action="accepted",
        decision="accept",
        comment=body.comment,
    )


@router.post(
    "/applications/{application_id}/reject",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def reject_application(application_id: str, body: DecisionBody) -> dict[str, Any]:
    application = _find_application(application_id)
    if not body.comment or not body.comment.strip():
        raise HTTPException(status_code=422, detail="A decision comment is required")
    _require_state(application, "under_review")
    return _transition(
        application,
        new_status="rejected",
        action="rejected",
        decision="reject",
        comment=body.comment.strip(),
    )


@router.post(
    "/applications/{application_id}/request-correction",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def request_correction(application_id: str, body: DecisionBody) -> dict[str, Any]:
    application = _find_application(application_id)
    if not body.comment or not body.comment.strip():
        raise HTTPException(status_code=422, detail="A decision comment is required")
    _require_state(application, "under_review")
    return _transition(
        application,
        new_status="needs_correction",
        action="correction_requested",
        decision="request_correction",
        comment=body.comment.strip(),
    )


@router.patch(
    "/applications/{application_id}/documents/{document_id}",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def review_document(
    application_id: str,
    document_id: str,
    body: DocumentReviewBody,
) -> dict[str, Any]:
    application = _find_application(application_id)
    if application["status"] not in {"submitted", "under_review"}:
        raise HTTPException(status_code=409, detail="Documents can no longer be reviewed")
    document = next(
        (item for item in application["documents"] if item["id"] == document_id),
        None,
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if document["fileName"] is None:
        raise HTTPException(status_code=409, detail="No file was uploaded for this document")
    if body.status in {"invalid", "incomplete"} and not (body.comment or "").strip():
        raise HTTPException(status_code=422, detail="A comment is required for this document status")
    document.update(
        status=body.status,
        reviewComment=body.comment.strip() if body.comment else None,
        reviewedBy=_ACTOR,
        reviewedAt=_now().isoformat(),
    )
    application["completion"] = {
        "required": len(application["documents"]),
        "uploaded": sum(item["fileName"] is not None for item in application["documents"]),
        "verified": sum(item["status"] == "valid" for item in application["documents"]),
    }
    return document


def _minimal_pdf(lines: list[str]) -> bytes:
    def escape(text: str) -> str:
        return text.encode("ascii", "replace").decode("ascii").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    commands = ["BT /F1 18 Tf 50 750 Td (Enrollment Certificate) Tj /F1 11 Tf"]
    for line in lines:
        commands.append(f"0 -28 Td ({escape(line)}) Tj")
    commands.append("ET")
    stream = "\n".join(commands).encode("ascii")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode("ascii") + b" >>\nstream\n" + stream + b"\nendstream",
    ]
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref_position = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_position}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(output)


@router.get(
    "/registrations/{registration_id}/certificate",
    dependencies=[Depends(_demo_mode)],
)
def download_certificate(registration_id: str) -> Response:
    registration = next((row for row in _REGISTRATIONS if row["id"] == registration_id), None)
    if registration is None or not registration["certificateAvailable"]:
        raise HTTPException(status_code=404, detail="Enrollment certificate not found")
    pdf = _minimal_pdf(
        [
            f"Student: {registration['studentName']}",
            f"Student ID: {registration['studentId']}",
            f"Program: {registration['programName']} ({registration['level']})",
            f"Academic year: {registration['academicYear']}",
            f"Registration date: {registration['registeredAt'][:10]}",
        ]
    )
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{registration_id}.pdf"'},
    )
