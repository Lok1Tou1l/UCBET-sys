from typing import Any

from sqlalchemy import MetaData

import app.models.models  # noqa: F401
from app.db.db import Base as CoreBase
from app.modules.renovation import models as renovation_models  # noqa: F401
from app.modules.renovation.db.base import Base as RenovationBase


PORTAL_ROUTES = [
    {"path": "/", "description": "Platform landing page"},
    {"path": "/login", "description": "Academic portal sign-in"},
    {"path": "/dashboard", "description": "Authenticated dashboard"},
    {"path": "/profile", "description": "User profile"},
    {"path": "/notifications", "description": "Student notifications"},
    {"path": "/admin/import", "description": "Administrator account import"},
    {"path": "/admin/users", "description": "Administrator user management"},
    {"path": "/student/application", "description": "Student application form"},
    {"path": "/student/certificate", "description": "Student enrollment certificate"},
    {"path": "/student/documents", "description": "Student document uploads"},
    {"path": "/student/re-enrollment", "description": "Student re-enrollment"},
    {"path": "/student/status", "description": "Student application status"},
    {"path": "/403", "description": "Forbidden page"},
    {"path": "not-found", "description": "Fallback page for unknown routes"},
]

STAFF_ROUTES = [
    {"path": "/", "description": "Staff dashboard"},
    {"path": "/admissions", "description": "Admissions dashboard"},
    {"path": "/admissions/applications", "description": "Application queue"},
    {"path": "/admissions/applications/:id", "description": "Application details"},
    {"path": "/admissions/registrations", "description": "Validated registrations"},
    {"path": "/admissions/decisions", "description": "Registrar decisions"},
    {"path": "/records", "description": "Student records dashboard"},
    {"path": "/records/structure", "description": "Academic structures and programs"},
    {"path": "/records/structure/:tab", "description": "Academic structure sections"},
    {"path": "/records/structure/programs/:id", "description": "Program details"},
    {"path": "/records/students", "description": "Student search and records"},
    {"path": "/records/students/:id", "description": "Student file"},
    {"path": "/records/files", "description": "Academic student files"},
    {"path": "/records/results", "description": "Student results and credits"},
    {"path": "/renovation", "description": "Renovation dashboard"},
    {"path": "/renovation/projects", "description": "Renovation projects"},
    {"path": "/renovation/projects/new", "description": "Create a renovation project"},
    {"path": "/renovation/projects/:id", "description": "Renovation project details"},
    {"path": "/renovation/projects/:id/edit", "description": "Edit a renovation project"},
    {"path": "/renovation/contractors", "description": "Contractor directory"},
    {"path": "/renovation/contractors/:id", "description": "Contractor profile"},
    {"path": "/renovation/assignments", "description": "Project assignments"},
    {"path": "/renovation/progress", "description": "Project progress updates"},
    {"path": "/renovation/documents", "description": "Project documents"},
    {"path": "/settings", "description": "Staff frontend settings"},
    {"path": "/help", "description": "Staff frontend help"},
]


def _describe_tables(metadata: MetaData) -> list[dict[str, Any]]:
    return [
        {
            "name": table.name,
            "columns": [
                {
                    "name": column.name,
                    "type": str(column.type),
                    "nullable": column.nullable,
                    "primaryKey": column.primary_key,
                }
                for column in table.columns
            ],
            "foreignKeys": [
                {
                    "column": foreign_key.parent.name,
                    "references": foreign_key.target_fullname,
                }
                for foreign_key in sorted(
                    table.foreign_keys,
                    key=lambda key: (key.parent.name, key.target_fullname),
                )
            ],
        }
        for table in sorted(metadata.tables.values(), key=lambda item: item.name)
    ]


def build_site_context() -> dict[str, Any]:
    return {
        "application": "UCBET 4.0",
        "frontends": [
            {
                "name": "Academic portal",
                "framework": "Next.js",
                "basePath": "/",
                "routes": PORTAL_ROUTES,
            },
            {
                "name": "Staff modules",
                "framework": "React with Vite",
                "basePath": "/staff/",
                "routes": STAFF_ROUTES,
            },
        ],
        "databases": [
            {
                "name": "Core academic database",
                "tables": _describe_tables(CoreBase.metadata),
            },
            {
                "name": "Renovation database",
                "tables": _describe_tables(RenovationBase.metadata),
            },
        ],
        "dataPolicy": (
            "This inventory contains route and schema metadata only. It does not contain "
            "database records, uploaded files, credentials, or database connection strings."
        ),
    }
