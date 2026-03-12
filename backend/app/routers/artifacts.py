import uuid
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.artifact import Artifact
from app.models.pipeline import Pipeline
from app.schemas.artifact import ArtifactResponse, ArtifactListResponse
from app.utils.file_utils import create_zip_from_artifacts

router = APIRouter(tags=["artifacts"])


@router.get(
    "/pipelines/{pipeline_id}/artifacts", response_model=ArtifactListResponse
)
async def list_artifacts(
    pipeline_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Artifact)
        .where(Artifact.pipeline_id == pipeline_id)
        .order_by(Artifact.created_at)
    )
    artifacts = result.scalars().all()
    return ArtifactListResponse(
        artifacts=[ArtifactResponse.model_validate(a) for a in artifacts],
        total=len(artifacts),
    )


@router.get("/artifacts/{artifact_id}/download")
async def download_artifact(
    artifact_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Artifact).where(Artifact.id == artifact_id))
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")

    content_type_map = {
        "python": "text/x-python",
        "sql": "text/x-sql",
        "yaml": "text/yaml",
        "json": "application/json",
        "markdown": "text/markdown",
    }
    content_type = content_type_map.get(artifact.language, "text/plain")

    return Response(
        content=artifact.content,
        media_type=content_type,
        headers={
            "Content-Disposition": f'attachment; filename="{artifact.filename}"'
        },
    )


@router.post("/pipelines/{pipeline_id}/artifacts/download-all")
async def download_all_artifacts(
    pipeline_id: uuid.UUID, db: AsyncSession = Depends(get_db)
):
    # Get pipeline for the title
    pipeline_result = await db.execute(
        select(Pipeline).where(Pipeline.id == pipeline_id)
    )
    pipeline = pipeline_result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    result = await db.execute(
        select(Artifact).where(Artifact.pipeline_id == pipeline_id)
    )
    artifacts = result.scalars().all()
    if not artifacts:
        raise HTTPException(status_code=404, detail="No artifacts found")

    zip_bytes = create_zip_from_artifacts(artifacts, pipeline.title)

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{pipeline.title.replace(" ", "_")}_artifacts.zip"'
        },
    )
