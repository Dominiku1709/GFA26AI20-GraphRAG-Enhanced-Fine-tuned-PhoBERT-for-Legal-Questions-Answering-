from fastapi import APIRouter

from app.api.v1 import admin, conversations, documents, feedback, messages, system

api_router = APIRouter()
for module in (system, documents, conversations, messages, feedback, admin):
    api_router.include_router(module.router)
