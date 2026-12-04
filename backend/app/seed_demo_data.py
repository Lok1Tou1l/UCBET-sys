"""Seed synthetic records across the database-backed demo modules."""
from __future__ import annotations

import argparse
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.admissions_student_demo import seed_demo_admissions
from app.core.config import settings as core_settings
from app.db.db import SessionLocal
from app.modules.renovation.core.config import get_settings as get_renovation_settings
from app.modules.renovation.db.base import Base as RenovationBase
from app.modules.renovation.db.session import Database as RenovationDatabase
from app.modules.renovation.models import (
    ActivityLog,
    Contractor,
    ContractorStatus,
    ProgressUpdate,
    ProjectAssignment,
    ProjectStatus,
    ProjectStatusHistory,
    RenovationProject,
)
from app.modules.renovation.utils.time import utcnow
from app.seed import seed as seed_users
from app.student_records_demo import seed_demo_student_records

DEMO_ACTOR = "demo-seed"

DEMO_CONTRACTORS = (
    {
        "company_name": "Demo Atlas Construction",
        "registration_number": "DEMO-REG-ATLAS-01",
        "contact_name": "Nadia Demo",
        "email": "atlas@example.test",
        "phone": "+213 555 000 101",
        "address": "Demo Industrial Zone, Block A",
        "city": "Demo City",
        "specialty": "Structural works",
        "status": ContractorStatus.ACTIVE,
        "notes": "Synthetic contractor record for local frontend testing.",
    },
    {
        "company_name": "Demo Cedar Engineering",
        "registration_number": "DEMO-REG-CEDAR-02",
        "contact_name": "Karim Demo",
        "email": "cedar@example.test",
        "phone": "+213 555 000 102",
        "address": "Demo Industrial Zone, Block B",
        "city": "Demo City",
        "specialty": "Electrical systems",
        "status": ContractorStatus.ACTIVE,
        "notes": "Synthetic contractor record for local frontend testing.",
    },
    {
        "company_name": "Demo Horizon Works",
        "registration_number": "DEMO-REG-HORIZON-03",
        "contact_name": "Samira Demo",
        "email": "horizon@example.test",
        "phone": "+213 555 000 103",
        "address": "Demo Industrial Zone, Block C",
        "city": "Demo City",
        "specialty": "Finishing works",
        "status": ContractorStatus.INACTIVE,
        "notes": "Synthetic inactive contractor record for local frontend testing.",
    },
)

DEMO_PROJECTS = (
    {
        "reference_code": "DEMO-REN-001",
        "title": "Demo Library Roof Renewal",
        "description": "Synthetic project for testing the renovation dashboard and project list.",
        "building": "Demo Central Library",
        "location": "North Campus",
        "status": ProjectStatus.ACTIVE,
        "start_days_ago": 55,
        "end_days_from_now": 65,
        "progress_percent": 45,
        "current_phase": "structural",
        "contractor_registration": "DEMO-REG-ATLAS-01",
        "progress_note": "Roof structure replacement is underway.",
    },
    {
        "reference_code": "DEMO-REN-002",
        "title": "Demo Science Lab Electrical Upgrade",
        "description": "Synthetic project with a recent progress update.",
        "building": "Demo Science Building",
        "location": "East Campus",
        "status": ProjectStatus.ACTIVE,
        "start_days_ago": 30,
        "end_days_from_now": 100,
        "progress_percent": 25,
        "current_phase": "preparation",
        "contractor_registration": "DEMO-REG-CEDAR-02",
        "progress_note": "Cable routing and safety checks are in progress.",
    },
    {
        "reference_code": "DEMO-REN-003",
        "title": "Demo Residence Hall Refurbishment",
        "description": "Synthetic paused project for testing status filters.",
        "building": "Demo Residence Hall",
        "location": "South Campus",
        "status": ProjectStatus.PAUSED,
        "start_days_ago": 90,
        "end_days_from_now": 20,
        "progress_percent": 60,
        "current_phase": "finishing",
        "contractor_registration": "DEMO-REG-ATLAS-01",
        "progress_note": "Interior finishing paused pending material delivery.",
    },
    {
        "reference_code": "DEMO-REN-004",
        "title": "Demo Administration Accessibility Works",
        "description": "Synthetic completed project for testing historical records.",
        "building": "Demo Administration Building",
        "location": "Central Campus",
        "status": ProjectStatus.COMPLETED,
        "start_days_ago": 180,
        "end_days_from_now": -20,
        "progress_percent": 100,
        "current_phase": "handover",
        "contractor_registration": "DEMO-REG-CEDAR-02",
        "progress_note": "Accessibility work is complete and handed over.",
    },
    {
        "reference_code": "DEMO-REN-005",
        "title": "Demo Lecture Hall Seating Plan",
        "description": "Synthetic unassigned planned project for testing empty assignments.",
        "building": "Demo Lecture Hall",
        "location": "West Campus",
        "status": ProjectStatus.PLANNED,
        "start_days_ago": -15,
        "end_days_from_now": 75,
        "progress_percent": 0,
        "current_phase": "preparation",
        "contractor_registration": None,
        "progress_note": None,
    },
)


def _aware_days_ago(days: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=days)


def seed_demo_renovation(db: Session) -> dict[str, int]:
    """Insert synthetic contractors, projects, histories and progress updates once."""
    created = {"contractors": 0, "projects": 0, "assignments": 0, "progress_updates": 0}
    contractors: dict[str, Contractor] = {}

    for data in DEMO_CONTRACTORS:
        contractor = (
            db.query(Contractor)
            .filter(Contractor.registration_number == data["registration_number"])
            .first()
        )
        if contractor is not None:
            if contractor.company_name != data["company_name"]:
                raise ValueError(
                    f"Demo contractor registration {data['registration_number']} is already in use."
                )
        else:
            contractor = Contractor(**data, created_by=DEMO_ACTOR)
            db.add(contractor)
            db.flush()
            created["contractors"] += 1
        contractors[data["registration_number"]] = contractor

    for data in DEMO_PROJECTS:
        project = (
            db.query(RenovationProject)
            .filter(RenovationProject.reference_code == data["reference_code"])
            .first()
        )
        start_date = date.today() - timedelta(days=data["start_days_ago"])
        end_date = date.today() + timedelta(days=data["end_days_from_now"])
        if project is not None:
            if project.title != data["title"]:
                raise ValueError(
                    f"Demo project reference {data['reference_code']} is already in use."
                )
        else:
            project = RenovationProject(
                reference_code=data["reference_code"],
                title=data["title"],
                description=data["description"],
                building=data["building"],
                location=data["location"],
                status=data["status"],
                planned_start_date=start_date,
                planned_end_date=end_date,
                actual_start_date=start_date if data["status"] != ProjectStatus.PLANNED else None,
                actual_end_date=end_date if data["status"] == ProjectStatus.COMPLETED else None,
                progress_percent=data["progress_percent"],
                current_phase=data["current_phase"],
                created_by=DEMO_ACTOR,
            )
            db.add(project)
            db.flush()
            created["projects"] += 1
            db.add(
                ProjectStatusHistory(
                    project_id=project.id,
                    from_status=None,
                    to_status=data["status"],
                    reason="Initial synthetic demo state",
                    changed_by=DEMO_ACTOR,
                    changed_at=_aware_days_ago(max(data["start_days_ago"], 0)),
                )
            )

        registration = data["contractor_registration"]
        if registration:
            assignment = (
                db.query(ProjectAssignment)
                .filter(
                    ProjectAssignment.project_id == project.id,
                    ProjectAssignment.contractor_id == contractors[registration].id,
                )
                .first()
            )
            if assignment is None:
                assigned_at = _aware_days_ago(max(data["start_days_ago"], 0))
                ended_at = (
                    _aware_days_ago(10)
                    if data["status"] == ProjectStatus.COMPLETED
                    else None
                )
                db.add(
                    ProjectAssignment(
                        project_id=project.id,
                        contractor_id=contractors[registration].id,
                        note="Synthetic assignment for local frontend testing.",
                        assigned_at=assigned_at,
                        assigned_by=DEMO_ACTOR,
                        ended_at=ended_at,
                        ended_by=DEMO_ACTOR if ended_at else None,
                        end_reason="Demo project completed" if ended_at else None,
                    )
                )
                created["assignments"] += 1

        if data["progress_note"]:
            update = (
                db.query(ProgressUpdate)
                .filter(
                    ProgressUpdate.project_id == project.id,
                    ProgressUpdate.reported_by == DEMO_ACTOR,
                )
                .first()
            )
            if update is None:
                db.add(
                    ProgressUpdate(
                        project_id=project.id,
                        percent=data["progress_percent"],
                        previous_percent=0,
                        phase=data["current_phase"],
                        note=data["progress_note"],
                        reported_by=DEMO_ACTOR,
                        reported_at=_aware_days_ago(3),
                    )
                )
                created["progress_updates"] += 1

        activity = (
            db.query(ActivityLog)
            .filter(
                ActivityLog.entity_type == "project",
                ActivityLog.entity_id == project.id,
                ActivityLog.actor_id == DEMO_ACTOR,
            )
            .first()
        )
        if activity is None:
            db.add(
                ActivityLog(
                    actor_id=DEMO_ACTOR,
                    action="created",
                    entity_type="project",
                    entity_id=project.id,
                    project_id=project.id,
                    summary=f"Created synthetic project {project.reference_code}",
                    created_at=_aware_days_ago(5),
                )
            )

    db.commit()
    return created


def seed_all_demo_data(core_db: Session, renovation_db: Session) -> dict[str, int]:
    users_created = seed_users(core_db)
    admissions_counts = seed_demo_admissions(core_db)
    students_created = seed_demo_student_records(core_db)
    renovation_counts = seed_demo_renovation(renovation_db)
    return {
        "users": users_created,
        **admissions_counts,
        "students": students_created,
        "renovation_contractors": renovation_counts["contractors"],
        "renovation_projects": renovation_counts["projects"],
        "renovation_assignments": renovation_counts["assignments"],
        "renovation_progress_updates": renovation_counts["progress_updates"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Seed synthetic data into the local core and renovation databases."
    )
    parser.add_argument(
        "--confirm-demo-data",
        action="store_true",
        required=True,
        help="confirm that the configured databases are local development SQLite databases",
    )
    parser.parse_args()

    renovation_settings = get_renovation_settings()
    if not core_settings.DATABASE_URL.startswith("sqlite:///"):
        parser.error("core demo seeding is restricted to local SQLite databases")
    if not renovation_settings.is_sqlite:
        parser.error("renovation demo seeding is restricted to local SQLite databases")
    if renovation_settings.environment == "production":
        parser.error("demo data cannot be seeded when Renovation is configured for production")

    database = RenovationDatabase(renovation_settings.database_url)
    try:
        if renovation_settings.environment in {"development", "test"}:
            RenovationBase.metadata.create_all(bind=database.engine)
        with SessionLocal() as core_db, database.session_factory() as renovation_db:
            counts = seed_all_demo_data(core_db, renovation_db)
            print("Created synthetic demo rows: " + ", ".join(f"{key}={value}" for key, value in counts.items()))
    finally:
        database.dispose()


if __name__ == "__main__":
    main()
