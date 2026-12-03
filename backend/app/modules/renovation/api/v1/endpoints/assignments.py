from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_, select

from ....core.security import Permission, Principal
from ....models import Contractor, ProjectAssignment, RenovationProject
from ....schemas.assignment import AssignmentCreate, AssignmentEnd, AssignmentFeedRead, AssignmentRead
from ....schemas.common import Page
from ....services import assignments as service
from ....utils.pagination import apply_sort, like_pattern, paginate
from ...deps import DbSession, Pagination, require

router = APIRouter(prefix="/projects/{project_id}/assignments", tags=["assignments"])
feed_router = APIRouter(prefix="/assignments", tags=["assignments"])


@feed_router.get("", response_model=Page[AssignmentFeedRead], summary="Search assignment history")
def list_all_assignments(
    session: DbSession,
    page: Pagination,
    _: Annotated[Principal, Depends(require(Permission.PROJECTS_READ))],
    project_id: Annotated[int | None, Query(gt=0)] = None,
    contractor_id: Annotated[int | None, Query(gt=0)] = None,
    current: bool | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
    sort: str | None = None,
) -> Page[AssignmentFeedRead]:
    stmt = select(ProjectAssignment).join(ProjectAssignment.project).join(ProjectAssignment.contractor)
    if project_id is not None:
        stmt = stmt.where(ProjectAssignment.project_id == project_id)
    if contractor_id is not None:
        stmt = stmt.where(ProjectAssignment.contractor_id == contractor_id)
    if current is True:
        stmt = stmt.where(ProjectAssignment.ended_at.is_(None))
    elif current is False:
        stmt = stmt.where(ProjectAssignment.ended_at.is_not(None))
    if q:
        pattern = like_pattern(q)
        stmt = stmt.where(
            or_(
                RenovationProject.title.ilike(pattern, escape="\\"),
                Contractor.company_name.ilike(pattern, escape="\\"),
            )
        )
    stmt = apply_sort(
        stmt,
        sort,
        {
            "id": ProjectAssignment.id,
            "assigned_at": ProjectAssignment.assigned_at,
            "ended_at": ProjectAssignment.ended_at,
            "assigned_by": ProjectAssignment.assigned_by,
            "project_title": RenovationProject.title,
            "contractor_name": Contractor.company_name,
            "is_active": ProjectAssignment.ended_at,
        },
        default="-assigned_at",
    )
    items, total = paginate(session, stmt, page)
    result = [
        AssignmentFeedRead(
            id=item.id,
            project_id=item.project_id,
            project_title=item.project.title,
            contractor_id=item.contractor_id,
            contractor_name=item.contractor.company_name,
            note=item.note,
            assigned_at=item.assigned_at,
            assigned_by=item.assigned_by,
            ended_at=item.ended_at,
            is_active=item.is_active,
        )
        for item in items
    ]
    return Page(items=result, total=total, page=page.page, page_size=page.page_size)


@router.get("", response_model=list[AssignmentRead], summary="Assignment history, newest first")
def list_assignments(
    project_id: int,
    session: DbSession,
    _: Annotated[Principal, Depends(require(Permission.PROJECTS_READ))],
) -> list[AssignmentRead]:
    return service.history(session, project_id)


@router.post(
    "",
    response_model=AssignmentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Assign or reassign a contractor",
    description="If a contractor is already assigned, that assignment is closed and kept in history.",
)
def assign_contractor(
    project_id: int,
    payload: AssignmentCreate,
    session: DbSession,
    principal: Annotated[Principal, Depends(require(Permission.PROJECTS_ASSIGN))],
) -> AssignmentRead:
    return service.assign(session, project_id, payload.contractor_id, payload.note, principal)


@router.post(
    "/current/end",
    response_model=AssignmentRead,
    summary="Remove the current contractor without assigning a new one",
)
def end_current_assignment(
    project_id: int,
    payload: AssignmentEnd,
    session: DbSession,
    principal: Annotated[Principal, Depends(require(Permission.PROJECTS_ASSIGN))],
) -> AssignmentRead:
    return service.unassign(session, project_id, payload.reason, principal)
