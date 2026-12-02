from typing import Dict

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    app_name: str
    environment: str
    database_connected: bool


class SchemaSummaryResponse(BaseModel):
    database_url: str
    data_stores: Dict[str, Dict[str, int]]
    total_tables: int
