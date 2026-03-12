import io
import zipfile
from typing import Sequence


def create_zip_from_artifacts(artifacts: Sequence, pipeline_title: str) -> bytes:
    """Create a ZIP file in memory from a list of artifact objects."""
    folder_name = pipeline_title.lower().replace(" ", "_").replace("-", "_")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for artifact in artifacts:
            file_path = f"{folder_name}/{artifact.filename}"
            zf.writestr(file_path, artifact.content)

    buffer.seek(0)
    return buffer.getvalue()
