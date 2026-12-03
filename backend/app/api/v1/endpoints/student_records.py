from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from app.db.db import get_db
from app.models.models import Assessment, Grade, Student
from app.modules.renovation.api.deps import (
    bearer_scheme,
    get_current_principal,
    get_role_map,
    get_settings,
)
from app.modules.renovation.core.config import Settings
from app.modules.renovation.core.errors import AuthenticationError
from app.modules.renovation.core.security import Principal, RolePermissionMap
from app.records_catalog_demo import PROGRAMS, SPECIALTIES, catalog_filters
from app.student_records_demo import DEMO_STUDENTS, DemoStudent

router = APIRouter(prefix="/records", tags=["student records"])


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class RecordsModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class StudentListItem(RecordsModel):
    id: str
    student_id: str
    name: str
    email: str
    program_id: str
    program_name: str
    program_name_ar: str
    specialty: str
    specialty_ar: str
    level: str
    academic_year: str
    enrollment_status: str
    credits_acquired: int
    credits_target: int
    updated_at: datetime


class StudentPage(RecordsModel):
    items: list[StudentListItem]
    total: int
    page: int
    page_size: int


class ProgramFilter(RecordsModel):
    id: str
    name: str
    name_ar: str
    level: str
    specialty_id: str


class SpecialtyFilter(RecordsModel):
    id: str
    name: str
    name_ar: str


class RecordsFilters(RecordsModel):
    academic_years: list[str]
    programs: list[ProgramFilter]
    specialties: list[SpecialtyFilter]


class RecordsTotals(RecordsModel):
    students: int
    enrolled: int
    graduated: int
    programs: int
    specialties: int
    records_updated_30d: int


class CountByLevel(RecordsModel):
    level: str
    count: int


class CountByProgram(RecordsModel):
    program_id: str
    name: str
    name_ar: str
    level: str
    count: int


class CountBySpecialty(RecordsModel):
    specialty_id: str
    name: str
    name_ar: str
    count: int


class CountByYear(RecordsModel):
    academic_year: str
    count: int


class CountByStatus(RecordsModel):
    status: str
    count: int


class RecordsDashboard(RecordsModel):
    totals: RecordsTotals
    by_level: list[CountByLevel]
    by_program: list[CountByProgram]
    by_specialty: list[CountBySpecialty]
    by_year: list[CountByYear]
    by_status: list[CountByStatus]
    recently_updated: list["StudentListItem"]


class StudentProfile(RecordsModel):
    id: str
    student_id: str
    first_name: str
    last_name: str
    sex: Literal["M", "F"]
    birth_date: date
    birth_place: str
    nationality: str
    email: str
    phone: str
    address: str


class EnrollmentRecord(RecordsModel):
    academic_year: str
    program_id: str
    program_name: str
    program_name_ar: str
    level: str
    specialty: str
    specialty_ar: str
    version_id: str
    version_label: str
    is_current_version: bool
    enrollment_status: str
    outcome: str
    credits_acquired: int
    credits_total: int
    enrolled_at: date


class StudentCredits(RecordsModel):
    acquired: int
    target: int
    current_year_acquired: int


class ResultRules(RecordsModel):
    status: Literal["provisional", "official"]
    pass_mark: float
    compensation: str
    resit: str
    note: str | None = None


class StudentFile(RecordsModel):
    profile: StudentProfile
    current: StudentListItem
    enrollments: list[EnrollmentRecord]
    results: list[dict[str, object]]
    credits: StudentCredits
    rules: ResultRules
    updated_at: datetime


class ResultRow(RecordsModel):
    id: str
    student_record_id: str
    student_id: str
    student_name: str
    academic_year: str
    program_id: str
    program_name: str
    program_name_ar: str
    level: str
    version_label: str
    is_current_version: bool
    semester_name: str
    semester_number: int
    average: float | None
    status: Literal["validated", "compensated", "not_validated", "in_progress"]
    ue_validated: int
    ue_total: int
    credits_acquired: int
    credits_total: int
    compensated: bool
    resit: bool


class ResultsSummary(RecordsModel):
    rows: int
    validated: int
    compensated: int
    not_validated: int
    in_progress: int
    average_mark: float | None
    credits_acquired: int
    credits_total: int


class ResultsPage(RecordsModel):
    items: list[ResultRow]
    total: int
    page: int
    page_size: int


class ResultsOverview(RecordsModel):
    rules: ResultRules
    summary: ResultsSummary
    page: ResultsPage


def require_records_reader(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer_scheme)
    ],
    settings: Annotated[Settings, Depends(get_settings)],
    role_map: Annotated[RolePermissionMap, Depends(get_role_map)],
) -> Principal:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        principal = get_current_principal(credentials, settings, role_map)
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    if not principal.roles.intersection({"registrar", "dept_head"}):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return principal


RecordsReader = Annotated[Principal, Depends(require_records_reader)]
Database = Annotated[Session, Depends(get_db)]


def _list_item(record: DemoStudent, student: Student) -> StudentListItem:
    return StudentListItem(
        id=str(student.id),
        student_id=record.student_id,
        name=student.full_name,
        email=record.email,
        program_id=record.program_id,
        program_name=record.program_name,
        program_name_ar=record.program_name_ar,
        specialty=record.specialty,
        specialty_ar=record.specialty_ar,
        level=record.level,
        academic_year=record.academic_year,
        enrollment_status=record.enrollment_status,
        credits_acquired=record.credits_acquired,
        credits_target=record.credits_target,
        updated_at=datetime.now(timezone.utc),
    )


def _seeded_students(db: Session) -> list[tuple[DemoStudent, Student]]:
    students = {
        student.id: student
        for student in db.query(Student)
        .filter(Student.id.in_([record.id for record in DEMO_STUDENTS]))
        .all()
    }
    return [
        (record, students[record.id])
        for record in DEMO_STUDENTS
        if record.id in students and students[record.id].full_name == record.name
    ]


@router.get("/filters", response_model=RecordsFilters)
def get_records_filters(_: RecordsReader) -> RecordsFilters:
    return RecordsFilters.model_validate(catalog_filters())


@router.get("/dashboard", response_model=RecordsDashboard)
def get_records_dashboard(db: Database, _: RecordsReader) -> RecordsDashboard:
    records = _seeded_students(db)
    items = [_list_item(record, student) for record, student in records]
    status_counts = {
        state: sum(item.enrollment_status == state for item in items)
        for state in ("enrolled", "graduated", "suspended", "withdrawn")
    }
    year_counts: dict[str, int] = {}
    for record, _ in records:
        year_counts[record.academic_year] = year_counts.get(record.academic_year, 0) + 1

    return RecordsDashboard(
        totals=RecordsTotals(
            students=len(items),
            enrolled=status_counts["enrolled"],
            graduated=status_counts["graduated"],
            programs=len(PROGRAMS),
            specialties=len(SPECIALTIES),
            records_updated_30d=len(items),
        ),
        by_level=[
            CountByLevel(
                level=level,
                count=sum(item.level == level for item in items),
            )
            for level in ("L1", "L2", "L3", "M1", "M2")
        ],
        by_program=[
            CountByProgram(
                program_id=program_id,
                name=next(record.program_name for record, _ in records if record.program_id == program_id),
                name_ar=next(record.program_name_ar for record, _ in records if record.program_id == program_id),
                level=next(record.level for record, _ in records if record.program_id == program_id),
                count=sum(record.program_id == program_id for record, _ in records),
            )
            for program_id in sorted({record.program_id for record, _ in records})
        ],
        by_specialty=[
            CountBySpecialty(
                specialty_id=specialty_id,
                name=next(record.specialty for record, _ in records if record.specialty_id == specialty_id),
                name_ar=next(record.specialty_ar for record, _ in records if record.specialty_id == specialty_id),
                count=sum(record.specialty_id == specialty_id for record, _ in records),
            )
            for specialty_id in sorted({record.specialty_id for record, _ in records})
        ],
        by_year=[
            CountByYear(academic_year=year, count=count)
            for year, count in sorted(year_counts.items())
        ],
        by_status=[
            CountByStatus(status=state, count=count)
            for state, count in status_counts.items()
        ],
        recently_updated=sorted(items, key=lambda item: item.updated_at, reverse=True)[:7],
    )


def _published_subject_averages(db: Session, student_id: int) -> list[Decimal]:
    grades = (
        db.query(Grade, Assessment)
        .join(Assessment, Grade.assessment_id == Assessment.id)
        .filter(Grade.student_id == student_id, Grade.status == "published")
        .all()
    )
    totals: dict[int, tuple[Decimal, Decimal]] = {}
    for grade, assessment in grades:
        if grade.absence_code == "ABJ" or (grade.value is None and not grade.absence_code):
            continue
        mark = (
            Decimal(0)
            if grade.absence_code == "ABS"
            else (grade.value / assessment.max_score * Decimal(20))
        )
        points, weight = totals.get(assessment.subject_id, (Decimal(0), Decimal(0)))
        totals[assessment.subject_id] = (
            points + mark * assessment.weight,
            weight + assessment.weight,
        )
    return [
        (points / weight).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for points, weight in totals.values()
        if weight
    ]


@router.get("/results", response_model=ResultsOverview)
def get_student_results(
    db: Database,
    _: RecordsReader,
    q: str | None = None,
    academic_year: Annotated[str | None, Query(alias="academicYear")] = None,
    program_id: Annotated[str | None, Query(alias="programId")] = None,
    level: str | None = None,
    result_status: Annotated[
        Literal["validated", "compensated", "not_validated", "in_progress"] | None,
        Query(alias="status"),
    ] = None,
    sort: Literal[
        "studentName",
        "academicYear",
        "programName",
        "semesterNumber",
        "average",
        "creditsAcquired",
        "status",
    ] = "academicYear",
    direction: Annotated[Literal["asc", "desc"], Query(alias="dir")] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, alias="pageSize")] = 10,
) -> ResultsOverview:
    rows: list[ResultRow] = []
    for record, student in _seeded_students(db):
        subject_averages = _published_subject_averages(db, student.id)
        average = (
            sum(subject_averages, Decimal(0)) / len(subject_averages)
            if subject_averages
            else None
        )
        average_value = (
            float(average.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
            if average is not None
            else None
        )
        row_status: Literal[
            "validated", "compensated", "not_validated", "in_progress"
        ] = (
            "in_progress"
            if average_value is None
            else "validated"
            if average_value >= 10
            else "not_validated"
        )
        rows.append(
            ResultRow(
                id=f"{student.id}-{record.academic_year}-S1",
                student_record_id=str(student.id),
                student_id=record.student_id,
                student_name=student.full_name,
                academic_year=record.academic_year,
                program_id=record.program_id,
                program_name=record.program_name,
                program_name_ar=record.program_name_ar,
                level=record.level,
                version_label="Demo curriculum 2025",
                is_current_version=record.academic_year == "2025/2026",
                semester_name="Semester 1",
                semester_number=1,
                average=average_value,
                status=row_status,
                ue_validated=sum(mark >= 10 for mark in subject_averages),
                ue_total=len(subject_averages),
                credits_acquired=record.credits_acquired,
                credits_total=record.credits_target,
                compensated=False,
                resit=False,
            )
        )

    if q:
        needle = q.strip().casefold()
        rows = [
            row
            for row in rows
            if needle in row.student_name.casefold() or needle in row.student_id.casefold()
        ]
    if academic_year:
        rows = [row for row in rows if row.academic_year == academic_year]
    if program_id:
        rows = [row for row in rows if row.program_id == program_id]
    if level:
        rows = [row for row in rows if row.level == level]
    if result_status:
        rows = [row for row in rows if row.status == result_status]

    status_counts = {
        state: sum(row.status == state for row in rows)
        for state in ("validated", "compensated", "not_validated", "in_progress")
    }
    graded = [row.average for row in rows if row.average is not None]
    summary = ResultsSummary(
        rows=len(rows),
        validated=status_counts["validated"],
        compensated=status_counts["compensated"],
        not_validated=status_counts["not_validated"],
        in_progress=status_counts["in_progress"],
        average_mark=round(sum(graded) / len(graded), 2) if graded else None,
        credits_acquired=sum(row.credits_acquired for row in rows),
        credits_total=sum(row.credits_total for row in rows),
    )
    sorters = {
        "studentName": lambda row: row.student_name.casefold(),
        "academicYear": lambda row: row.academic_year,
        "programName": lambda row: row.program_name.casefold(),
        "semesterNumber": lambda row: row.semester_number,
        "average": lambda row: row.average if row.average is not None else -1,
        "creditsAcquired": lambda row: row.credits_acquired,
        "status": lambda row: row.status,
    }
    rows.sort(key=sorters[sort], reverse=direction == "desc")
    start = (page - 1) * page_size
    page_result = ResultsPage(
        items=rows[start : start + page_size],
        total=len(rows),
        page=page,
        page_size=page_size,
    )
    return ResultsOverview(
        rules=ResultRules(
            status="provisional",
            pass_mark=10,
            compensation="No compensation rule is configured for the synthetic demo data.",
            resit="No resit rule is configured for the synthetic demo data.",
            note="Synthetic analytics based on published demo grades; not official results.",
        ),
        summary=summary,
        page=page_result,
    )


@router.get("/students", response_model=StudentPage)
def list_students(
    db: Database,
    _: RecordsReader,
    q: str | None = None,
    academic_year: Annotated[str | None, Query(alias="academicYear")] = None,
    program_id: Annotated[str | None, Query(alias="programId")] = None,
    specialty_id: Annotated[str | None, Query(alias="specialtyId")] = None,
    level: str | None = None,
    enrollment_status: Annotated[str | None, Query(alias="enrollmentStatus")] = None,
    sort: Literal[
        "name",
        "studentId",
        "academicYear",
        "programName",
        "level",
        "enrollmentStatus",
        "creditsAcquired",
        "updatedAt",
    ] = "name",
    direction: Annotated[Literal["asc", "desc"], Query(alias="dir")] = "asc",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, alias="pageSize")] = 10,
) -> StudentPage:
    rows = [_list_item(record, student) for record, student in _seeded_students(db)]
    if q:
        needle = q.strip().casefold()
        rows = [
            row
            for row in rows
            if needle in row.name.casefold()
            or needle in row.student_id.casefold()
            or needle in row.email.casefold()
        ]
    if academic_year:
        rows = [row for row in rows if row.academic_year == academic_year]
    if program_id:
        rows = [row for row in rows if row.program_id == program_id]
    if specialty_id:
        specialty_by_student = {
            str(record.id): record.specialty_id for record in DEMO_STUDENTS
        }
        rows = [row for row in rows if specialty_by_student.get(row.id) == specialty_id]
    if level:
        rows = [row for row in rows if row.level == level]
    if enrollment_status:
        rows = [row for row in rows if row.enrollment_status == enrollment_status]

    sort_values = {
        "name": lambda row: row.name.casefold(),
        "studentId": lambda row: row.student_id,
        "academicYear": lambda row: row.academic_year,
        "programName": lambda row: row.program_name.casefold(),
        "level": lambda row: row.level,
        "enrollmentStatus": lambda row: row.enrollment_status,
        "creditsAcquired": lambda row: row.credits_acquired,
        "updatedAt": lambda row: row.updated_at,
    }
    rows.sort(key=sort_values[sort], reverse=direction == "desc")
    total = len(rows)
    start = (page - 1) * page_size
    return StudentPage(items=rows[start : start + page_size], total=total, page=page, page_size=page_size)


@router.get("/students/{student_id}", response_model=StudentFile)
def get_student_file(student_id: str, db: Database, _: RecordsReader) -> StudentFile:
    selected = next((record for record in DEMO_STUDENTS if str(record.id) == student_id), None)
    student = db.get(Student, selected.id) if selected else None
    if selected is None or student is None or student.full_name != selected.name:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student record not found")

    current = _list_item(selected, student)
    return StudentFile(
        profile=StudentProfile(
            id=str(student.id),
            student_id=selected.student_id,
            first_name=selected.first_name,
            last_name=selected.last_name,
            sex=selected.sex,
            birth_date=selected.birth_date,
            birth_place=selected.birth_place,
            nationality="Algerian",
            email=selected.email,
            phone=selected.phone,
            address=selected.address,
        ),
        current=current,
        enrollments=[
            EnrollmentRecord(
                academic_year=selected.academic_year,
                program_id=selected.program_id,
                program_name=selected.program_name,
                program_name_ar=selected.program_name_ar,
                level=selected.level,
                specialty=selected.specialty,
                specialty_ar=selected.specialty_ar,
                version_id="demo-2025",
                version_label="Demo curriculum 2025",
                is_current_version=selected.academic_year == "2025/2026",
                enrollment_status=selected.enrollment_status,
                outcome=selected.outcome,
                credits_acquired=selected.credits_acquired,
                credits_total=selected.credits_target,
                enrolled_at=selected.enrolled_at,
            )
        ],
        results=[],
        credits=StudentCredits(
            acquired=selected.credits_acquired,
            target=selected.credits_target,
            current_year_acquired=selected.credits_acquired,
        ),
        rules=ResultRules(
            status="provisional",
            pass_mark=10,
            compensation="Demo only; official LMD rules have not been configured.",
            resit="Demo only; official resit rules have not been configured.",
            note="Synthetic frontend test record. Results are not official.",
        ),
        updated_at=current.updated_at,
    )
