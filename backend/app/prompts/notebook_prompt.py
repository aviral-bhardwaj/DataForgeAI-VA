NOTEBOOK_PROMPT_TEMPLATE = """Generate a complete, production-ready Databricks PySpark notebook based on this pipeline config:

PIPELINE CONFIG:
{pipeline_config_json}

ORIGINAL USER DESCRIPTION:
{user_description}

## NOTEBOOK STRUCTURE REQUIREMENTS

Generate the notebook with these exact sections (each separated by `# COMMAND ----------`):

### Section 1: Header & Documentation
- Notebook title as markdown cell
- Description, author placeholder, created date, version
- Architecture diagram as ASCII art showing data flow

### Section 2: Parameters & Configuration
```python
# Parameters via widgets
dbutils.widgets.text("env", "dev", "Environment")
dbutils.widgets.text("catalog", "main", "Unity Catalog")
dbutils.widgets.text("source_schema", "", "Source Schema")
dbutils.widgets.text("target_schema", "", "Target Schema")
dbutils.widgets.text("run_date", "", "Run Date (YYYY-MM-DD, empty=today)")

env = dbutils.widgets.get("env")
catalog = dbutils.widgets.get("catalog")
```

### Section 3: Spark Session & Config
```python
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql.window import Window
from delta.tables import DeltaTable
import logging
from datetime import datetime, date

spark = SparkSession.builder.appName("pipeline_name").getOrCreate()
spark.conf.set("spark.sql.shuffle.partitions", "auto")
spark.conf.set("spark.databricks.delta.schema.autoMerge.enabled", "true")

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)
```

### Section 4: Helper Functions
- Data quality check function
- Logging utility
- Upsert/merge helper using DeltaTable

### Section 5: Source Data Ingestion
- Read from source with schema enforcement
- Add ingestion metadata columns: _ingestion_timestamp, _source_file, _batch_id
- Log record count

### Section 6: Transformations
- All business logic transformations
- Column renaming, type casting, derived columns
- Window functions if needed
- Deduplication logic

### Section 7: Data Quality Checks
- Row count validation
- Null checks on critical columns
- Referential integrity checks
- Log DQ results as a DataFrame

### Section 8: Write to Target
- Use Delta MERGE for upserts (if applicable)
- Or overwrite/append based on load type
- .option("mergeSchema", "true")
- Optimize and ZORDER after write if appropriate

### Section 9: Pipeline Summary
- Print final statistics: rows read, rows written, DQ pass/fail, duration
- Log to a pipeline_audit table

Generate the COMPLETE notebook — no placeholders, no "add your logic here" comments.
Every section must have real, runnable PySpark code based on the pipeline config provided.
"""
