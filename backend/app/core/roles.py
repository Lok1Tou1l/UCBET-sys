import re
from enum import StrEnum


class Role(StrEnum):
    STUDENT = "student"
    TEACHER = "teacher"
    REGISTRAR = "registrar"
    DEPT_HEAD = "dept_head"
    SYS_ADMIN = "sys_admin"
    SCANNING_SERVICE = "scanning_service"
    PUBLIC_VERIFIER = "public_verifier"


ROLE_IDS = frozenset(role.value for role in Role)
ASSIGNABLE_ROLE_IDS = ROLE_IDS - {
    Role.SCANNING_SERVICE.value,
    Role.PUBLIC_VERIFIER.value,
}

_ALIASES = {
    "administrator": Role.SYS_ADMIN.value,
    "admin": Role.SYS_ADMIN.value,
    "sysadmin": Role.SYS_ADMIN.value,
    "system_admin": Role.SYS_ADMIN.value,
    "system_administrator": Role.SYS_ADMIN.value,
    "department_head": Role.DEPT_HEAD.value,
    "head_of_department": Role.DEPT_HEAD.value,
    "dean": Role.DEPT_HEAD.value,
    "jury": Role.DEPT_HEAD.value,
    "jury_member": Role.DEPT_HEAD.value,
    "scanning": Role.SCANNING_SERVICE.value,
    "machine_account": Role.SCANNING_SERVICE.value,
    "public": Role.PUBLIC_VERIFIER.value,
}


def normalize_role(value: str) -> str:
    key = re.sub(r"[\s-]+", "_", value.strip().lower())
    return _ALIASES.get(key, key)
