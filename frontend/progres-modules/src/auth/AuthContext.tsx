import { createContext, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { useI18n } from '@/i18n';
import { getErrorMessage, http, USE_MOCK } from '@/services/http';

export type Permission =
  | 'admissions.view'
  | 'admissions.decide'
  | 'records.view'
  | 'records.manage'
  | 'renovation.view'
  | 'renovation.manage';

export type RoleId =
  | 'student'
  | 'teacher'
  | 'registrar'
  | 'dept_head'
  | 'sys_admin'
  | 'scanning_service'
  | 'public_verifier';

export const ROLE_PERMISSIONS: Record<RoleId, Permission[]> = {
  student: [],
  teacher: [],
  registrar: ['admissions.view', 'admissions.decide', 'records.view'],
  dept_head: ['admissions.view', 'records.view', 'records.manage'],
  sys_admin: ['renovation.view', 'renovation.manage'],
  scanning_service: [],
  public_verifier: [],
};

export const ROLES: RoleId[] = [
  'student',
  'teacher',
  'registrar',
  'dept_head',
  'sys_admin',
  'scanning_service',
  'public_verifier',
];

const LEGACY_ROLES: Record<string, RoleId> = {
  admin: 'sys_admin',
  administrator: 'sys_admin',
  sysadmin: 'sys_admin',
  system_admin: 'sys_admin',
  system_administrator: 'sys_admin',
  department_head: 'dept_head',
  records: 'dept_head',
  renovation: 'sys_admin',
  viewer: 'public_verifier',
  dean: 'dept_head',
  jury: 'dept_head',
  jury_member: 'dept_head',
  scanning: 'scanning_service',
  machine_account: 'scanning_service',
  public: 'public_verifier',
};

function storedRole(): RoleId {
  const raw = localStorage.getItem('progres_role')?.trim().toLowerCase().replace(/[\s-]+/g, '_');
  if (!raw) return 'registrar';
  const knownRole = ROLES.find((role) => role === raw);
  if (knownRole) return knownRole;
  return LEGACY_ROLES[raw] || 'student';
}

interface AuthValue {
  user: { id: string; name: string; initials: string };
  role: RoleId;
  setRole: (r: RoleId) => void;
  permissions: Permission[];
  can: (p: Permission) => boolean;
  apiStatus: 'mock' | 'connecting' | 'connected' | 'error';
  apiError: string | null;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const { t } = useI18n();
  const [role, setRoleState] = useState<RoleId>(storedRole);
  const [apiReady, setApiReady] = useState(USE_MOCK);
  const [apiStatus, setApiStatus] = useState<AuthValue['apiStatus']>(USE_MOCK ? 'mock' : 'connecting');
  const [apiError, setApiError] = useState<string | null>(null);
  const requestId = useRef(0);

  useEffect(() => {
    if (USE_MOCK) {
      setApiStatus('mock');
      setApiReady(true);
      return;
    }

    const currentRequestId = ++requestId.current;
    const controller = new AbortController();
    localStorage.removeItem('progres_token');
    setApiReady(false);
    setApiStatus('connecting');
    setApiError(null);

    http
      .post<{ access_token: string }>(
        '/renovation/auth/dev-token',
        { user_id: 'u-ikram', roles: [role], name: 'Ikram' },
        { signal: controller.signal },
      )
      .then(({ data }) => {
        if (requestId.current !== currentRequestId) return;
        localStorage.setItem('progres_token', data.access_token);
        setApiStatus('connected');
      })
      .catch((error: unknown) => {
        if (controller.signal.aborted || requestId.current !== currentRequestId) return;
        localStorage.removeItem('progres_token');
        setApiStatus('error');
        setApiError(getErrorMessage(error));
      })
      .finally(() => {
        if (requestId.current === currentRequestId) setApiReady(true);
      });

    return () => controller.abort();
  }, [role]);

  const value = useMemo<AuthValue>(() => {
    const permissions = ROLE_PERMISSIONS[role];
    return {
      user: { id: 'u-ikram', name: 'Ikram', initials: 'IK' },
      role,
      setRole: (r) => {
        localStorage.setItem('progres_role', r);
        if (!USE_MOCK && r !== role) setApiReady(false);
        setRoleState(r);
      },
      permissions,
      can: (p) => permissions.includes(p),
      apiStatus,
      apiError,
    };
  }, [apiError, apiStatus, role]);

  return (
    <AuthContext.Provider value={value}>
      {apiReady ? (
        children
      ) : (
        <div role="status" className="p-8 text-sm text-slate-600">
          {t('settings.apiConnecting')}
        </div>
      )}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside <AuthProvider>');
  return ctx;
}

export const usePermission = (p: Permission) => useAuth().can(p);
