from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.endpoints import (
    admissions_demo,
    admissions_student,
    assistant,
    auth,
    grades,
    records_catalog_demo,
    student_records,
    transcripts,
    users,
)
from app.core.config import settings as core_settings
from app.modules.renovation.api.router import api_router as renovation_router
from app.modules.renovation.api.v1.endpoints import health as renovation_health
from app.modules.renovation.core.config import get_settings as get_renovation_settings
from app.modules.renovation.core.errors import register_exception_handlers
from app.modules.renovation.db.base import Base as RenovationBase
from app.modules.renovation.db.session import Database as RenovationDatabase
from app.modules.renovation.models import (  # noqa: F401
    ActivityLog,
    Contractor,
    ProgressUpdate,
    ProjectAssignment,
    ProjectDocument,
    ProjectStatusHistory,
    RenovationProject,
)
from app.modules.renovation.services.storage import FileStorage


API_PREFIX = "/api/v1"
CORS_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


def create_app() -> FastAPI:
    renovation_settings = get_renovation_settings().model_copy(
        update={
            "auth_secret_key": core_settings.SECRET_KEY,
            "auth_roles_claim": "role",
        }
    )
    renovation_database = RenovationDatabase(
        renovation_settings.database_url,
        echo=renovation_settings.database_echo,
    )
    storage = FileStorage(
        renovation_settings.storage_dir,
        renovation_settings.max_upload_size_bytes,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        storage.root.mkdir(parents=True, exist_ok=True)
        if renovation_settings.environment in {"development", "test"}:
            RenovationBase.metadata.create_all(renovation_database.engine)
        yield
        renovation_database.dispose()

    app = FastAPI(title="UCBET 4.0 API", lifespan=lifespan)
    app.state.settings = renovation_settings
    app.state.database = renovation_database
    app.state.storage = storage
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["Content-Disposition"],
    )
    register_exception_handlers(app)

    app.include_router(auth.router, prefix=API_PREFIX)
    app.include_router(assistant.router, prefix=API_PREFIX)
    app.include_router(admissions_demo.router, prefix=API_PREFIX)
    app.include_router(admissions_student.router, prefix=API_PREFIX)
    app.include_router(grades.router, prefix=API_PREFIX)
    app.include_router(student_records.router, prefix=API_PREFIX)
    app.include_router(records_catalog_demo.router, prefix=API_PREFIX)
    app.include_router(transcripts.router, prefix=API_PREFIX)
    app.include_router(users.router, prefix=API_PREFIX)
    renovation_prefix = f"{API_PREFIX}/renovation"
    app.include_router(renovation_health.router, prefix=renovation_prefix)
    app.include_router(renovation_router, prefix=renovation_prefix)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app


app = create_app()
