"""Synthetic student records for local frontend integration testing."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.db import SessionLocal
from app.models.models import Assessment, Grade, Student, Subject
from app.models.user import User
from app.seed import seed


@dataclass(frozen=True)
class DemoStudent:
    id: int
    student_id: str
    first_name: str
    last_name: str
    sex: str
    birth_date: str
    birth_place: str
    email: str
    phone: str
    address: str
    program_id: str
    program_name: str
    program_name_ar: str
    specialty_id: str
    specialty: str
    specialty_ar: str
    level: str
    academic_year: str
    enrollment_status: str
    outcome: str
    credits_acquired: int
    credits_target: int
    enrolled_at: str

    @property
    def name(self) -> str:
        return f"{self.first_name} {self.last_name}"


DEMO_STUDENTS = (
    DemoStudent(
        id=990001,
        student_id="20250001",
        first_name="Amel",
        last_name="Benali",
        sex="F",
        birth_date="2005-04-12",
        birth_place="Demo City",
        email="amel.benali@student.example.test",
        phone="000-000-0001",
        address="Demo Campus, Building A",
        program_id="prg-si-l1",
        program_name="Licence in Information Systems",
        program_name_ar="Informatique",
        specialty_id="sp-si",
        specialty="Information Systems",
        specialty_ar="نظم المعلومات",
        level="L1",
        academic_year="2025/2026",
        enrollment_status="enrolled",
        outcome="in_progress",
        credits_acquired=24,
        credits_target=60,
        enrolled_at="2025-09-15",
    ),
    DemoStudent(
        id=990002,
        student_id="20250002",
        first_name="Yacine",
        last_name="Haddad",
        sex="M",
        birth_date="2004-11-03",
        birth_place="Demo City",
        email="yacine.haddad@student.example.test",
        phone="000-000-0002",
        address="Demo Campus, Building B",
        program_id="prg-si-l1",
        program_name="Licence in Information Systems",
        program_name_ar="Informatique",
        specialty_id="sp-si",
        specialty="Information Systems",
        specialty_ar="نظم المعلومات",
        level="L1",
        academic_year="2025/2026",
        enrollment_status="enrolled",
        outcome="in_progress",
        credits_acquired=36,
        credits_target=60,
        enrolled_at="2025-09-15",
    ),
    DemoStudent(
        id=990003,
        student_id="20240003",
        first_name="Lina",
        last_name="Ouali",
        sex="F",
        birth_date="2003-08-21",
        birth_place="Demo City",
        email="lina.ouali@student.example.test",
        phone="000-000-0003",
        address="Demo Campus, Building C",
        program_id="prg-si-l1",
        program_name="Licence in Information Systems",
        program_name_ar="Informatique",
        specialty_id="sp-si",
        specialty="Information Systems",
        specialty_ar="نظم المعلومات",
        level="L1",
        academic_year="2024/2025",
        enrollment_status="graduated",
        outcome="graduated",
        credits_acquired=60,
        credits_target=60,
        enrolled_at="2024-09-15",
    ),
    DemoStudent(
        id=990004,
        student_id="20240004",
        first_name="Samir",
        last_name="Cherif",
        sex="M",
        birth_date="2003-02-17",
        birth_place="Demo City",
        email="samir.cherif@student.example.test",
        phone="000-000-0004",
        address="Demo Campus, Building D",
        program_id="prg-str-l1",
        program_name="Licence in Structures",
        program_name_ar="ليسانس الهياكل",
        specialty_id="sp-struct",
        specialty="Structures",
        specialty_ar="الهياكل",
        level="L1",
        academic_year="2024/2025",
        enrollment_status="suspended",
        outcome="repeated",
        credits_acquired=24,
        credits_target=60,
        enrolled_at="2024-09-15",
    ),
)

DEMO_SUBJECTS = (
    ("DEMO - Introductory Mathematics", (Decimal("14.50"), Decimal("12.00"), Decimal("16.00"), Decimal("8.50"))),
    ("DEMO - Programming Fundamentals", (Decimal("16.00"), Decimal("13.50"), Decimal("15.00"), Decimal("9.00"))),
    ("DEMO - Academic Writing", (Decimal("13.00"), Decimal("15.50"), Decimal("14.00"), Decimal("11.00"))),
)


def seed_demo_student_records(db: Session) -> int:
    """Insert synthetic students and published grades once; return the number of students added."""
    created = 0
    for record in DEMO_STUDENTS:
        student = db.get(Student, record.id)
        if student is not None and student.full_name != record.name:
            raise ValueError(f"Cannot seed demo student ID {record.id}: that ID is already in use.")
        if student is None:
            db.add(Student(id=record.id, full_name=record.name))
            created += 1

    teacher = db.query(User).filter(User.login_id == "teacher01").first()
    if teacher is None:
        seed(db)
        teacher = db.query(User).filter(User.login_id == "teacher01").one()

    for subject_name, marks in DEMO_SUBJECTS:
        subject = db.query(Subject).filter(Subject.name == subject_name).first()
        if subject is None:
            subject = Subject(name=subject_name)
            db.add(subject)
            db.flush()

        for assessment_type, weight in (("micro", Decimal("0.40")), ("exam", Decimal("0.60"))):
            assessment = (
                db.query(Assessment)
                .filter(
                    Assessment.subject_id == subject.id,
                    Assessment.type == assessment_type,
                )
                .first()
            )
            if assessment is None:
                assessment = Assessment(
                    subject_id=subject.id,
                    type=assessment_type,
                    weight=weight,
                    max_score=Decimal("20.00"),
                )
                db.add(assessment)
                db.flush()

            for record, mark in zip(DEMO_STUDENTS, marks, strict=True):
                grade = (
                    db.query(Grade)
                    .filter(
                        Grade.assessment_id == assessment.id,
                        Grade.student_id == record.id,
                    )
                    .first()
                )
                if grade is None:
                    db.add(
                        Grade(
                            assessment_id=assessment.id,
                            student_id=record.id,
                            value=mark,
                            status="published",
                            locked=True,
                            source="manual",
                            created_by=teacher.id,
                        )
                    )

    db.commit()
    return created


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed synthetic student records for local testing.")
    parser.add_argument(
        "--confirm-demo-data",
        action="store_true",
        required=True,
        help="confirm that the configured SQLite database is a local development database",
    )
    parser.parse_args()
    if not settings.DATABASE_URL.startswith("sqlite:///"):
        parser.error("synthetic student data can only be seeded into a local SQLite database")

    with SessionLocal() as db:
        print(f"Added {seed_demo_student_records(db)} synthetic student records")


if __name__ == "__main__":
    main()
