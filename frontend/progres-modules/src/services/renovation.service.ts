import { http, USE_MOCK } from './http';
import type { ListParams, Paginated } from '@/types/common';
import {
  PROJECT_PHASES,
  type Assignment,
  type Contractor,
  type ContractorPayload,
  type ContractorStatus,
  type DocumentCategory,
  type ProgressPayload,
  type ProgressUpdate,
  type ProjectDetail,
  type ProjectDocument,
  type ProjectListItem,
  type ProjectPayload,
  type ProjectStatus,
  type RenovationDashboard,
  type RenovationFilters,
} from '@/modules/renovation/types';

interface ApiPage<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

interface ApiContractorBrief {
  id: number;
  company_name: string;
  registration_number: string;
  status: ContractorStatus;
}

interface ApiContractor {
  id: number;
  company_name: string;
  registration_number: string;
  contact_name: string | null;
  email: string | null;
  phone: string;
  address: string | null;
  city: string | null;
  specialty: string | null;
  status: ContractorStatus;
  notes: string | null;
  project_count: number;
  active_project_count: number;
  total_assignment_count?: number;
  created_at: string;
  updated_at: string;
}

interface ApiProject {
  id: number;
  reference_code: string;
  title: string;
  description: string | null;
  building: string;
  location: string | null;
  status: ProjectStatus;
  planned_start_date: string | null;
  planned_end_date: string | null;
  progress_percent: number;
  current_phase: string | null;
  allowed_statuses: ProjectStatus[];
  last_progress_at: string | null;
  current_contractor: ApiContractorBrief | null;
  created_at: string;
  updated_at: string;
}

interface ApiStatusChange {
  id: number;
  from_status: ProjectStatus | null;
  to_status: ProjectStatus;
  reason: string | null;
  changed_by: string;
  changed_at: string;
}

interface ApiProgress {
  id: number;
  project_id: number;
  project_title?: string;
  project_status?: ProjectStatus;
  percent: number;
  previous_percent: number;
  phase: string | null;
  note: string | null;
  reported_by: string;
  reported_at: string;
}

interface ApiAssignment {
  id: number;
  project_id: number;
  project_title?: string;
  contractor?: ApiContractorBrief;
  contractor_id?: number;
  contractor_name?: string;
  note: string | null;
  assigned_at: string;
  assigned_by: string;
  ended_at: string | null;
  is_active: boolean;
}

interface ApiDocument {
  id: number;
  project_id: number;
  project_title?: string;
  original_filename: string;
  content_type: string;
  size_bytes: number;
  category: DocumentCategory;
  uploaded_by: string;
  uploaded_at: string;
}

type QueryValue = string | number | boolean;

const toSnakeCase = (value: string) => value.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`);

function mapPhase(value: string | null): ProgressUpdate['phase'] {
  return PROJECT_PHASES.find((phase) => phase === value) ?? 'preparation';
}

function apiParams(
  params: ListParams,
  sortFields: Record<string, string>,
  filterFields: Record<string, string> = {},
): Record<string, QueryValue> {
  const result: Record<string, QueryValue> = {};
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === '' || value === null || key === 'dir' || key === 'sort') continue;
    const apiKey = key === 'pageSize' ? 'page_size' : filterFields[key] ?? toSnakeCase(key);
    result[apiKey] = value;
  }
  if (params.sort) {
    const descending = params.dir === 'desc' || params.sort.startsWith('-');
    const field = params.sort.replace(/^-/, '');
    const apiField = sortFields[field] ?? toSnakeCase(field);
    result.sort = `${descending ? '-' : ''}${apiField}`;
  }
  return result;
}

function mapPage<TApi, TUi>(
  page: ApiPage<TApi>,
  map: (item: TApi) => TUi,
): Paginated<TUi> {
  return {
    items: page.items.map(map),
    total: page.total,
    page: page.page,
    pageSize: page.page_size,
  };
}

function mapContractor(contractor: ApiContractor): Contractor {
  return {
    id: String(contractor.id),
    companyName: contractor.company_name,
    contactPerson: contractor.contact_name ?? '',
    email: contractor.email ?? '',
    phone: contractor.phone,
    address: contractor.address ?? '',
    city: contractor.city ?? '',
    activity: contractor.specialty ?? '',
    registrationNumber: contractor.registration_number,
    description: contractor.notes ?? undefined,
    status: contractor.status,
    projectCount: contractor.total_assignment_count ?? contractor.project_count,
    activeProjectCount: contractor.active_project_count,
    createdAt: contractor.created_at,
    updatedAt: contractor.updated_at,
  };
}

function mapProject(project: ApiProject): ProjectListItem {
  return {
    id: String(project.id),
    reference: project.reference_code,
    title: project.title,
    description: project.description ?? undefined,
    location: project.location ?? project.building,
    startDate: project.planned_start_date ?? '',
    expectedEndDate: project.planned_end_date ?? '',
    status: project.status,
    progress: project.progress_percent,
    phase: mapPhase(project.current_phase),
    contractorId: project.current_contractor ? String(project.current_contractor.id) : null,
    contractorName: project.current_contractor?.company_name ?? null,
    createdAt: project.created_at,
    updatedAt: project.updated_at,
    lastProgressAt: project.last_progress_at,
  };
}

function mapProgress(
  update: ApiProgress,
  context?: { title: string; status: ProjectStatus },
): ProgressUpdate {
  const projectTitle = update.project_title ?? context?.title;
  const status = update.project_status ?? context?.status;
  if (!projectTitle || !status) {
    throw new Error('The Renovation API returned a progress update without project context.');
  }
  return {
    id: String(update.id),
    projectId: String(update.project_id),
    projectTitle,
    progress: update.percent,
    previousProgress: update.previous_percent,
    phase: mapPhase(update.phase),
    previousPhase: null,
    status,
    previousStatus: null,
    updateDate: update.reported_at,
    createdAt: update.reported_at,
    note: update.note ?? '',
    author: {
      id: update.reported_by,
      name: update.reported_by.replace(/[-_]+/g, ' '),
    },
  };
}

function mapAssignment(assignment: ApiAssignment): Assignment {
  const contractorId = assignment.contractor?.id ?? assignment.contractor_id;
  const contractorName = assignment.contractor?.company_name ?? assignment.contractor_name;
  if (contractorId === undefined || contractorName === undefined) {
    throw new Error('The Renovation API returned an assignment without contractor details.');
  }
  return {
    id: String(assignment.id),
    projectId: String(assignment.project_id),
    projectTitle: assignment.project_title,
    contractorId: String(contractorId),
    contractorName,
    assignedAt: assignment.assigned_at,
    assignedBy: assignment.assigned_by,
    endedAt: assignment.ended_at,
    note: assignment.note ?? undefined,
    current: assignment.is_active,
  };
}

function mapDocument(document: ApiDocument): ProjectDocument {
  return {
    id: String(document.id),
    projectId: String(document.project_id),
    projectTitle: document.project_title,
    name: document.original_filename,
    category: document.category,
    mimeType: document.content_type,
    size: document.size_bytes,
    uploadedAt: document.uploaded_at,
    uploadedBy: document.uploaded_by,
  };
}

const projectSortFields: Record<string, string> = {
  reference: 'reference_code',
  startDate: 'planned_start_date',
  expectedEndDate: 'planned_end_date',
  progress: 'progress_percent',
  contractorName: 'contractor_name',
  updatedAt: 'updated_at',
};
const contractorSortFields: Record<string, string> = {
  companyName: 'company_name',
  contactPerson: 'contact_name',
  activity: 'specialty',
  projectCount: 'project_count',
  activeProjectCount: 'active_project_count',
};
const assignmentSortFields: Record<string, string> = {
  projectTitle: 'project_title',
  contractorName: 'contractor_name',
  assignedAt: 'assigned_at',
  endedAt: 'ended_at',
  assignedBy: 'assigned_by',
};

async function getApiProject(id: string) {
  return (await http.get<ApiProject>(`/renovation/projects/${id}`)).data;
}

async function getProjectProgress(id: string) {
  return (
    await http.get<ApiPage<ApiProgress>>(`/renovation/projects/${id}/progress`, {
      params: { page: 1, page_size: 100 },
    })
  ).data;
}

export const renovationService = {
  dashboard: () => http.get<RenovationDashboard>('/renovation/dashboard').then((r) => r.data),
  filters: () => http.get<RenovationFilters>('/renovation/filters').then((r) => r.data),

  listProjects: async (params: ListParams) => {
    if (USE_MOCK) {
      return http
        .get<Paginated<ProjectListItem>>('/renovation/projects', { params })
        .then((r) => r.data);
    }
    const query = apiParams(params, projectSortFields, {
      contractorId: 'contractor_id',
      dateFrom: 'start_from',
      dateTo: 'start_to',
    });
    const page = await http.get<ApiPage<ApiProject>>('/renovation/projects', { params: query });
    return mapPage(page.data, mapProject);
  },

  getProject: async (id: string) => {
    if (USE_MOCK) {
      return http.get<ProjectDetail>(`/renovation/projects/${id}`).then((r) => r.data);
    }
    const project = await getApiProject(id);
    const [statusHistory, progressPage, assignments, documents, contractor] = await Promise.all([
      http.get<ApiStatusChange[]>(`/renovation/projects/${id}/status-history`).then((r) => r.data),
      getProjectProgress(id),
      http.get<ApiAssignment[]>(`/renovation/projects/${id}/assignments`).then((r) => r.data),
      http.get<ApiDocument[]>(`/renovation/projects/${id}/documents`).then((r) => r.data),
      project.current_contractor
        ? http.get<ApiContractor>(`/renovation/contractors/${project.current_contractor.id}`).then((r) => mapContractor(r.data))
        : Promise.resolve(null),
    ]);
    const history = assignments.map((assignment) =>
      mapAssignment({ ...assignment, project_title: project.title }),
    );
    return {
      ...mapProject(project),
      contractor,
      currentAssignment: history.find((assignment) => assignment.current) ?? null,
      statusHistory: statusHistory.map((change) => ({
        id: String(change.id),
        from: change.from_status,
        to: change.to_status,
        comment: change.reason ?? undefined,
        by: change.changed_by,
        at: change.changed_at,
      })),
      allowedStatuses: project.allowed_statuses,
      documentCount: documents.length,
      progressUpdateCount: progressPage.total,
    } satisfies ProjectDetail;
  },

  createProject: async (payload: ProjectPayload) => {
    if (USE_MOCK) {
      return http.post<ProjectDetail>('/renovation/projects', payload).then((r) => r.data);
    }
    if (payload.status === 'active' && !payload.contractorId) {
      throw new Error('Assign an active contractor before creating an active project.');
    }
    const project = await http
      .post<ApiProject>('/renovation/projects', {
        title: payload.title,
        description: payload.description,
        building: payload.location,
        location: payload.location,
        planned_start_date: payload.startDate,
        planned_end_date: payload.expectedEndDate,
        contractor_id: payload.contractorId ? Number(payload.contractorId) : null,
      })
      .then((r) => r.data);
    if (payload.status === 'active') {
      await http.post(`/renovation/projects/${project.id}/status`, { status: 'active' });
    }
    return renovationService.getProject(String(project.id));
  },

  updateProject: async (id: string, payload: ProjectPayload) => {
    if (USE_MOCK) {
      return http.put<ProjectDetail>(`/renovation/projects/${id}`, payload).then((r) => r.data);
    }
    await http.patch(`/renovation/projects/${id}`, {
      title: payload.title,
      description: payload.description,
      building: payload.location,
      location: payload.location,
      planned_start_date: payload.startDate,
      planned_end_date: payload.expectedEndDate,
    });
    return renovationService.getProject(id);
  },

  updateStatus: async (id: string, status: ProjectStatus, comment?: string) => {
    if (USE_MOCK) {
      return http
        .patch<ProjectDetail>(`/renovation/projects/${id}/status`, { status, comment })
        .then((r) => r.data);
    }
    await http.post(`/renovation/projects/${id}/status`, { status, reason: comment });
    return renovationService.getProject(id);
  },

  listProjectProgress: async (id: string) => {
    if (USE_MOCK) {
      return http.get<ProgressUpdate[]>(`/renovation/projects/${id}/progress-updates`).then((r) => r.data);
    }
    const [project, page] = await Promise.all([getApiProject(id), getProjectProgress(id)]);
    return page.items.map((update) =>
      mapProgress(update, { title: project.title, status: project.status }),
    );
  },

  addProgress: async (id: string, payload: ProgressPayload) => {
    if (USE_MOCK) {
      return http
        .post<ProgressUpdate>(`/renovation/projects/${id}/progress-updates`, payload)
        .then((r) => r.data);
    }
    const update = await http
      .post<ApiProgress>(`/renovation/projects/${id}/progress`, {
        percent: payload.progress,
        phase: payload.phase,
        reported_at: payload.updateDate,
        note: payload.note,
      })
      .then((r) => r.data);
    const project = await getApiProject(id);
    return mapProgress(update, { title: project.title, status: project.status });
  },

  listProgress: async (params: ListParams) => {
    if (USE_MOCK) {
      return http
        .get<Paginated<ProgressUpdate>>('/renovation/progress-updates', { params })
        .then((r) => r.data);
    }
    const query = apiParams(params, {});
    const page = await http.get<ApiPage<ApiProgress>>('/renovation/progress-updates', { params: query });
    return mapPage(page.data, (update) => mapProgress(update));
  },

  listProjectAssignments: async (id: string) => {
    if (USE_MOCK) {
      return http.get<Assignment[]>(`/renovation/projects/${id}/assignments`).then((r) => r.data);
    }
    const [project, response] = await Promise.all([
      getApiProject(id),
      http.get<ApiAssignment[]>(`/renovation/projects/${id}/assignments`),
    ]);
    return response.data.map((assignment) =>
      mapAssignment({ ...assignment, project_title: project.title }),
    );
  },

  assign: async (id: string, contractorId: string, note?: string) => {
    if (USE_MOCK) {
      return http
        .post<Assignment>(`/renovation/projects/${id}/assignments`, { contractorId, note })
        .then((r) => r.data);
    }
    const assignment = await http
      .post<ApiAssignment>(`/renovation/projects/${id}/assignments`, {
        contractor_id: Number(contractorId),
        note,
      })
      .then((r) => r.data);
    return mapAssignment(assignment);
  },

  listAssignments: async (params: ListParams) => {
    if (USE_MOCK) {
      return http
        .get<Paginated<Assignment>>('/renovation/assignments', { params })
        .then((r) => r.data);
    }
    const query = apiParams(params, assignmentSortFields, {
      projectId: 'project_id',
      contractorId: 'contractor_id',
    });
    const page = await http.get<ApiPage<ApiAssignment>>('/renovation/assignments', { params: query });
    return mapPage(page.data, mapAssignment);
  },

  listProjectDocuments: async (id: string) => {
    if (USE_MOCK) {
      return http.get<ProjectDocument[]>(`/renovation/projects/${id}/documents`).then((r) => r.data);
    }
    const response = await http.get<ApiDocument[]>(`/renovation/projects/${id}/documents`);
    return response.data.map(mapDocument);
  },

  listDocuments: async (params: ListParams) => {
    if (USE_MOCK) {
      return http
        .get<Paginated<ProjectDocument>>('/renovation/documents', { params })
        .then((r) => r.data);
    }
    const query = apiParams(params, {}, { projectId: 'project_id' });
    const page = await http.get<ApiPage<ApiDocument>>('/renovation/documents', { params: query });
    return mapPage(page.data, mapDocument);
  },

  uploadDocument: async (
    projectId: string,
    file: File,
    category: DocumentCategory,
    onProgress?: (pct: number) => void,
  ) => {
    const form = new FormData();
    form.append('file', file);
    form.append('category', category);
    if (USE_MOCK) {
      return http
        .post<ProjectDocument>(`/renovation/projects/${projectId}/documents`, form, {
          headers: { 'Content-Type': 'multipart/form-data' },
          onUploadProgress: (event) =>
            event.total && onProgress?.(Math.round((event.loaded / event.total) * 100)),
        })
        .then((r) => r.data);
    }
    const response = await http.post<ApiDocument>(
      `/renovation/projects/${projectId}/documents`,
      form,
      {
        onUploadProgress: (event) =>
          event.total && onProgress?.(Math.round((event.loaded / event.total) * 100)),
      },
    );
    return mapDocument(response.data);
  },

  downloadDocument: async (projectId: string, documentId: string, inline = false) => {
    const response = await http.get<Blob>(
      `/renovation/projects/${projectId}/documents/${documentId}/download`,
      { responseType: 'blob', params: inline ? { inline: true } : undefined },
    );
    return response.data;
  },

  deleteDocument: async (projectId: string, documentId: string) => {
    if (USE_MOCK) {
      await http.delete(`/renovation/documents/${documentId}`);
      return;
    }
    await http.delete(`/renovation/projects/${projectId}/documents/${documentId}`);
  },

  listContractors: async (params: ListParams) => {
    if (USE_MOCK) {
      return http
        .get<Paginated<Contractor>>('/renovation/contractors', { params })
        .then((r) => r.data);
    }
    const query = apiParams(params, contractorSortFields, { activity: 'specialty' });
    const page = await http.get<ApiPage<ApiContractor>>('/renovation/contractors', { params: query });
    return mapPage(page.data, mapContractor);
  },

  getContractor: async (id: string) => {
    if (USE_MOCK) {
      return http.get<Contractor>(`/renovation/contractors/${id}`).then((r) => r.data);
    }
    return http
      .get<ApiContractor>(`/renovation/contractors/${id}`)
      .then((r) => mapContractor(r.data));
  },

  createContractor: async (payload: ContractorPayload) => {
    if (USE_MOCK) {
      return http.post<Contractor>('/renovation/contractors', payload).then((r) => r.data);
    }
    return http
      .post<ApiContractor>('/renovation/contractors', {
        company_name: payload.companyName,
        registration_number: payload.registrationNumber,
        contact_name: payload.contactPerson,
        email: payload.email,
        phone: payload.phone,
        address: payload.address,
        city: payload.city,
        specialty: payload.activity,
        status: payload.status,
        notes: payload.description,
      })
      .then((r) => mapContractor(r.data));
  },

  updateContractor: async (id: string, payload: ContractorPayload) => {
    if (USE_MOCK) {
      return http.put<Contractor>(`/renovation/contractors/${id}`, payload).then((r) => r.data);
    }
    return http
      .patch<ApiContractor>(`/renovation/contractors/${id}`, {
        company_name: payload.companyName,
        registration_number: payload.registrationNumber,
        contact_name: payload.contactPerson,
        email: payload.email,
        phone: payload.phone,
        address: payload.address,
        city: payload.city,
        specialty: payload.activity,
        status: payload.status,
        notes: payload.description,
      })
      .then((r) => mapContractor(r.data));
  },

  updateContractorStatus: async (id: string, status: ContractorStatus) => {
    if (USE_MOCK) {
      return http
        .patch<Contractor>(`/renovation/contractors/${id}/status`, { status })
        .then((r) => r.data);
    }
    return http
      .patch<ApiContractor>(`/renovation/contractors/${id}`, { status })
      .then((r) => mapContractor(r.data));
  },
};
