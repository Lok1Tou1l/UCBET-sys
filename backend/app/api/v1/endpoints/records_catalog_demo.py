import unicodedata
from typing import Any

from fastapi import APIRouter, Depends, Query, Request

from app.api.v1.endpoints.student_records import require_records_reader
from app.modules.renovation.core.errors import NotFoundError
from app.records_catalog_demo import (
    get_entity,
    hierarchy,
    list_entities,
    program_structure,
)

router = APIRouter(
    prefix="/records",
    tags=["records presentation demo"],
    dependencies=[Depends(require_records_reader)],
)

_COLLECTIONS = {
    "domains",
    "fields",
    "specialties",
    "programs",
    "semesters",
    "teaching-units",
    "subjects",
}
_FILTERS: dict[str, set[str]] = {
    "domains": set(),
    "fields": {"domainId"},
    "specialties": {"fieldId", "domainId"},
    "programs": {"specialtyId", "level", "cycle"},
    "semesters": {"programId", "versionId", "academicYear", "programLevel"},
    "teaching-units": {"semesterId", "programId", "versionId", "type"},
    "subjects": {"ueId", "semesterId", "programId", "versionId", "ueType"},
}
_SEARCH_FIELDS = {
    "name",
    "nameAr",
    "code",
    "domainName",
    "fieldName",
    "specialtyName",
    "programName",
    "semesterName",
    "ueName",
}


def _demo_mode(request: Request) -> None:
    if request.app.state.settings.environment == "production":
        raise NotFoundError("Presentation demo data is unavailable in production")


def _normalize(value: object) -> str:
    decomposed = unicodedata.normalize("NFD", str(value or ""))
    return "".join(char for char in decomposed if unicodedata.category(char) != "Mn").casefold()


def _page(
    rows: list[dict[str, Any]],
    entity: str,
    *,
    q: str | None,
    filters: dict[str, str | None],
    sort: str,
    direction: str,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    selected = rows
    needle = _normalize(q).strip()
    if needle:
        selected = [
            row
            for row in selected
            if any(_normalize(row.get(key)).find(needle) >= 0 for key in _SEARCH_FIELDS)
        ]
    for key in _FILTERS[entity]:
        value = filters.get(key)
        if value:
            selected = [row for row in selected if str(row.get(key, "")) == value]
    sort_key = sort if any(sort in row for row in selected) else "name"
    selected = sorted(
        selected,
        key=lambda row: str(row.get(sort_key, "")).casefold(),
        reverse=direction == "desc",
    )
    start = (page - 1) * page_size
    return {
        "items": selected[start : start + page_size],
        "total": len(selected),
        "page": page,
        "pageSize": page_size,
    }


@router.get(
    "/hierarchy",
    response_model=list[dict[str, Any]],
    dependencies=[Depends(_demo_mode)],
)
def get_catalog_hierarchy() -> list[dict[str, Any]]:
    return hierarchy()


@router.get(
    "/{entity}",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def list_catalog(
    entity: str,
    q: str | None = None,
    domain_id: str | None = Query(default=None, alias="domainId"),
    field_id: str | None = Query(default=None, alias="fieldId"),
    specialty_id: str | None = Query(default=None, alias="specialtyId"),
    program_id: str | None = Query(default=None, alias="programId"),
    version_id: str | None = Query(default=None, alias="versionId"),
    academic_year: str | None = Query(default=None, alias="academicYear"),
    program_level: str | None = Query(default=None, alias="programLevel"),
    semester_id: str | None = Query(default=None, alias="semesterId"),
    ue_id: str | None = Query(default=None, alias="ueId"),
    ue_type: str | None = Query(default=None, alias="ueType"),
    level: str | None = None,
    cycle: str | None = None,
    type_: str | None = Query(default=None, alias="type"),
    sort: str = "name",
    direction: str = Query(default="asc", alias="dir", pattern="^(asc|desc)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100, alias="pageSize"),
) -> dict[str, Any]:
    if entity not in _COLLECTIONS:
        raise NotFoundError("Academic catalogue collection not found")
    filters = {
        "domainId": domain_id,
        "fieldId": field_id,
        "specialtyId": specialty_id,
        "programId": program_id,
        "versionId": version_id,
        "academicYear": academic_year,
        "programLevel": program_level,
        "semesterId": semester_id,
        "ueId": ue_id,
        "ueType": ue_type,
        "level": level,
        "cycle": cycle,
        "type": type_,
    }
    return _page(
        list_entities(entity),
        entity,
        q=q,
        filters=filters,
        sort=sort,
        direction=direction,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/{entity}/{entity_id}",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def get_catalog_item(entity: str, entity_id: str) -> dict[str, Any]:
    if entity not in _COLLECTIONS:
        raise NotFoundError("Academic catalogue collection not found")
    row = get_entity(entity, entity_id)
    if row is None:
        raise NotFoundError("Academic catalogue item not found")
    return row


@router.get(
    "/programs/{program_id}/structure",
    response_model=dict[str, Any],
    dependencies=[Depends(_demo_mode)],
)
def get_program_structure(
    program_id: str,
    version_id: str | None = Query(default=None, alias="versionId"),
) -> dict[str, Any]:
    structure = program_structure(program_id, version_id)
    if structure is None:
        raise NotFoundError("Program or curriculum version not found")
    return structure
