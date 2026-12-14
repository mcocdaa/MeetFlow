import asyncio
from collections.abc import Iterable
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.routing import APIRoute
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401 - registers SQLAlchemy metadata
from app.agendas.router import router as agendas_router
from app.attachments.router import router as attachments_router
from app.attachments.storage import AttachmentStorage
from app.auth.router import admin_router, router as auth_router
from app.calendar.router import router as calendar_router
from app.auth.service import AuthService
from app.config import Settings
from app.collaboration.router import comments_router, router as collaboration_router
from app.database import Database
from app.errors import install_error_handlers
from app.inbox.router import router as inbox_router
from app.meetings.router import router as meetings_router
from app.meetings.scheduler import MeetingSeriesScheduler
from app.outcomes.router import router as outcomes_router
from app.plugins.manager import PluginManager
from app.plugins.worker import PluginJobWorker
from app.plugins.router import (
    actions_router as plugin_actions_router,
    admin_router as plugin_admin_router,
    jobs_router,
    meeting_actions_router,
)
from app.projects.router import router as projects_router, updates_router
from app.runtime_info import package_version, readiness_payload
from app.schema_guard import reject_legacy_schema
from app.workspace.router import router as workspace_router


def _build_versioned_api_router(routers: Iterable[APIRouter]) -> APIRouter:
    """Create an explicit `/api/v1/*` router mirroring every `/api/*` route for native OpenAPI exposure."""
    v1_router = APIRouter()
    seen: set[tuple[str, frozenset[str]]] = set()
    for router in routers:
        for route in router.routes:
            if not isinstance(route, APIRoute):
                continue
            if not route.path.startswith("/api/") or route.path.startswith("/api/v1/"):
                continue
            v1_path = "/api/v1/" + route.path[len("/api/") :]
            methods = frozenset(route.methods or ())
            if (v1_path, methods) in seen:
                continue
            seen.add((v1_path, methods))
            v1_router.add_api_route(
                v1_path,
                route.endpoint,
                response_model=route.response_model,
                status_code=route.status_code,
                tags=list(route.tags) if route.tags else None,
                dependencies=list(route.dependencies) if route.dependencies else None,
                summary=route.summary,
                description=route.description,
                response_description=route.response_description,
                responses=dict(route.responses) if route.responses else None,
                deprecated=route.deprecated,
                methods=sorted(methods),
                operation_id=f"v1_{route.unique_id}",
                response_model_include=route.response_model_include,
                response_model_exclude=route.response_model_exclude,
                response_model_by_alias=route.response_model_by_alias,
                response_model_exclude_unset=route.response_model_exclude_unset,
                response_model_exclude_defaults=route.response_model_exclude_defaults,
                response_model_exclude_none=route.response_model_exclude_none,
                include_in_schema=route.include_in_schema,
                response_class=route.response_class,
                name=f"v1_{route.name}",
            )
    return v1_router


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved = settings or Settings()
    database = Database(resolved.database_url)
    auth_service = AuthService(resolved)
    attachment_storage = AttachmentStorage(resolved.data_dir, resolved.max_upload_bytes)
    plugin_manager = PluginManager(
        resolved.plugins_dir,
        database,
        resolved.app_secret_key,
        resolved.plugin_timeout_seconds,
    )
    plugin_worker = PluginJobWorker(database, plugin_manager)
    series_scheduler = MeetingSeriesScheduler(database)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        resolved.data_dir.mkdir(parents=True, exist_ok=True)
        resolved.plugins_dir.mkdir(parents=True, exist_ok=True)
        attachment_storage.initialize()
        if resolved.app_env == "test":
            database.create_schema()
        else:
            reject_legacy_schema(database.engine)
            database.migrate()
        with database.session() as session:
            auth_service.bootstrap_admin(session)
        plugin_manager.load_enabled()
        plugin_worker.recover()
        worker_task = (
            asyncio.create_task(plugin_worker.serve())
            if resolved.app_env != "test"
            else None
        )
        scheduler_task = (
            asyncio.create_task(series_scheduler.serve())
            if resolved.app_env != "test"
            else None
        )
        try:
            yield
        finally:
            plugin_worker.stop()
            series_scheduler.stop()
            for task in (worker_task, scheduler_task):
                if task is None:
                    continue
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
        database.engine.dispose()

    app = FastAPI(title="MeetFlow", version=package_version(), lifespan=lifespan)
    app.state.settings = resolved
    app.state.database = database
    app.state.auth_service = auth_service
    app.state.attachment_storage = attachment_storage
    app.state.plugin_manager = plugin_manager
    app.state.plugin_worker = plugin_worker
    app.state.series_scheduler = series_scheduler
    install_error_handlers(app)

    system_router = APIRouter(tags=["system"])

    @system_router.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @system_router.get("/api/meta")
    def meta() -> dict[str, str]:
        return {"version": package_version()}

    @system_router.get("/api/health/ready")
    def readiness() -> JSONResponse:
        payload, ready = readiness_payload(
            database,
            plugin_manager,
            plugin_worker,
            test_mode=resolved.app_env == "test",
        )
        return JSONResponse(status_code=200 if ready else 503, content=payload)

    api_routers = (
        system_router,
        auth_router,
        admin_router,
        meetings_router,
        agendas_router,
        attachments_router,
        plugin_admin_router,
        plugin_actions_router,
        meeting_actions_router,
        jobs_router,
        projects_router,
        updates_router,
        outcomes_router,
        workspace_router,
        collaboration_router,
        comments_router,
        inbox_router,
        calendar_router,
    )
    for router in api_routers:
        app.include_router(router)
    app.include_router(_build_versioned_api_router(api_routers))

    @app.middleware("http")
    async def reject_cross_origin_writes(request: Request, call_next):
        origin = request.headers.get("origin", "").rstrip("/")
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and origin
            and origin not in resolved.trusted_origin_set
        ):
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "origin_forbidden",
                        "message": "请求来源不受信任",
                    }
                },
            )
        return await call_next(request)

    frontend_dist = resolved.frontend_dist.resolve()
    frontend_index = frontend_dist / "index.html"
    frontend_assets = frontend_dist / "assets"
    if frontend_index.is_file():
        if frontend_assets.is_dir():
            app.mount(
                "/assets",
                StaticFiles(directory=frontend_assets),
                name="frontend-assets",
            )

        @app.get("/{full_path:path}", include_in_schema=False)
        def serve_frontend(full_path: str):
            if full_path == "api" or full_path.startswith("api/"):
                raise HTTPException(status_code=404)
            return FileResponse(frontend_index)

    return app


app = create_app()
