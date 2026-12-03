from collections.abc import Sequence
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    ActivityLog,
    Contractor,
    ContractorStatus,
    ProgressUpdate,
    ProjectStatus,
    RenovationProject,
)
from ..repositories import activity
from ..repositories import dashboard as repo
from ..schemas.contractor import ContractorBrief
from ..schemas.dashboard import (
    ContractorStatsRow,
    ContractorTotals,
    DashboardSummary,
    FrontendDashboard,
    FrontendDashboardFilters,
    FrontendDashboardMonth,
    FrontendDashboardProgress,
    FrontendDashboardProject,
    FrontendDashboardStatus,
    FrontendDashboardTotals,
    FrontendDashboardUpdate,
    FrontendDashboardUpdateAuthor,
    FrontendFilterContractor,
    FrontendFilterProject,
    ProgressOverviewRow,
    ProjectStats,
)
from ..utils.time import today, utcnow


def summary(session: Session) -> DashboardSummary:
    project_counts = repo.project_counts_by_status(session)
    contractor_counts = repo.contractor_counts_by_status(session)
    return DashboardSummary(
        projects=ProjectStats(
            total=sum(project_counts.values()),
            by_status={status: project_counts.get(status, 0) for status in ProjectStatus},
            overdue=repo.overdue_project_count(session),
            average_progress_active=repo.average_active_progress(session),
        ),
        contractors=ContractorTotals(
            total=sum(contractor_counts.values()),
            by_status={status: contractor_counts.get(status, 0) for status in ContractorStatus},
            with_open_projects=repo.contractors_with_open_projects(session),
        ),
        documents_total=repo.active_document_count(session),
        progress_updates_last_30_days=repo.progress_updates_since(session, utcnow() - timedelta(days=30)),
    )


def contractor_stats(
    session: Session, status: ContractorStatus | None, limit: int
) -> list[ContractorStatsRow]:
    return [
        ContractorStatsRow(
            contractor=ContractorBrief.model_validate(contractor),
            open_projects=open_projects,
            completed_projects=completed_projects,
            total_projects=total_projects,
        )
        for contractor, open_projects, completed_projects, total_projects in repo.contractor_stats(
            session, status=status, limit=limit
        )
    ]


def progress_overview(
    session: Session, statuses: tuple[ProjectStatus, ...], limit: int
) -> list[ProgressOverviewRow]:
    reference = today()
    rows = []
    for project, last_progress_at in repo.progress_overview(session, statuses=statuses, limit=limit):
        deadline = project.planned_end_date
        rows.append(
            ProgressOverviewRow(
                project_id=project.id,
                reference_code=project.reference_code,
                title=project.title,
                building=project.building,
                status=project.status,
                progress_percent=project.progress_percent,
                current_phase=project.current_phase,
                planned_end_date=deadline,
                days_remaining=(deadline - reference).days if deadline else None,
                is_overdue=project.is_overdue,
                last_progress_at=last_progress_at,
            )
        )
    return rows


def recent_activity(session: Session, limit: int, project_id: int | None) -> Sequence[ActivityLog]:
    return activity.recent(session, limit=limit, project_id=project_id)


def _frontend_project(
    project: RenovationProject, last_progress_at: datetime | None
) -> FrontendDashboardProject:
    contractor = project.current_contractor
    return FrontendDashboardProject(
        id=str(project.id),
        reference=project.reference_code,
        title=project.title,
        description=project.description,
        location=project.location or project.building,
        start_date=project.planned_start_date.isoformat() if project.planned_start_date else "",
        expected_end_date=project.planned_end_date.isoformat() if project.planned_end_date else "",
        status=project.status,
        progress=project.progress_percent,
        phase=project.current_phase or "preparation",
        contractor_id=str(contractor.id) if contractor else None,
        contractor_name=contractor.company_name if contractor else None,
        created_at=project.created_at,
        updated_at=project.updated_at,
        last_progress_at=last_progress_at,
    )


def frontend_dashboard(session: Session) -> FrontendDashboard:
    summary_data = summary(session)
    projects = list(
        session.scalars(
            select(RenovationProject).order_by(
                RenovationProject.updated_at.desc(), RenovationProject.id.desc()
            )
        )
    )
    updates = list(
        session.scalars(
            select(ProgressUpdate).order_by(
                ProgressUpdate.reported_at.desc(), ProgressUpdate.id.desc()
            )
        )
    )
    last_progress_at: dict[int, datetime] = {}
    for update in updates:
        last_progress_at.setdefault(update.project_id, update.reported_at)

    status_counts = summary_data.projects.by_status
    contractor_counts = summary_data.contractors.by_status
    now = datetime.now(timezone.utc)
    trend: list[FrontendDashboardMonth] = []
    for offset in range(5, -1, -1):
        month_index = now.year * 12 + now.month - 1 - offset
        year, zero_month = divmod(month_index, 12)
        month = zero_month + 1
        trend.append(
            FrontendDashboardMonth(
                month=f"{year}-{month:02d}",
                updates=sum(
                    update.reported_at.year == year and update.reported_at.month == month
                    for update in updates
                ),
            )
        )

    running_projects = [
        project
        for project in projects
        if project.status in {ProjectStatus.ACTIVE, ProjectStatus.PAUSED}
    ]
    recent_updates = [
        FrontendDashboardUpdate(
            id=str(update.id),
            project_id=str(update.project_id),
            project_title=update.project.title,
            progress=update.percent,
            previous_progress=update.previous_percent,
            phase=update.phase or "preparation",
            previous_phase=None,
            status=update.project.status,
            previous_status=None,
            update_date=update.reported_at,
            created_at=update.reported_at,
            note=update.note or "",
            author=FrontendDashboardUpdateAuthor(
                id=update.reported_by,
                name=update.reported_by.replace("-", " ").title(),
            ),
        )
        for update in updates[:6]
    ]

    return FrontendDashboard(
        totals=FrontendDashboardTotals(
            projects=summary_data.projects.total,
            planned=status_counts.get(ProjectStatus.PLANNED, 0),
            active=status_counts.get(ProjectStatus.ACTIVE, 0),
            paused=status_counts.get(ProjectStatus.PAUSED, 0),
            completed=status_counts.get(ProjectStatus.COMPLETED, 0),
            cancelled=status_counts.get(ProjectStatus.CANCELLED, 0),
            contractors=summary_data.contractors.total,
            active_contractors=contractor_counts.get(ContractorStatus.ACTIVE, 0),
            average_progress=summary_data.projects.average_progress_active or 0,
        ),
        by_status=[
            FrontendDashboardStatus(
                status=project_status,
                count=status_counts.get(project_status, 0),
            )
            for project_status in ProjectStatus
        ],
        progress_by_project=[
            FrontendDashboardProgress(
                id=str(project.id),
                title=project.title,
                progress=project.progress_percent,
                status=project.status,
            )
            for project in sorted(
                running_projects,
                key=lambda project: project.progress_percent,
                reverse=True,
            )[:8]
        ],
        updates_trend=trend,
        recent_projects=[
            _frontend_project(project, last_progress_at.get(project.id))
            for project in projects[:5]
        ],
        recent_updates=recent_updates,
    )


def frontend_filters(session: Session) -> FrontendDashboardFilters:
    projects = list(
        session.scalars(select(RenovationProject).order_by(RenovationProject.title))
    )
    contractors = list(
        session.scalars(select(Contractor).order_by(Contractor.company_name))
    )
    return FrontendDashboardFilters(
        locations=sorted({project.location or project.building for project in projects}),
        contractors=[
            FrontendFilterContractor(
                id=str(contractor.id),
                name=contractor.company_name,
                status=contractor.status,
            )
            for contractor in contractors
        ],
        projects=[
            FrontendFilterProject(
                id=str(project.id),
                title=project.title,
                status=project.status,
            )
            for project in projects
        ],
        activities=sorted(
            {contractor.specialty for contractor in contractors if contractor.specialty}
        ),
    )
