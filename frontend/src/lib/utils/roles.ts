import type { Role, RoleOrUnknown } from "@/types";

// Backend roles are free-form lowercase strings (users.role, default "student").
// Aliases below let the UI accept the spellings the other modules may emit.
const ALIASES: Record<string, Role> = {
  student: "student",
  etudiant: "student",
  teacher: "teacher",
  professor: "teacher",
  enseignant: "teacher",
  registrar: "registrar",
  scolarite: "registrar",
  dept_head: "dept_head",
  depthead: "dept_head",
  department_head: "dept_head",
  head_of_department: "dept_head",
  dean: "dept_head",
  jury: "dept_head",
  jury_member: "dept_head",
  sys_admin: "sys_admin",
  sysadmin: "sys_admin",
  system_admin: "sys_admin",
  system_administrator: "sys_admin",
  administrator: "sys_admin",
  admin: "sys_admin",
  scanning_service: "scanning_service",
  scanning: "scanning_service",
  machine_account: "scanning_service",
  public_verifier: "public_verifier",
  public: "public_verifier",
};

export function normalizeRole(raw: unknown): RoleOrUnknown {
  const key = String(raw ?? "").trim().toLowerCase().replace(/[\s-]+/g, "_");
  return ALIASES[key] ?? "unknown";
}
