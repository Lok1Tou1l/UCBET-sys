from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


def to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class StudentAdmissionsModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class StudentIdentityInput(StudentAdmissionsModel):
    first_name: str = Field(default="", max_length=80)
    last_name: str = Field(default="", max_length=80)
    sex: str = Field(default="", pattern=r"^(|M|F)$")
    birth_date: date | None = None
    birth_place: str = Field(default="", max_length=120)
    nationality: str = Field(default="", max_length=80)
    phone: str = Field(default="", max_length=32)
    address: str = Field(default="", max_length=240)

    @field_validator("birth_date", mode="before")
    @classmethod
    def blank_birth_date_to_none(cls, value: object) -> object:
        return None if value == "" else value


class AcademicBackgroundInput(StudentAdmissionsModel):
    baccalaureate_year: int | None = Field(default=None, ge=1980, le=2100)
    baccalaureate_stream: str = Field(default="", max_length=100)
    baccalaureate_average: float | None = Field(default=None, ge=0, le=20)
    previous_institution: str | None = Field(default=None, max_length=160)
    previous_degree: str | None = Field(default=None, max_length=100)


class StudentApplicationInput(StudentAdmissionsModel):
    program_id: str = Field(default="", max_length=64)
    student: StudentIdentityInput
    academic: AcademicBackgroundInput


class AdmissionProgramRead(StudentAdmissionsModel):
    id: str
    name: str
    name_ar: str


class StudentApplicationRead(StudentApplicationInput):
    id: str
    reference: str | None
    status: str
    academic_year: str
    updated_at: datetime
    decision_comment: str | None = None
    program_name: str | None = None
    program_name_ar: str | None = None
