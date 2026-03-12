import uuid
from datetime import datetime
from pydantic import BaseModel


class ArtifactResponse(BaseModel):
    id: uuid.UUID
    pipeline_id: uuid.UUID
    artifact_type: str
    filename: str
    content: str
    language: str | None
    version: int
    created_at: datetime

    model_config = {"from_attributes": True}


class ArtifactListResponse(BaseModel):
    artifacts: list[ArtifactResponse]
    total: int
