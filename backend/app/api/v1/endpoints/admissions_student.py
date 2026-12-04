from datetime import date, datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_roles
from app.modules.renovation.core.errors import BusinessValidationError
from app.models.admissions import AdmissionProgram, StudentApplication
from app.models.user import User
from app.schemas.admissions_student import (
    AdmissionProgramRead,
    AcademicBackgroundInput,
    StudentApplicationInput,
    StudentApplicationRead,
    StudentIdentityInput,
)

router = APIRouter(
    prefix="/admissions",
    tags=["student admissions"],
    dependencies=[Depends(require_roles("student"))],
)


def current_academic_year(today: date | None = None) -> str:
    today = today or date.today()
    start_year = today.year if today.month >= 9 else today.year - 1
    return f"{start_year}/{start_year + 1}"


def _get_or_create_application(db: Session, user: User) -> StudentApplication:
    academic_year = current_academic_year()
    application = (
        db.query(StudentApplication)
        .filter(
            StudentApplication.user_id == user.id,
            StudentApplication.academic_year == academic_year,
        )
        .first()
    )
    if application is None:
        application = StudentApplication(user_id=user.id, academic_year=academic_year)
        db.add(application)
        db.flush()
    return application


def _application_response(
    db: Session,
    application: StudentApplication,
) -> StudentApplicationRead:
    program = db.get(AdmissionProgram, application.program_id) if application.program_id else None
    return StudentApplicationRead(
        id=str(application.id),
        reference=application.reference,
        status=application.status,
        academic_year=application.academic_year,
        updated_at=application.updated_at or datetime.now(timezone.utc),
        decision_comment=application.decision_comment,
        program_id=application.program_id or "",
        program_name=program.name if program else None,
        program_name_ar=program.name_ar if program else None,
        student=StudentIdentityInput(
            first_name=application.first_name,
            last_name=application.last_name,
            sex=application.sex,
            birth_date=application.birth_date,
            birth_place=application.birth_place,
            nationality=application.nationality,
            phone=application.phone,
            address=application.address,
        ),
        academic=AcademicBackgroundInput(
            baccalaureate_year=application.baccalaureate_year,
            baccalaureate_stream=application.baccalaureate_stream,
            baccalaureate_average=(
                float(application.baccalaureate_average)
                if application.baccalaureate_average is not None
                else None
            ),
            previous_institution=application.previous_institution,
            previous_degree=application.previous_degree,
        ),
    )


def _ensure_editable(application: StudentApplication) -> None:
    if application.status not in {"draft", "needs_correction"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This application can no longer be edited.",
        )


def _apply_input(
    db: Session,
    application: StudentApplication,
    data: StudentApplicationInput,
) -> None:
    program_id = data.program_id.strip()
    if program_id and db.get(AdmissionProgram, program_id) is None:
        raise BusinessValidationError("Selected program does not exist.")

    application.program_id = program_id or None
    application.first_name = data.student.first_name.strip()
    application.last_name = data.student.last_name.strip()
    application.sex = data.student.sex
    application.birth_date = data.student.birth_date
    application.birth_place = data.student.birth_place.strip()
    application.nationality = data.student.nationality.strip()
    application.phone = data.student.phone.strip()
    application.address = data.student.address.strip()
    application.baccalaureate_year = data.academic.baccalaureate_year
    application.baccalaureate_stream = data.academic.baccalaureate_stream.strip()
    application.baccalaureate_average = (
        Decimal(str(data.academic.baccalaureate_average))
        if data.academic.baccalaureate_average is not None
        else None
    )
    application.previous_institution = data.academic.previous_institution
    application.previous_degree = data.academic.previous_degree
    application.updated_at = datetime.now(timezone.utc)


def _validate_submission(application: StudentApplication) -> None:
    required_fields = {
        "programId": application.program_id,
        "student.firstName": application.first_name,
        "student.lastName": application.last_name,
        "student.sex": application.sex,
        "student.birthDate": application.birth_date,
        "student.birthPlace": application.birth_place,
        "student.nationality": application.nationality,
        "student.phone": application.phone,
        "student.address": application.address,
        "academic.baccalaureateYear": application.baccalaureate_year,
        "academic.baccalaureateStream": application.baccalaureate_stream,
        "academic.baccalaureateAverage": application.baccalaureate_average,
    }
    missing = [
        field
        for field, value in required_fields.items()
        if value is None or value == ""
    ]
    if missing:
        raise BusinessValidationError(
            "Complete all required application fields before submitting.",
            details={field: "This field is required." for field in missing},
        )


@router.get("/programs", response_model=list[AdmissionProgramRead])
def list_programs(db: Session = Depends(get_db)) -> list[AdmissionProgram]:
    return (
        db.query(AdmissionProgram)
        .filter(AdmissionProgram.is_active.is_(True))
        .order_by(AdmissionProgram.level, AdmissionProgram.name)
        .all()
    )


@router.get("/me/application", response_model=StudentApplicationRead)
def get_my_application(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("student")),
) -> StudentApplicationRead:
    application = (
        db.query(StudentApplication)
        .filter(
            StudentApplication.user_id == user.id,
            StudentApplication.academic_year == current_academic_year(),
        )
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Application not found.")
    return _application_response(db, application)


@router.put("/me/application", response_model=StudentApplicationRead)
def save_my_application(
    data: StudentApplicationInput,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("student")),
) -> StudentApplicationRead:
    application = _get_or_create_application(db, user)
    _ensure_editable(application)
    _apply_input(db, application, data)
    db.commit()
    db.refresh(application)
    return _application_response(db, application)


@router.post("/me/application/submit", response_model=StudentApplicationRead)
def submit_my_application(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles("student")),
) -> StudentApplicationRead:
    application = _get_or_create_application(db, user)
    _ensure_editable(application)
    _validate_submission(application)
    application.status = "submitted"
    application.submitted_at = datetime.now(timezone.utc)
    application.updated_at = application.submitted_at
    application.reference = application.reference or f"ADM-{application.academic_year.replace('/', '-')}-{application.id:06d}"
    db.commit()
    db.refresh(application)
    return _application_response(db, application)
