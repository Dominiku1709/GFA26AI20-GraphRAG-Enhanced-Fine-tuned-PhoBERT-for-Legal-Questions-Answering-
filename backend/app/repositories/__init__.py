"""Storage. Services take a `Repository`: in-memory for `QA_MODE=mock`, PostgreSQL for `QA_MODE=real`."""

from app.repositories.memory import InMemoryRepository
from app.repositories.postgres import PostgresRepository

Repository = InMemoryRepository | PostgresRepository
