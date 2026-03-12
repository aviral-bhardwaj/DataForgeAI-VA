import uuid
from datetime import datetime
from pydantic import BaseModel


class PipelineCreate(BaseModel):
    project_id: uuid.UUID
    title: str
    description: str


class PipelineUpdate(BaseModel):
    title: str | None = None
    description: str | None = None


class PipelineResponse(BaseModel):
    id: uuid.UUID
    project_id: uuid.UUID
    user_id: uuid.UUID
    title: str
    description: str
    status: str
    pipeline_config: dict | None
    dag_json: dict | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
    artifact_count: int = 0

    model_config = {"from_attributes": True}


class PipelineGenerateRequest(BaseModel):
    description: str | None = None


class PipelineRefineRequest(BaseModel):
    instruction: str


class GenerationEvent(BaseModel):
    event: str
    step: str | None = None
    message: str | None = None
    content: str | None = None
    artifact_id: str | None = None
    pipeline_id: str | None = None
    artifact_count: int | None = None
