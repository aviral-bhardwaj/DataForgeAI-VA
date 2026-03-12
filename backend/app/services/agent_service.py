import json
import re
import uuid
import logging
from typing import AsyncGenerator

import anthropic
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.config import get_settings
from app.models.pipeline import Pipeline
from app.models.artifact import Artifact
from app.prompts.system_prompt import SYSTEM_PROMPT
from app.prompts.notebook_prompt import NOTEBOOK_PROMPT_TEMPLATE
from app.prompts.schema_prompt import SCHEMA_PROMPT_TEMPLATE
from app.prompts.dashboard_prompt import DASHBOARD_PROMPT_TEMPLATE
from app.prompts.dq_prompt import DQ_PROMPT_TEMPLATE
from app.utils.streaming import (
    create_step_start_event,
    create_token_event,
    create_step_complete_event,
    create_generation_complete_event,
    create_error_event,
    format_sse_event,
)

logger = logging.getLogger(__name__)
settings = get_settings()

GENERATION_STEPS = [
    {
        "name": "intent",
        "message": "Analyzing pipeline intent...",
        "prompt_template": (
            "Analyze this pipeline description and extract a structured JSON config.\n\n"
            "USER DESCRIPTION:\n{user_description}\n\n"
            "Return ONLY a valid JSON object with these fields:\n"
            '{{\n'
            '  "pipeline_name": "descriptive_name",\n'
            '  "sources": [{{"name": "...", "system": "...", "format": "...", "location": "..."}}],\n'
            '  "transformations": ["list of transformation descriptions"],\n'
            '  "targets": [{{"name": "...", "layer": "bronze|silver|gold", "catalog": "main", "schema": "...", "table": "..."}}],\n'
            '  "schedule": "cron expression or description",\n'
            '  "load_type": "full|incremental|streaming",\n'
            '  "scd_type": null|1|2,\n'
            '  "data_quality_needs": ["list of DQ requirements"]\n'
            '}}'
        ),
    },
    {
        "name": "notebook",
        "message": "Generating PySpark notebook...",
        "prompt_template": NOTEBOOK_PROMPT_TEMPLATE,
    },
    {
        "name": "schema",
        "message": "Generating Unity Catalog schema...",
        "prompt_template": SCHEMA_PROMPT_TEMPLATE,
    },
    {
        "name": "dashboard",
        "message": "Generating dashboard configuration...",
        "prompt_template": DASHBOARD_PROMPT_TEMPLATE,
    },
    {
        "name": "dq_rules",
        "message": "Generating data quality rules...",
        "prompt_template": DQ_PROMPT_TEMPLATE,
    },
    {
        "name": "readme",
        "message": "Generating documentation...",
        "prompt_template": (
            "Generate a comprehensive README.md for this data pipeline.\n\n"
            "PIPELINE CONFIG:\n{pipeline_config_json}\n\n"
            "ORIGINAL USER DESCRIPTION:\n{user_description}\n\n"
            "Include:\n"
            "1. Pipeline Overview with ASCII architecture diagram\n"
            "2. Source Systems description\n"
            "3. Transformation Logic\n"
            "4. Target Tables (with Unity Catalog paths)\n"
            "5. Data Quality Rules summary\n"
            "6. Schedule & Dependencies\n"
            "7. Parameters & Configuration\n"
            "8. Monitoring & Alerting recommendations\n"
            "9. Runbook (how to execute, troubleshoot)\n"
        ),
    },
]

ARTIFACT_TYPE_MAP = {
    "notebook": {"type": "notebook", "filename_suffix": ".py", "language": "python"},
    "schema": {"type": "schema", "filename_suffix": "_schema.sql", "language": "sql"},
    "schema_meta": {"type": "schema_meta", "filename_suffix": "_metadata.yaml", "language": "yaml"},
    "dashboard": {"type": "dashboard", "filename_suffix": "_dashboard.json", "language": "json"},
    "dq_rules": {"type": "dq_rules", "filename_suffix": "_dq_validation.yaml", "language": "yaml"},
    "readme": {"type": "readme", "filename_suffix": "_README.md", "language": "markdown"},
}


def _extract_artifacts_from_response(content: str) -> list[dict]:
    """Extract artifacts wrapped in <artifact> XML tags from the LLM response."""
    pattern = r'<artifact\s+type="([^"]+)"\s+filename="([^"]+)">\s*(.*?)\s*</artifact>'
    matches = re.findall(pattern, content, re.DOTALL)
    return [
        {"type": m[0], "filename": m[1], "content": m[2].strip()}
        for m in matches
    ]


def _extract_json_from_response(content: str) -> dict | None:
    """Try to extract a JSON object from the LLM response."""
    # Try to find JSON in code blocks first
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(1))
        except json.JSONDecodeError:
            pass
    # Try the whole content
    try:
        return json.loads(content.strip())
    except json.JSONDecodeError:
        pass
    # Try to find any JSON object
    json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', content, re.DOTALL)
    if json_match:
        try:
            return json.loads(json_match.group(0))
        except json.JSONDecodeError:
            pass
    return None


class AgentService:
    def __init__(self):
        self.client = anthropic.AsyncAnthropic(api_key=settings.anthropic_api_key)

    async def generate_pipeline(
        self, pipeline: Pipeline, db: AsyncSession
    ) -> AsyncGenerator[str, None]:
        """Run the full generation pipeline with SSE streaming."""
        pipeline_config = {}
        pipeline_name = pipeline.title.lower().replace(" ", "_")
        artifact_count = 0

        try:
            pipeline.status = "generating"
            await db.commit()

            for step in GENERATION_STEPS:
                step_name = step["name"]

                # Emit step start
                yield await format_sse_event(
                    create_step_start_event(step_name, step["message"])
                )

                # Build prompt
                prompt = step["prompt_template"].format(
                    user_description=pipeline.description,
                    pipeline_config_json=json.dumps(pipeline_config, indent=2)
                    if pipeline_config
                    else "Not yet parsed",
                )

                # Stream from Claude
                full_response = ""
                async with self.client.messages.stream(
                    model="claude-sonnet-4-20250514",
                    max_tokens=8192,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": prompt}],
                ) as stream:
                    async for text in stream.text_stream:
                        full_response += text
                        yield await format_sse_event(
                            create_token_event(step_name, text)
                        )

                # Process step results
                if step_name == "intent":
                    parsed = _extract_json_from_response(full_response)
                    if parsed:
                        pipeline_config = parsed
                        pipeline.pipeline_config = pipeline_config
                        pipeline_name = parsed.get(
                            "pipeline_name", pipeline_name
                        )

                        # Generate DAG from config
                        dag_json = self._generate_dag_from_config(pipeline_config)
                        pipeline.dag_json = dag_json
                        await db.commit()
                else:
                    # Extract artifacts from the response
                    artifacts = _extract_artifacts_from_response(full_response)

                    if artifacts:
                        for art_data in artifacts:
                            artifact = Artifact(
                                id=str(uuid.uuid4()),
                                pipeline_id=pipeline.id,
                                artifact_type=art_data["type"],
                                filename=art_data["filename"],
                                content=art_data["content"],
                                language=ARTIFACT_TYPE_MAP.get(
                                    art_data["type"], {}
                                ).get("language", "text"),
                            )
                            db.add(artifact)
                            artifact_count += 1

                            yield await format_sse_event(
                                create_step_complete_event(
                                    step_name, str(artifact.id)
                                )
                            )
                    else:
                        # No XML tags found — save the full response as a single artifact
                        type_info = ARTIFACT_TYPE_MAP.get(step_name, {})
                        artifact = Artifact(
                            id=str(uuid.uuid4()),
                            pipeline_id=pipeline.id,
                            artifact_type=type_info.get("type", step_name),
                            filename=f"{pipeline_name}{type_info.get('filename_suffix', '.txt')}",
                            content=full_response.strip(),
                            language=type_info.get("language", "text"),
                        )
                        db.add(artifact)
                        artifact_count += 1

                        yield await format_sse_event(
                            create_step_complete_event(step_name, str(artifact.id))
                        )

                await db.commit()

            # Update pipeline status
            pipeline.status = "completed"
            pipeline.conversation_history = [
                {"role": "user", "content": pipeline.description},
                {
                    "role": "assistant",
                    "content": f"Generated {artifact_count} artifacts",
                },
            ]
            await db.commit()

            yield await format_sse_event(
                create_generation_complete_event(str(pipeline.id), artifact_count)
            )

        except Exception as e:
            logger.exception("Pipeline generation failed")
            pipeline.status = "failed"
            pipeline.error_message = str(e)
            await db.commit()
            yield await format_sse_event(create_error_event(str(e)))

    async def refine_pipeline(
        self, pipeline: Pipeline, instruction: str, db: AsyncSession
    ) -> AsyncGenerator[str, None]:
        """Refine an existing pipeline with a follow-up instruction."""
        try:
            pipeline.status = "generating"
            await db.commit()

            # Get existing artifacts
            result = await db.execute(
                select(Artifact).where(Artifact.pipeline_id == pipeline.id)
            )
            existing_artifacts = result.scalars().all()

            # Build context with existing artifacts
            artifacts_context = "\n\n".join(
                f"### {a.artifact_type} ({a.filename}):\n```\n{a.content[:2000]}\n```"
                for a in existing_artifacts
            )

            conversation = pipeline.conversation_history or []
            conversation.append({"role": "user", "content": instruction})

            prompt = (
                f"The user wants to refine their existing pipeline.\n\n"
                f"ORIGINAL DESCRIPTION:\n{pipeline.description}\n\n"
                f"PIPELINE CONFIG:\n{json.dumps(pipeline.pipeline_config or {}, indent=2)}\n\n"
                f"EXISTING ARTIFACTS:\n{artifacts_context}\n\n"
                f"REFINEMENT INSTRUCTION:\n{instruction}\n\n"
                f"Regenerate ONLY the artifacts that need to change based on the instruction. "
                f"Use the same <artifact> XML tag format."
            )

            yield await format_sse_event(
                create_step_start_event("refine", f"Refining: {instruction[:100]}...")
            )

            full_response = ""
            async with self.client.messages.stream(
                model="claude-sonnet-4-20250514",
                max_tokens=8192,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                async for text in stream.text_stream:
                    full_response += text
                    yield await format_sse_event(create_token_event("refine", text))

            # Extract and update artifacts
            new_artifacts = _extract_artifacts_from_response(full_response)
            updated_count = 0

            for art_data in new_artifacts:
                # Find existing artifact of same type
                existing = next(
                    (a for a in existing_artifacts if a.artifact_type == art_data["type"]),
                    None,
                )
                if existing:
                    existing.content = art_data["content"]
                    existing.filename = art_data["filename"]
                    existing.version += 1
                else:
                    artifact = Artifact(
                        id=str(uuid.uuid4()),
                        pipeline_id=pipeline.id,
                        artifact_type=art_data["type"],
                        filename=art_data["filename"],
                        content=art_data["content"],
                        language=ARTIFACT_TYPE_MAP.get(art_data["type"], {}).get(
                            "language", "text"
                        ),
                    )
                    db.add(artifact)
                updated_count += 1

            conversation.append(
                {
                    "role": "assistant",
                    "content": f"Updated {updated_count} artifacts",
                }
            )
            pipeline.conversation_history = conversation
            pipeline.status = "completed"
            await db.commit()

            yield await format_sse_event(
                create_generation_complete_event(str(pipeline.id), updated_count)
            )

        except Exception as e:
            logger.exception("Pipeline refinement failed")
            pipeline.status = "failed"
            pipeline.error_message = str(e)
            await db.commit()
            yield await format_sse_event(create_error_event(str(e)))

    def _generate_dag_from_config(self, config: dict) -> dict:
        """Generate React Flow DAG JSON from pipeline config."""
        nodes = []
        edges = []
        x_offset = 0
        node_ids = []

        # Source nodes
        for i, source in enumerate(config.get("sources", [])):
            node_id = f"source_{i}"
            nodes.append({
                "id": node_id,
                "type": "source",
                "position": {"x": x_offset, "y": i * 120},
                "data": {
                    "label": source.get("name", f"Source {i+1}"),
                    "system": source.get("system", "Unknown"),
                    "layer": "raw",
                    "columns": [],
                    "transformations": [],
                },
            })
            node_ids.append(node_id)

        # Transform node
        x_offset += 300
        transform_id = "transform_0"
        transformations = config.get("transformations", [])
        nodes.append({
            "id": transform_id,
            "type": "transform",
            "position": {"x": x_offset, "y": 60},
            "data": {
                "label": "Transformations",
                "system": "PySpark",
                "layer": "processing",
                "columns": [],
                "transformations": transformations[:5],
            },
        })

        # Edges from sources to transform
        for src_id in node_ids:
            edges.append({
                "id": f"e_{src_id}_{transform_id}",
                "source": src_id,
                "target": transform_id,
                "animated": True,
            })

        # DQ check node
        x_offset += 300
        dq_id = "dq_check_0"
        nodes.append({
            "id": dq_id,
            "type": "dq_check",
            "position": {"x": x_offset, "y": 60},
            "data": {
                "label": "Data Quality",
                "system": "Great Expectations",
                "layer": "validation",
                "columns": [],
                "transformations": config.get("data_quality_needs", [])[:3],
            },
        })
        edges.append({
            "id": f"e_{transform_id}_{dq_id}",
            "source": transform_id,
            "target": dq_id,
            "animated": True,
        })

        # Target nodes
        x_offset += 300
        for i, target in enumerate(config.get("targets", [])):
            target_id = f"target_{i}"
            full_path = (
                f"{target.get('catalog', 'main')}."
                f"{target.get('schema', 'default')}."
                f"{target.get('table', target.get('name', f'target_{i}'))}"
            )
            nodes.append({
                "id": target_id,
                "type": "target",
                "position": {"x": x_offset, "y": i * 120},
                "data": {
                    "label": full_path,
                    "system": "Delta Lake",
                    "layer": target.get("layer", "gold"),
                    "columns": [],
                    "transformations": [],
                },
            })
            edges.append({
                "id": f"e_{dq_id}_{target_id}",
                "source": dq_id,
                "target": target_id,
                "animated": True,
            })

        return {"nodes": nodes, "edges": edges}
