from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.db import Base as CoreBase
from app.modules.renovation.db.base import Base as RenovationBase
from app.modules.renovation.models import (
    Contractor,
    ProgressUpdate,
    ProjectAssignment,
    RenovationProject,
)
from app.seed_demo_data import seed_all_demo_data


def test_demo_seed_populates_database_modules_idempotently():
    core_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    renovation_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    CoreBase.metadata.create_all(core_engine)
    RenovationBase.metadata.create_all(renovation_engine)
    core_sessions = sessionmaker(bind=core_engine, autoflush=False)
    renovation_sessions = sessionmaker(bind=renovation_engine, autoflush=False)

    try:
        with core_sessions() as core_db, renovation_sessions() as renovation_db:
            created = seed_all_demo_data(core_db, renovation_db)
        assert created == {
            "users": 6,
            "admission_programs": 4,
            "student_applications": 2,
            "students": 4,
            "renovation_contractors": 3,
            "renovation_projects": 5,
            "renovation_assignments": 4,
            "renovation_progress_updates": 4,
        }

        with core_sessions() as core_db, renovation_sessions() as renovation_db:
            repeated = seed_all_demo_data(core_db, renovation_db)
            assert repeated == {
                "users": 0,
                "admission_programs": 0,
                "student_applications": 0,
                "students": 0,
                "renovation_contractors": 0,
                "renovation_projects": 0,
                "renovation_assignments": 0,
                "renovation_progress_updates": 0,
            }
            assert renovation_db.query(Contractor).count() == 3
            assert renovation_db.query(RenovationProject).count() == 5
            assert renovation_db.query(ProjectAssignment).count() == 4
            assert renovation_db.query(ProgressUpdate).count() == 4
    finally:
        core_engine.dispose()
        renovation_engine.dispose()
