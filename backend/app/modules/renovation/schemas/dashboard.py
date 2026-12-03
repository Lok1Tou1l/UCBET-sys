from datetime import date, datetime

from pydantic import BaseModel, ConfigDict

from ..models.enums import ContractorStatus, ProjectStatus
from .common import ORMModel
from .contractor import ContractorBrief


def _to_camel(value: str) -> str:
    first, *rest = value.split("_")
    return first + "".join(part.capitalize() for part in rest)


class FrontendModel(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True)


class ProjectStats(BaseModel):
    total: int
    by_status: dict[ProjectStatus, int]
    overdue: int
    average_progress_active: float | None


class ContractorTotals(BaseModel):
    total: int
    by_status: dict[ContractorStatus, int]
    with_open_projects: int


class DashboardSummary(BaseModel):
    projects: ProjectStats
    contractors: ContractorTotals
    documents_total: int
    progress_updates_last_30_days: int


class ContractorStatsRow(BaseModel):
    contractor: ContractorBrief
    open_projects: int
    completed_projects: int
    total_projects: int


class ProgressOverviewRow(BaseModel):
    project_id: int
    reference_code: str
    title: str
    building: str
    status: ProjectStatus
    progress_percent: int
    current_phase: str | None
    planned_end_date: date | None
    days_remaining: int | None
    is_overdue: bool
    last_progress_at: datetime | None


class ActivityRead(ORMModel):
    id: int
    actor_id: str
    action: str
    entity_type: str
    entity_id: int
    project_id: int | None
    summary: str
    created_at: datetime


class FrontendDashboardTotals(FrontendModel):
    projects: int
    planned: int
    active: int
    paused: int
    completed: int
    cancelled: int
    contractors: int
    active_contractors: int
    average_progress: float


class FrontendDashboardStatus(FrontendModel):
    status: ProjectStatus
    count: int


class FrontendDashboardProject(FrontendModel):
    id: str
    reference: str
    title: str
    description: str | None
    location: str
    start_date: str
    expected_end_date: str
    status: ProjectStatus
    progress: int
    phase: str
    contractor_id: str | None
    contractor_name: str | None
    created_at: datetime
    updated_at: datetime
    last_progress_at: datetime | None


class FrontendDashboardProgress(FrontendModel):
    id: str
    title: str
    progress: int
    status: ProjectStatus


class FrontendDashboardUpdateAuthor(FrontendModel):
    id: str
    name: str


class FrontendDashboardUpdate(FrontendModel):
    id: str
    project_id: str
    project_title: str
    progress: int
    previous_progress: int
    phase: str
    previous_phase: str | None
    status: ProjectStatus
    previous_status: ProjectStatus | None
    update_date: datetime
    created_at: datetime
    note: str
    author: FrontendDashboardUpdateAuthor


class FrontendDashboardMonth(FrontendModel):
    month: str
    updates: int


class FrontendDashboard(FrontendModel):
    totals: FrontendDashboardTotals
    by_status: list[FrontendDashboardStatus]
    progress_by_project: list[FrontendDashboardProgress]
    updates_trend: list[FrontendDashboardMonth]
    recent_projects: list[FrontendDashboardProject]
    recent_updates: list[FrontendDashboardUpdate]


class FrontendFilterContractor(FrontendModel):
    id: str
    name: str
    status: ContractorStatus


class FrontendFilterProject(FrontendModel):
    id: str
    title: str
    status: ProjectStatus


class FrontendDashboardFilters(FrontendModel):
    locations: list[str]
    contractors: list[FrontendFilterContractor]
    projects: list[FrontendFilterProject]
    activities: list[str]
