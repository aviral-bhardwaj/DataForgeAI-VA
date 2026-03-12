import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.project import Project
from app.models.pipeline import Pipeline
from app.models.user import User
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
)

router = APIRouter(prefix="/projects", tags=["projects"])

# For development: use a fixed demo user ID
DEMO_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")


async def _ensure_demo_user(db: AsyncSession) -> User:
    """Ensure demo user exists for development."""
    result = await db.execute(select(User).where(User.id == DEMO_USER_ID))
    user = result.scalar_one_or_none()
    if not user:
        user = User(
            id=DEMO_USER_ID,
            clerk_user_id="dev_user",
            email="dev@dataforge.ai",
            name="Dev User",
        )
        db.add(user)
        await db.commit()
    return user


@router.get("", response_model=ProjectListResponse)
async def list_projects(db: AsyncSession = Depends(get_db)):
    await _ensure_demo_user(db)
    result = await db.execute(
        select(Project).where(Project.user_id == DEMO_USER_ID).order_by(Project.updated_at.desc())
    )
    projects = result.scalars().all()

    project_responses = []
    for p in projects:
        count_result = await db.execute(
            select(func.count()).where(Pipeline.project_id == p.id)
        )
        count = count_result.scalar()
        resp = ProjectResponse(
            id=p.id,
            user_id=p.user_id,
            name=p.name,
            description=p.description,
            created_at=p.created_at,
            updated_at=p.updated_at,
            pipeline_count=count or 0,
        )
        project_responses.append(resp)

    return ProjectListResponse(projects=project_responses, total=len(project_responses))


@router.post("", response_model=ProjectResponse, status_code=201)
async def create_project(data: ProjectCreate, db: AsyncSession = Depends(get_db)):
    user = await _ensure_demo_user(db)
    project = Project(
        id=uuid.uuid4(),
        user_id=user.id,
        name=data.name,
        description=data.description,
    )
    db.add(project)
    await db.commit()
    await db.refresh(project)
    return ProjectResponse(
        id=project.id,
        user_id=project.user_id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        pipeline_count=0,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    count_result = await db.execute(
        select(func.count()).where(Pipeline.project_id == project.id)
    )
    count = count_result.scalar()

    return ProjectResponse(
        id=project.id,
        user_id=project.user_id,
        name=project.name,
        description=project.description,
        created_at=project.created_at,
        updated_at=project.updated_at,
        pipeline_count=count or 0,
    )


@router.delete("/{project_id}", status_code=204)
async def delete_project(project_id: uuid.UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.id == project_id))
    project = result.scalar_one_or_none()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.delete(project)
    await db.commit()
