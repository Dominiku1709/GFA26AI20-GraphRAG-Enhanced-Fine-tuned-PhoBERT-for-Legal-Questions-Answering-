from fastapi import APIRouter

from app.api.v1 import admin, attachments, auth, conversations, documents, feedback, messages, system

api_router = APIRouter()
for module in (system, auth, documents, conversations, messages, attachments, feedback, admin):
    api_router.include_router(module.router)
