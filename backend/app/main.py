"""FastAPI application factory. Run: `uv run uvicorn app.main:app --reload` (in backend/)."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.middleware import MOCK_SCENARIO_HEADER, MockScenarioMiddleware, RequestIdMiddleware
from app.api.openapi import build_openapi
from app.api.v1.router import api_router
from app.core.config import API_PREFIX, API_VERSION, Settings, get_settings
from app.core.errors import install_error_handlers
from app.core.integrity import quick_check
from app.core.logging import setup_logging
from app.services.container import build_mock_services, build_real_services

logger = logging.getLogger(__name__)

CORS_ALLOW_HEADERS = ["Authorization", "Content-Type", "Accept", "X-Request-Id"]
CORS_EXPOSE_HEADERS = ["X-Request-Id", "Retry-After"]

DESCRIPTION = """\
Contract v2 between the frontend and the serving backend. Source of truth: `contract/openapi.yaml`.

* End users register / log in with a username and password and send `Authorization: Bearer <token>`.
* Admins log in with an account listed in the server configuration and use a separate Bearer JWT.
* `POST /conversations/{conversation_id}/messages` streams progress as Server-Sent Events when
  `Accept: text/event-stream`; event payloads are the `Sse*` schemas (see `x-sse-events`).
* The LLM draft is never streamed: the answer is sent once, after citation verification.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if settings.qa_mode == "real":
            missing = quick_check(settings.data_dir, settings.artifacts_dir, settings.dense_model_name)
            if missing:  # PRD 8.6: stop and name the files, never substitute
                listing = "; ".join(f"{r.item} ({r.status})" for r in missing)
                raise RuntimeError(f"Thiếu hoặc lệch đầu vào: {listing}. Chạy scripts/verify_inputs.py.")
            services = build_real_services(settings)
        else:
            services = build_mock_services(settings)
        app.state.services = services
        await services.start()
        logger.info("API ready (qa_mode=%s, app_env=%s)", settings.qa_mode, settings.app_env)
        try:
            yield
        finally:
            await services.aclose()

    app = FastAPI(
        title="GraphRAG-PhoBERT-LegalQA API",
        version=API_VERSION,
        summary="Legal QA over Vietnam's Personal Data Protection Law and Cybersecurity Law, with verified citations.",
        description=DESCRIPTION,
        lifespan=lifespan,
        separate_input_output_schemas=False,
        # demo turns off every dev tool (interactive docs + schema dump)
        docs_url="/docs" if settings.app_env == "dev" else None,
        redoc_url="/redoc" if settings.app_env == "dev" else None,
        openapi_url="/openapi.json" if settings.app_env == "dev" else None,
    )
    app.state.settings = settings
    install_error_handlers(app)
    app.include_router(api_router, prefix=API_PREFIX)

    # Added inner -> outer: CORS wraps everything so error responses also carry CORS headers.
    app.add_middleware(RequestIdMiddleware)
    allow_headers = list(CORS_ALLOW_HEADERS)
    if settings.mock_scenarios_enabled:
        app.add_middleware(MockScenarioMiddleware)
        allow_headers.append(MOCK_SCENARIO_HEADER)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.frontend_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=allow_headers,
        expose_headers=CORS_EXPOSE_HEADERS,
    )
    app.openapi = lambda: build_openapi(app)  # type: ignore[method-assign]
    return app


app = create_app()
