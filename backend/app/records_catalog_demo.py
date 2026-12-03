"""Small synthetic academic catalogue used by the local presentation API."""
from __future__ import annotations

from typing import Any


DOMAINS: list[dict[str, Any]] = [
    {
        "id": "dom-mi",
        "code": "MI",
        "name": "Mathematics and Computer Science",
        "nameAr": "الرياضيات والإعلام الآلي",
        "description": "Mathematics, software, and data science programs.",
    },
    {
        "id": "dom-st",
        "code": "ST",
        "name": "Science and Technology",
        "nameAr": "العلوم والتكنولوجيا",
        "description": "Engineering and applied technology programs.",
    },
]
FIELDS: list[dict[str, Any]] = [
    {
        "id": "fld-info",
        "code": "INF",
        "domainId": "dom-mi",
        "name": "Computer Science",
        "nameAr": "الإعلام الآلي",
        "description": "Software engineering and information systems.",
    },
    {
        "id": "fld-gc",
        "code": "GC",
        "domainId": "dom-st",
        "name": "Civil Engineering",
        "nameAr": "الهندسة المدنية",
        "description": "Construction, structures, and public works.",
    },
]
SPECIALTIES: list[dict[str, Any]] = [
    {
        "id": "sp-si",
        "code": "SI",
        "fieldId": "fld-info",
        "name": "Information Systems",
        "nameAr": "نظم المعلومات",
        "description": "Software systems and database design.",
    },
    {
        "id": "sp-struct",
        "code": "STR",
        "fieldId": "fld-gc",
        "name": "Structures",
        "nameAr": "الهياكل",
        "description": "Structural analysis and construction materials.",
    },
]
PROGRAMS: list[dict[str, Any]] = [
    {
        "id": "prg-si-l1",
        "code": "SI-L1",
        "level": "L1",
        "cycle": "licence",
        "specialtyId": "sp-si",
        "name": "Licence in Information Systems",
        "nameAr": "ليسانس نظم المعلومات",
        "totalCredits": 60,
        "studentCount": 3,
    },
    {
        "id": "prg-str-l1",
        "code": "STR-L1",
        "level": "L1",
        "cycle": "licence",
        "specialtyId": "sp-struct",
        "name": "Licence in Structures",
        "nameAr": "ليسانس الهياكل",
        "totalCredits": 60,
        "studentCount": 1,
    },
]

_domain_by_id = {row["id"]: row for row in DOMAINS}
_field_by_id = {row["id"]: row for row in FIELDS}
_specialty_by_id = {row["id"]: row for row in SPECIALTIES}


def _domain_row(domain: dict[str, Any]) -> dict[str, Any]:
    return {
        **domain,
        "fieldCount": sum(field["domainId"] == domain["id"] for field in FIELDS),
    }


def _field_row(field: dict[str, Any]) -> dict[str, Any]:
    domain = _domain_by_id[field["domainId"]]
    return {
        **field,
        "domainName": domain["name"],
        "domainNameAr": domain["nameAr"],
        "specialtyCount": sum(item["fieldId"] == field["id"] for item in SPECIALTIES),
    }


def _specialty_row(specialty: dict[str, Any]) -> dict[str, Any]:
    field = _field_by_id[specialty["fieldId"]]
    domain = _domain_by_id[field["domainId"]]
    return {
        **specialty,
        "fieldName": field["name"],
        "fieldNameAr": field["nameAr"],
        "domainId": domain["id"],
        "domainName": domain["name"],
        "programCount": sum(program["specialtyId"] == specialty["id"] for program in PROGRAMS),
    }


def _program_row(program: dict[str, Any]) -> dict[str, Any]:
    specialty = _specialty_by_id[program["specialtyId"]]
    field = _field_by_id[specialty["fieldId"]]
    domain = _domain_by_id[field["domainId"]]
    return {
        **program,
        "specialtyName": specialty["name"],
        "specialtyNameAr": specialty["nameAr"],
        "fieldName": field["name"],
        "domainName": domain["name"],
        "versions": [
            {
                "id": f'{program["id"]}-v1',
                "label": "Demo curriculum 2023",
                "startYear": 2023,
                "endYear": 2024,
                "isCurrent": False,
            },
            {
                "id": f'{program["id"]}-v2',
                "label": "Demo curriculum 2025",
                "startYear": 2025,
                "endYear": None,
                "isCurrent": True,
            },
        ],
        "currentVersionId": f'{program["id"]}-v2',
    }


def _make_academic_structure() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    semesters: list[dict[str, Any]] = []
    units: list[dict[str, Any]] = []
    subjects: list[dict[str, Any]] = []
    subject_names = {
        "prg-si-l1": [
            ("Programming Fundamentals", "أساسيات البرمجة"),
            ("Introduction to Databases", "مدخل إلى قواعد البيانات"),
            ("Discrete Mathematics", "الرياضيات المتقطعة"),
            ("Computer Systems", "أنظمة الحاسوب"),
        ],
        "prg-str-l1": [
            ("General Mechanics", "الميكانيك العام"),
            ("Construction Materials", "مواد البناء"),
            ("Technical Drawing", "الرسم التقني"),
            ("Applied Mathematics", "الرياضيات التطبيقية"),
        ],
    }

    for program in PROGRAMS:
        for version_no, current in ((1, False), (2, True)):
            version_id = f'{program["id"]}-v{version_no}'
            version_label = f"Demo curriculum {2022 + version_no}"
            for semester_number in (1, 2):
                semester_id = f'{program["id"]}-v{version_no}-s{semester_number}'
                semester = {
                    "id": semester_id,
                    "programId": program["id"],
                    "programName": program["name"],
                    "programNameAr": program["nameAr"],
                    "programLevel": program["level"],
                    "versionId": version_id,
                    "versionLabel": version_label,
                    "isCurrentVersion": current,
                    "number": semester_number,
                    "name": f"Semester {semester_number}",
                    "nameAr": f"السداسي {semester_number}",
                    "academicYear": "2025/2026" if current else "2023/2024",
                }
                semester_units = []
                for unit_no, (unit_type, credits) in enumerate(
                    (("fundamental", 18), ("methodological", 12)), start=1
                ):
                    unit_id = f"{semester_id}-ue{unit_no}"
                    unit = {
                        "id": unit_id,
                        "code": f"UE{semester_number}{unit_no}",
                        "name": f"{'Core' if unit_no == 1 else 'Methods'} Unit {unit_no}",
                        "nameAr": f"الوحدة {unit_no}",
                        "type": unit_type,
                        "semesterId": semester_id,
                        "semesterName": semester["name"],
                        "semesterNumber": semester_number,
                        "programId": program["id"],
                        "programName": program["name"],
                        "programNameAr": program["nameAr"],
                        "programLevel": program["level"],
                        "versionId": version_id,
                        "versionLabel": version_label,
                        "isCurrentVersion": current,
                        "credits": credits,
                        "coefficient": 2,
                    }
                    for subject_no in (1, 2):
                        names = subject_names[program["id"]]
                        name, name_ar = names[(semester_number - 1) * 2 + subject_no - 1]
                        subject = {
                            "id": f"{unit_id}-sub{subject_no}",
                            "code": f"{unit['code']}-{subject_no}",
                            "name": name,
                            "nameAr": name_ar,
                            "ueId": unit_id,
                            "ueName": unit["name"],
                            "ueNameAr": unit["nameAr"],
                            "ueType": unit_type,
                            "semesterId": semester_id,
                            "semesterNumber": semester_number,
                            "semesterName": semester["name"],
                            "programId": program["id"],
                            "programName": program["name"],
                            "programNameAr": program["nameAr"],
                            "programLevel": program["level"],
                            "versionId": version_id,
                            "versionLabel": version_label,
                            "isCurrentVersion": current,
                            "coefficient": 1,
                            "lectureHours": 30,
                            "tdHours": 15,
                            "tpHours": 0,
                        }
                        subjects.append(subject)
                    unit["subjects"] = [
                        {"id": subject["id"], "name": subject["name"], "nameAr": subject["nameAr"]}
                        for subject in subjects
                        if subject["ueId"] == unit_id
                    ]
                    units.append(unit)
                    semester_units.append(
                        {
                            "id": unit["id"],
                            "name": unit["name"],
                            "nameAr": unit["nameAr"],
                            "type": unit["type"],
                            "credits": unit["credits"],
                        }
                    )
                semester["credits"] = sum(unit["credits"] for unit in semester_units)
                semester["ueCount"] = len(semester_units)
                semester["ues"] = semester_units
                semesters.append(semester)

    return semesters, units, subjects


SEMESTERS, TEACHING_UNITS, SUBJECTS = _make_academic_structure()


def catalog_filters() -> dict[str, Any]:
    return {
        "academicYears": ["2025/2026", "2024/2025", "2023/2024"],
        "programs": [
            {
                "id": program["id"],
                "name": program["name"],
                "nameAr": program["nameAr"],
                "level": program["level"],
                "specialtyId": program["specialtyId"],
            }
            for program in PROGRAMS
        ],
        "specialties": [
            {"id": item["id"], "name": item["name"], "nameAr": item["nameAr"]}
            for item in SPECIALTIES
        ],
    }


def hierarchy() -> list[dict[str, Any]]:
    return [
        {
            "id": domain["id"],
            "kind": "domain",
            "code": domain["code"],
            "name": domain["name"],
            "nameAr": domain["nameAr"],
            "children": [
                {
                    "id": field["id"],
                    "kind": "field",
                    "code": field["code"],
                    "name": field["name"],
                    "nameAr": field["nameAr"],
                    "children": [
                        {
                            "id": specialty["id"],
                            "kind": "specialty",
                            "code": specialty["code"],
                            "name": specialty["name"],
                            "nameAr": specialty["nameAr"],
                            "children": [
                                {
                                    "id": program["id"],
                                    "kind": "program",
                                    "code": program["code"],
                                    "name": program["name"],
                                    "nameAr": program["nameAr"],
                                    "level": program["level"],
                                }
                                for program in PROGRAMS
                                if program["specialtyId"] == specialty["id"]
                            ],
                        }
                        for specialty in SPECIALTIES
                        if specialty["fieldId"] == field["id"]
                    ],
                }
                for field in FIELDS
                if field["domainId"] == domain["id"]
            ],
        }
        for domain in DOMAINS
    ]


def get_entity(entity: str, entity_id: str) -> dict[str, Any] | None:
    rows = {
        "domains": [_domain_row(row) for row in DOMAINS],
        "fields": [_field_row(row) for row in FIELDS],
        "specialties": [_specialty_row(row) for row in SPECIALTIES],
        "programs": [_program_row(row) for row in PROGRAMS],
        "semesters": SEMESTERS,
        "teaching-units": TEACHING_UNITS,
        "subjects": SUBJECTS,
    }[entity]
    return next((row for row in rows if row["id"] == entity_id), None)


def list_entities(entity: str) -> list[dict[str, Any]]:
    if entity == "domains":
        return [_domain_row(row) for row in DOMAINS]
    if entity == "fields":
        return [_field_row(row) for row in FIELDS]
    if entity == "specialties":
        return [_specialty_row(row) for row in SPECIALTIES]
    if entity == "programs":
        return [_program_row(row) for row in PROGRAMS]
    if entity == "semesters":
        return SEMESTERS
    if entity == "teaching-units":
        return TEACHING_UNITS
    return SUBJECTS


def program_structure(program_id: str, version_id: str | None = None) -> dict[str, Any] | None:
    program = next((row for row in PROGRAMS if row["id"] == program_id), None)
    if program is None:
        return None
    program_data = _program_row(program)
    selected_version = version_id or program_data["currentVersionId"]
    version = next((row for row in program_data["versions"] if row["id"] == selected_version), None)
    if version is None:
        return None
    semesters = []
    for semester in SEMESTERS:
        if semester["programId"] != program_id or semester["versionId"] != selected_version:
            continue
        semester_data = {key: value for key, value in semester.items() if key != "ues"}
        semester_data["ues"] = []
        for unit in TEACHING_UNITS:
            if unit["semesterId"] != semester["id"]:
                continue
            unit_data = {key: value for key, value in unit.items() if key != "subjects"}
            unit_data["subjects"] = [subject for subject in SUBJECTS if subject["ueId"] == unit["id"]]
            semester_data["ues"].append(unit_data)
        semesters.append(semester_data)
    return {"program": program_data, "version": version, "semesters": semesters}
