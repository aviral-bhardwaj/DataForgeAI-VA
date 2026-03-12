import uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.pipeline import Pipeline
from app.models.artifact import Artifact
from app.schemas.pipeline import (
    PipelineCreate,
    PipelineResponse,
    PipelineGenerateRequest,
    PipelineRefineRequest,
)
from app.services.agent_service import AgentService

router = APIRouter(prefix="/pipelines", tags=["pipelines"])

DEMO_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


@router.get("", response_model=list[PipelineResponse])
async def list_pipelines(
    project_id: uuid.UUID | None = None, db: AsyncSession = Depends(get_db)
):
    query = select(Pipeline).where(Pipeline.user_id == DEMO_USER_ID)
    if project_id:
        query = query.where(Pipeline.project_id == project_id)
    query = query.order_by(Pipeline.updated_at.desc())

    result = await db.execute(query)
    pipelines = result.scalars().all()

    responses = []
    for p in pipelines:
        count_result = await db.execute(
            select(func.count()).where(Artifact.pipeline_id == p.id)
        )
        count = count_result.scalar()
        responses.append(
            PipelineResponse(
                id=p.id,
                project_id=p.project_id,
                user_id=p.user_id,
                title=p.title,
                description=p.description,
                status=p.status,
                pipeline_config=p.pipeline_config,
                dag_json=p.dag_json,
                error_message=p.error_message,
                created_at=p.created_at,
                updated_at=p.updated_at,
                artifact_count=count or 0,
            )
        )
    return responses


@router.post("", response_model=PipelineResponse, status_code=201)
async def create_pipeline(data: PipelineCreate, db: AsyncSession = Depends(get_db)):
    pipeline = Pipeline(
        id=uuid.uuid4(),
        project_id=data.project_id,
        user_id=DEMO_USER_ID,
        title=data.title,
        description=data.description,
    )
    db.add(pipeline)
    await db.commit()
    await db.refresh(pipeline)
    return PipelineResponse(
        id=pipeline.id,
        project_id=pipeline.project_id,
        user_id=pipeline.user_id,
        title=pipeline.title,
        description=pipeline.description,
        status=pipeline.status,
        pipeline_config=pipeline.pipeline_config,
        dag_json=pipeline.dag_json,
        error_message=pipeline.error_message,
        created_at=pipeline.created_at,
        updated_at=pipeline.updated_at,
        artifact_count=0,
    )


@router.get("/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(pipeline_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    count_result = await db.execute(
        select(func.count()).where(Artifact.pipeline_id == pipeline.id)
    )
    count = count_result.scalar()

    return PipelineResponse(
        id=pipeline.id,
        project_id=pipeline.project_id,
        user_id=pipeline.user_id,
        title=pipeline.title,
        description=pipeline.description,
        status=pipeline.status,
        pipeline_config=pipeline.pipeline_config,
        dag_json=pipeline.dag_json,
        error_message=pipeline.error_message,
        created_at=pipeline.created_at,
        updated_at=pipeline.updated_at,
        artifact_count=count or 0,
    )


@router.delete("/{pipeline_id}", status_code=204)
async def delete_pipeline(pipeline_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    await db.delete(pipeline)
    await db.commit()


@router.post("/{pipeline_id}/generate")
async def generate_pipeline(
    pipeline_id: uuid.UUID,
    body: PipelineGenerateRequest | None = None,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    if body and body.description:
        pipeline.description = body.description
        await db.commit()

    agent = AgentService()
    return StreamingResponse(
        agent.generate_pipeline(pipeline, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{pipeline_id}/stream")
async def stream_pipeline(
    pipeline_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    if pipeline.status == "completed":
        return {"status": "completed", "message": "Pipeline already generated"}

    agent = AgentService()
    return StreamingResponse(
        agent.generate_pipeline(pipeline, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post("/{pipeline_id}/refine")
async def refine_pipeline(
    pipeline_id: uuid.UUID,
    body: PipelineRefineRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Pipeline).where(Pipeline.id == pipeline_id))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    agent = AgentService()
    return StreamingResponse(
        agent.refine_pipeline(pipeline, body.instruction, db),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
