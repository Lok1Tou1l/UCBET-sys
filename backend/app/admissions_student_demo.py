"""Seed synthetic student admissions programs and application drafts."""
from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.admissions import AdmissionProgram, StudentApplication
from app.models.user import User

DEMO_PROGRAMS = (
    ("admissions-cs-l1", "Computer Science", "الإعلام الآلي", "L1"),
    ("admissions-civil-l1", "Civil Engineering", "الهندسة المدنية", "L1"),
    ("admissions-management-l1", "Management", "علوم التسيير", "L1"),
    ("admissions-data-m1", "Data Science", "علوم البيانات", "M1"),
)

DEMO_APPLICATIONS = (
    {
        "login_id": "20240001",
        "program_id": "admissions-cs-l1",
        "first_name": "Amel",
        "last_name": "Benali",
        "sex": "F",
        "birth_date": date(2005, 4, 12),
        "birth_place": "Demo City",
        "nationality": "Algerian",
        "phone": "+213 555 010 01",
        "address": "Demo Campus, Building A",
        "baccalaureate_year": 2024,
        "baccalaureate_stream": "Mathematics",
        "baccalaureate_average": Decimal("15.25"),
        "previous_institution": None,
        "previous_degree": None,
    },
    {
        "login_id": "20240002",
        "program_id": "admissions-civil-l1",
        "first_name": "Yacine",
        "last_name": "Haddad",
        "sex": "M",
        "birth_date": date(2004, 9, 3),
        "birth_place": "Demo City",
        "nationality": "Algerian",
        "phone": "+213 555 010 02",
        "address": "Demo Campus, Building B",
        "baccalaureate_year": 2023,
        "baccalaureate_stream": "Mathematics",
        "baccalaureate_average": Decimal("14.10"),
        "previous_institution": None,
        "previous_degree": None,
    },
)


def seed_demo_admissions(db: Session) -> dict[str, int]:
    """Create missing admissions programs and student drafts without overwriting edits."""
    programs_created = 0
    applications_created = 0
    academic_year = _current_academic_year()

    for program_id, name, name_ar, level in DEMO_PROGRAMS:
        program = db.get(AdmissionProgram, program_id)
        if program is None:
            db.add(
                AdmissionProgram(
                    id=program_id,
                    name=name,
                    name_ar=name_ar,
                    level=level,
                    is_active=True,
                )
            )
            programs_created += 1

    db.flush()

    for record in DEMO_APPLICATIONS:
        user = db.query(User).filter(User.login_id == record["login_id"]).first()
        if user is None:
            continue
        existing = (
            db.query(StudentApplication)
            .filter(
                StudentApplication.user_id == user.id,
                StudentApplication.academic_year == academic_year,
            )
            .first()
        )
        if existing is not None:
            continue
        values = {key: value for key, value in record.items() if key != "login_id"}
        db.add(
            StudentApplication(
                user_id=user.id,
                academic_year=academic_year,
                status="draft",
                **values,
            )
        )
        applications_created += 1

    db.commit()
    return {"admission_programs": programs_created, "student_applications": applications_created}


def _current_academic_year(today: date | None = None) -> str:
    today = today or date.today()
    start_year = today.year if today.month >= 9 else today.year - 1
    return f"{start_year}/{start_year + 1}"
