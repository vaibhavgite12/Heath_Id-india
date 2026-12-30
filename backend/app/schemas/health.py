from pydantic import BaseModel


class DatabaseHealth(BaseModel):
    status: str
    migration: str | None
