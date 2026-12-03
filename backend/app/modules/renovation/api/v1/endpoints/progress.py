from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_, select

from ....core.security import Permission, Principal
from ....models import ProgressUpdate, RenovationProject
from ....schemas.common import Page
from ....schemas.progress import ProgressCreate, ProgressFeedRead, ProgressRead
from ....services import progress as service
from ....utils.pagination import apply_sort, like_pattern, paginate
from ...deps import DbSession, Pagination, require

router = APIRouter(prefix="/projects/{project_id}/progress", tags=["progress"])
feed_router = APIRouter(prefix="/progress-updates", tags=["progress"])


@feed_router.get("", response_model=Page[ProgressFeedRead], summary="Search progress updates")
def list_all_progress(
    session: DbSession,
    page: Pagination,
    _: Annotated[Principal, Depends(require(Permission.PROJECTS_READ))],
    project_id: Annotated[int | None, Query(gt=0)] = None,
    phase: Annotated[str | None, Query(max_length=100)] = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[ProgressFeedRead]:
    stmt = select(ProgressUpdate).join(ProgressUpdate.project)
    if project_id is not None:
        stmt = stmt.where(ProgressUpdate.project_id == project_id)
    if phase:
        stmt = stmt.where(ProgressUpdate.phase == phase)
    if q:
        pattern = like_pattern(q)
        stmt = stmt.where(
            or_(
                RenovationProject.title.ilike(pattern, escape="\\"),
                ProgressUpdate.note.ilike(pattern, escape="\\"),
            )
        )
    stmt = apply_sort(
        stmt,
        "-reported_at",
        {"id": ProgressUpdate.id, "reported_at": ProgressUpdate.reported_at},
        default="-reported_at",
    )
    items, total = paginate(session, stmt, page)
    result = [
        ProgressFeedRead(
            id=item.id,
            project_id=item.project_id,
            project_title=item.project.title,
            project_status=item.project.status,
            percent=item.percent,
            previous_percent=item.previous_percent,
            phase=item.phase,
            note=item.note,
            reported_by=item.reported_by,
            reported_at=item.reported_at,
        )
        for item in items
    ]
    return Page(items=result, total=total, page=page.page, page_size=page.page_size)


@router.get("", response_model=Page[ProgressRead], summary="Progress history, newest first")
def list_progress(
    project_id: int,
    session: DbSession,
    page: Pagination,
    _: Annotated[Principal, Depends(require(Permission.PROJECTS_READ))],
) -> Page[ProgressRead]:
    items, total = service.history(session, project_id, page)
    return Page(items=items, total=total, page=page.page, page_size=page.page_size)


@router.post(
    "",
    response_model=ProgressRead,
    status_code=status.HTTP_201_CREATED,
    summary="Report progress on an active project",
    description="Progress entries are append-only. Lowering the percentage requires a note.",
)
def report_progress(
    project_id: int,
    payload: ProgressCreate,
    session: DbSession,
    principal: Annotated[Principal, Depends(require(Permission.PROGRESS_WRITE))],
) -> ProgressRead:
    return service.record(session, project_id, payload, principal)
