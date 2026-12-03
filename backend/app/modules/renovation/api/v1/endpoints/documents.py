from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, Response, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import or_, select

from ....core.security import Permission, Principal
from ....models import DocumentCategory, ProjectDocument, RenovationProject
from ....schemas.common import Page, blank_to_none
from ....schemas.document import DocumentFeedRead, DocumentRead
from ....services import documents as service
from ....utils.pagination import like_pattern, paginate
from ...deps import DbSession, Pagination, Storage, require

router = APIRouter(prefix="/projects/{project_id}/documents", tags=["documents"])
feed_router = APIRouter(prefix="/documents", tags=["documents"])


@feed_router.get("", response_model=Page[DocumentFeedRead], summary="Search project documents")
def list_all_documents(
    session: DbSession,
    page: Pagination,
    _: Annotated[Principal, Depends(require(Permission.DOCUMENTS_READ))],
    project_id: Annotated[int | None, Query(gt=0)] = None,
    category: DocumentCategory | None = None,
    q: Annotated[str | None, Query(max_length=100)] = None,
) -> Page[DocumentFeedRead]:
    stmt = (
        select(ProjectDocument)
        .join(ProjectDocument.project)
        .where(ProjectDocument.deleted_at.is_(None))
    )
    if project_id is not None:
        stmt = stmt.where(ProjectDocument.project_id == project_id)
    if category is not None:
        stmt = stmt.where(ProjectDocument.category == category)
    if q:
        pattern = like_pattern(q)
        stmt = stmt.where(
            or_(
                ProjectDocument.original_filename.ilike(pattern, escape="\\"),
                RenovationProject.title.ilike(pattern, escape="\\"),
            )
        )
    stmt = stmt.order_by(ProjectDocument.uploaded_at.desc(), ProjectDocument.id.desc())
    items, total = paginate(session, stmt, page)
    result = [
        DocumentFeedRead(
            id=item.id,
            project_id=item.project_id,
            project_title=item.project.title,
            original_filename=item.original_filename,
            content_type=item.content_type,
            size_bytes=item.size_bytes,
            category=item.category,
            uploaded_by=item.uploaded_by,
            uploaded_at=item.uploaded_at,
        )
        for item in items
    ]
    return Page(items=result, total=total, page=page.page, page_size=page.page_size)


@router.get("", response_model=list[DocumentRead])
def list_documents(
    project_id: int,
    session: DbSession,
    _: Annotated[Principal, Depends(require(Permission.DOCUMENTS_READ))],
    category: Annotated[DocumentCategory | None, Query()] = None,
) -> list[DocumentRead]:
    return service.list_documents(session, project_id, category)


@router.post(
    "",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a project document",
    description="Accepted: PDF, PNG, JPEG, DOCX, XLSX. The file content is checked against its "
    "extension; the stored name is generated server-side.",
)
def upload_document(
    project_id: int,
    session: DbSession,
    storage: Storage,
    principal: Annotated[Principal, Depends(require(Permission.DOCUMENTS_WRITE))],
    file: Annotated[UploadFile, File()],
    category: Annotated[DocumentCategory, Form()] = DocumentCategory.OTHER,
    description: Annotated[str | None, Form(max_length=500)] = None,
) -> DocumentRead:
    return service.upload(
        session,
        storage,
        project_id=project_id,
        source=file.file,
        filename=file.filename,
        category=category,
        description=blank_to_none(description),
        actor=principal,
    )


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    project_id: int,
    document_id: int,
    session: DbSession,
    _: Annotated[Principal, Depends(require(Permission.DOCUMENTS_READ))],
) -> DocumentRead:
    return service.get_or_404(session, project_id, document_id)


@router.get(
    "/{document_id}/download",
    response_class=FileResponse,
    responses={200: {"content": {"application/octet-stream": {}}}},
)
def download_document(
    project_id: int,
    document_id: int,
    session: DbSession,
    storage: Storage,
    _: Annotated[Principal, Depends(require(Permission.DOCUMENTS_READ))],
    inline: Annotated[bool, Query(description="Use inline disposition for browser preview")] = False,
) -> FileResponse:
    document, path = service.resolve_download(session, storage, project_id, document_id)
    return FileResponse(
        path,
        media_type=document.content_type,
        filename=document.original_filename,
        content_disposition_type="inline" if inline else "attachment",
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    project_id: int,
    document_id: int,
    session: DbSession,
    storage: Storage,
    principal: Annotated[Principal, Depends(require(Permission.DOCUMENTS_DELETE))],
) -> Response:
    service.delete(session, storage, project_id, document_id, principal)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
