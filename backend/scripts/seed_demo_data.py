"""Seed demo data for DataForge AI development.

Run with: python -m scripts.seed_demo_data
"""

import uuid
import os
import sys
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base
from app.models.user import User
from app.models.project import Project
from app.models.pipeline import Pipeline
from app.models.artifact import Artifact

DEMO_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
PROJECT_1_ID = uuid.UUID("00000000-0000-0000-0000-000000000010")
PROJECT_2_ID = uuid.UUID("00000000-0000-0000-0000-000000000020")
PIPELINE_1_ID = uuid.UUID("00000000-0000-0000-0000-000000000100")
PIPELINE_2_ID = uuid.UUID("00000000-0000-0000-0000-000000000200")
PIPELINE_3_ID = uuid.UUID("00000000-0000-0000-0000-000000000300")

NOTEBOOK_CONTENT = '''# Databricks notebook source
# MAGIC %md
# MAGIC # Sales Data Ingestion Pipeline
# MAGIC **Description:** Ingest daily CSV files from S3 into Bronze Delta table, transform to Silver
# MAGIC **Author:** DataForge AI
# MAGIC **Version:** 1.0

# COMMAND ----------

# Parameters
dbutils.widgets.text("env", "dev", "Environment")
dbutils.widgets.text("catalog", "main", "Unity Catalog")
dbutils.widgets.text("source_schema", "raw", "Source Schema")
dbutils.widgets.text("target_schema", "sales", "Target Schema")
dbutils.widgets.text("run_date", "", "Run Date (YYYY-MM-DD, empty=today)")

env = dbutils.widgets.get("env")
catalog = dbutils.widgets.get("catalog")
source_schema = dbutils.widgets.get("source_schema")
target_schema = dbutils.widgets.get("target_schema")
run_date = dbutils.widgets.get("run_date")

# COMMAND ----------

from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql import types as T
from pyspark.sql.window import Window
from delta.tables import DeltaTable
import logging
from datetime import datetime, date

spark = SparkSession.builder.appName("sales_ingestion_pipeline").getOrCreate()
spark.conf.set("spark.sql.shuffle.partitions", "auto")
spark.conf.set("spark.databricks.delta.schema.autoMerge.enabled", "true")

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

# COMMAND ----------

def log_pipeline_event(event_type: str, message: str, record_count: int = 0):
    """Log pipeline events for monitoring."""
    logger.info(f"[{event_type}] {message} | Records: {record_count}")

def check_data_quality(df, checks: list) -> dict:
    """Run data quality checks and return results."""
    results = {"passed": 0, "failed": 0, "checks": []}
    for check in checks:
        col, check_type = check["column"], check["type"]
        if check_type == "not_null":
            fail_count = df.filter(F.col(col).isNull()).count()
            passed = fail_count == 0
        elif check_type == "positive":
            fail_count = df.filter(F.col(col) <= 0).count()
            passed = fail_count == 0
        else:
            passed = True
            fail_count = 0
        results["checks"].append({"column": col, "type": check_type, "passed": passed, "failures": fail_count})
        if passed:
            results["passed"] += 1
        else:
            results["failed"] += 1
    return results

# COMMAND ----------

# Bronze Layer: Raw Ingestion
source_path = "s3://raw-data/sales/"

bronze_schema = T.StructType([
    T.StructField("order_id", T.StringType(), False),
    T.StructField("customer_id", T.StringType(), False),
    T.StructField("product_sku", T.StringType(), True),
    T.StructField("quantity", T.IntegerType(), True),
    T.StructField("unit_price", T.DoubleType(), True),
    T.StructField("order_date", T.StringType(), True),
])

df_bronze = (
    spark.read.format("csv")
    .option("header", "true")
    .schema(bronze_schema)
    .load(source_path)
    .withColumn("_ingestion_timestamp", F.current_timestamp())
    .withColumn("_source_file", F.input_file_name())
    .withColumn("_batch_id", F.lit(f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}"))
)

bronze_count = df_bronze.count()
log_pipeline_event("INGESTION", "Bronze layer loaded", bronze_count)

# COMMAND ----------

# Write Bronze
(
    df_bronze.write
    .format("delta")
    .mode("append")
    .option("mergeSchema", "true")
    .saveAsTable(f"{catalog}.{target_schema}.sales_bronze")
)

log_pipeline_event("WRITE", f"Bronze table written: {catalog}.{target_schema}.sales_bronze", bronze_count)

# COMMAND ----------

# Silver Layer: Transformations
df_silver = (
    df_bronze
    .withColumn("order_date", F.to_date(F.col("order_date"), "yyyy-MM-dd"))
    .withColumn("total_amount", F.col("quantity") * F.col("unit_price"))
    .withColumn("quantity", F.col("quantity").cast(T.IntegerType()))
    .withColumn("unit_price", F.col("unit_price").cast(T.DoubleType()))
)

# Deduplicate by order_id (keep latest)
window_spec = Window.partitionBy("order_id").orderBy(F.col("_ingestion_timestamp").desc())
df_silver = (
    df_silver
    .withColumn("_row_num", F.row_number().over(window_spec))
    .filter(F.col("_row_num") == 1)
    .drop("_row_num")
)

silver_count = df_silver.count()
log_pipeline_event("TRANSFORM", "Silver layer transformed", silver_count)

# COMMAND ----------

# Data Quality Checks
dq_checks = [
    {"column": "order_id", "type": "not_null"},
    {"column": "customer_id", "type": "not_null"},
    {"column": "quantity", "type": "positive"},
    {"column": "unit_price", "type": "positive"},
]

dq_results = check_data_quality(df_silver, dq_checks)
log_pipeline_event("DQ", f"Passed: {dq_results['passed']}, Failed: {dq_results['failed']}")

# COMMAND ----------

# Write Silver
(
    df_silver.write
    .format("delta")
    .mode("overwrite")
    .option("mergeSchema", "true")
    .option("overwriteSchema", "true")
    .saveAsTable(f"{catalog}.{target_schema}.sales_silver")
)

# Optimize
spark.sql(f"OPTIMIZE {catalog}.{target_schema}.sales_silver ZORDER BY (order_date, customer_id)")

log_pipeline_event("WRITE", f"Silver table written: {catalog}.{target_schema}.sales_silver", silver_count)

# COMMAND ----------

# Pipeline Summary
print(f"""
{'='*60}
PIPELINE EXECUTION SUMMARY
{'='*60}
Pipeline: Sales Data Ingestion
Run Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Bronze Records Ingested: {bronze_count}
Silver Records Written:  {silver_count}
DQ Checks Passed: {dq_results['passed']}/{dq_results['passed'] + dq_results['failed']}
Status: {'SUCCESS' if dq_results['failed'] == 0 else 'WARNING - DQ failures detected'}
{'='*60}
""")
'''

SCHEMA_DDL = """-- Unity Catalog DDL for Sales Pipeline
-- Generated by DataForge AI

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.sales_bronze (
  order_id STRING NOT NULL COMMENT 'Unique order identifier',
  customer_id STRING NOT NULL COMMENT 'Customer identifier',
  product_sku STRING COMMENT 'Product SKU code',
  quantity INT COMMENT 'Order quantity',
  unit_price DOUBLE COMMENT 'Unit price in USD',
  order_date STRING COMMENT 'Order date as string from source',
  _ingestion_timestamp TIMESTAMP COMMENT 'Record ingestion time',
  _source_file STRING COMMENT 'Source file path',
  _batch_id STRING COMMENT 'ETL batch identifier'
)
USING DELTA
COMMENT 'Bronze layer: Raw sales data ingested from S3 CSV files'
TBLPROPERTIES (
  'delta.autoOptimize.optimizeWrite' = 'true',
  'delta.autoOptimize.autoCompact' = 'true',
  'quality' = 'bronze'
);

CREATE TABLE IF NOT EXISTS ${catalog}.${schema}.sales_silver (
  order_id STRING NOT NULL COMMENT 'Unique order identifier',
  customer_id STRING NOT NULL COMMENT 'Customer identifier',
  product_sku STRING COMMENT 'Product SKU code',
  quantity INT COMMENT 'Order quantity',
  unit_price DOUBLE COMMENT 'Unit price in USD',
  order_date DATE COMMENT 'Order date (properly typed)',
  total_amount DOUBLE COMMENT 'Calculated: quantity * unit_price',
  _ingestion_timestamp TIMESTAMP COMMENT 'Record ingestion time',
  _source_file STRING COMMENT 'Source file path',
  _batch_id STRING COMMENT 'ETL batch identifier'
)
USING DELTA
COMMENT 'Silver layer: Cleaned and deduplicated sales data'
TBLPROPERTIES (
  'delta.autoOptimize.optimizeWrite' = 'true',
  'delta.autoOptimize.autoCompact' = 'true',
  'quality' = 'silver'
)
PARTITIONED BY (order_date);
"""

SCHEMA_META = """catalog: main
schema: sales
tables:
  - name: sales_bronze
    description: "Bronze layer: Raw sales data ingested from S3 CSV files"
    layer: bronze
    owner: data_engineering
    tags:
      domain: sales
      pii: false
      refresh_frequency: daily
    columns:
      - name: order_id
        data_type: STRING
        description: "Unique order identifier"
        nullable: false
        pii: false
      - name: customer_id
        data_type: STRING
        description: "Customer identifier"
        nullable: false
        pii: false
      - name: product_sku
        data_type: STRING
        description: "Product SKU code"
        nullable: true
        pii: false
      - name: quantity
        data_type: INT
        description: "Order quantity"
        nullable: true
        pii: false
      - name: unit_price
        data_type: DOUBLE
        description: "Unit price in USD"
        nullable: true
        pii: false
      - name: order_date
        data_type: STRING
        description: "Order date as string from source"
        nullable: true
        pii: false
    primary_keys: [order_id]

  - name: sales_silver
    description: "Silver layer: Cleaned and deduplicated sales data"
    layer: silver
    owner: data_engineering
    tags:
      domain: sales
      pii: false
      refresh_frequency: daily
    columns:
      - name: order_id
        data_type: STRING
        description: "Unique order identifier"
        nullable: false
        pii: false
      - name: customer_id
        data_type: STRING
        description: "Customer identifier"
        nullable: false
        pii: false
      - name: total_amount
        data_type: DOUBLE
        description: "Calculated total: quantity * unit_price"
        nullable: true
        pii: false
      - name: order_date
        data_type: DATE
        description: "Order date (properly typed)"
        nullable: true
        pii: false
    primary_keys: [order_id]
    partition_columns: [order_date]
    z_order_columns: [customer_id]
"""

DASHBOARD_JSON = """{
  "dashboard_title": "Sales Pipeline Dashboard",
  "description": "Monitoring dashboard for the sales ingestion pipeline",
  "refresh_interval": "1h",
  "charts": [
    {
      "id": "daily_sales",
      "type": "line",
      "title": "Daily Sales Trend",
      "description": "Total sales amount by day",
      "data_source": {
        "catalog": "main",
        "schema": "sales",
        "table": "sales_silver",
        "query": "SELECT order_date, SUM(total_amount) as total_sales, COUNT(*) as order_count FROM main.sales.sales_silver GROUP BY order_date ORDER BY order_date"
      },
      "config": {
        "xAxis": {"dataKey": "order_date", "label": "Date"},
        "yAxis": {"label": "Total Sales ($)"},
        "series": [
          {"dataKey": "total_sales", "name": "Total Sales", "color": "#8884d8"}
        ]
      },
      "sample_data": [
        {"order_date": "2024-01-01", "total_sales": 15420.50, "order_count": 145},
        {"order_date": "2024-01-02", "total_sales": 18230.75, "order_count": 168},
        {"order_date": "2024-01-03", "total_sales": 12890.25, "order_count": 132},
        {"order_date": "2024-01-04", "total_sales": 21540.00, "order_count": 195},
        {"order_date": "2024-01-05", "total_sales": 19870.50, "order_count": 178}
      ],
      "layout": {"row": 0, "col": 0, "width": 6, "height": 4}
    },
    {
      "id": "top_products",
      "type": "bar",
      "title": "Top Products by Revenue",
      "description": "Highest revenue products",
      "data_source": {
        "catalog": "main",
        "schema": "sales",
        "table": "sales_silver",
        "query": "SELECT product_sku, SUM(total_amount) as revenue FROM main.sales.sales_silver GROUP BY product_sku ORDER BY revenue DESC LIMIT 10"
      },
      "config": {
        "xAxis": {"dataKey": "product_sku", "label": "Product"},
        "yAxis": {"label": "Revenue ($)"},
        "series": [
          {"dataKey": "revenue", "name": "Revenue", "color": "#82ca9d"}
        ]
      },
      "sample_data": [
        {"product_sku": "SKU-001", "revenue": 45230.00},
        {"product_sku": "SKU-015", "revenue": 38900.50},
        {"product_sku": "SKU-042", "revenue": 32100.25},
        {"product_sku": "SKU-007", "revenue": 28750.00},
        {"product_sku": "SKU-023", "revenue": 24500.75}
      ],
      "layout": {"row": 0, "col": 6, "width": 6, "height": 4}
    },
    {
      "id": "order_count",
      "type": "area",
      "title": "Order Volume Over Time",
      "description": "Number of orders per day",
      "data_source": {
        "catalog": "main",
        "schema": "sales",
        "table": "sales_silver",
        "query": "SELECT order_date, COUNT(*) as order_count FROM main.sales.sales_silver GROUP BY order_date ORDER BY order_date"
      },
      "config": {
        "xAxis": {"dataKey": "order_date", "label": "Date"},
        "yAxis": {"label": "Orders"},
        "series": [
          {"dataKey": "order_count", "name": "Orders", "color": "#ffc658"}
        ]
      },
      "sample_data": [
        {"order_date": "2024-01-01", "order_count": 145},
        {"order_date": "2024-01-02", "order_count": 168},
        {"order_date": "2024-01-03", "order_count": 132},
        {"order_date": "2024-01-04", "order_count": 195},
        {"order_date": "2024-01-05", "order_count": 178}
      ],
      "layout": {"row": 1, "col": 0, "width": 12, "height": 4}
    }
  ],
  "filters": [
    {
      "id": "date_range",
      "label": "Date Range",
      "type": "date_range",
      "column": "order_date",
      "default": "last_30_days"
    }
  ]
}"""

DQ_RULES = """validation_suite:
  name: "sales_pipeline_validation"
  description: "Data quality checks for the sales ingestion pipeline"
  target_table: "main.sales.sales_silver"
  run_frequency: "daily"

  expectations:
    - type: expect_column_to_exist
      column: order_id
      severity: critical

    - type: expect_column_to_exist
      column: customer_id
      severity: critical

    - type: expect_column_values_to_not_be_null
      column: order_id
      severity: critical

    - type: expect_column_values_to_not_be_null
      column: customer_id
      severity: critical

    - type: expect_column_values_to_be_unique
      column: order_id
      severity: critical

    - type: expect_column_values_to_be_between
      column: quantity
      min_value: 1
      max_value: 100000
      severity: warning

    - type: expect_column_values_to_be_between
      column: unit_price
      min_value: 0.01
      max_value: 1000000
      severity: warning

    - type: expect_column_values_to_be_between
      column: total_amount
      min_value: 0.01
      max_value: 100000000
      severity: warning

    - type: expect_column_values_to_not_be_null
      column: order_date
      severity: warning

    - type: expect_table_row_count_to_be_between
      min_value: 1
      max_value: 50000000
      severity: critical

  alerts:
    on_failure:
      - type: log
        level: error
      - type: metric
        name: "dq_check_failed"
    on_warning:
      - type: log
        level: warning
"""

README_CONTENT = """# Sales Data Ingestion Pipeline

## Overview

This pipeline ingests daily CSV files from S3 and processes them through a Bronze-Silver
medallion architecture in Databricks with Unity Catalog.

```
┌─────────────┐    ┌──────────────┐    ┌──────────────┐    ┌──────────────┐
│   S3 CSV    │───>│    Bronze    │───>│  Transform   │───>│    Silver    │
│  Raw Files  │    │  Raw Ingest  │    │  & Dedup     │    │   Cleaned    │
└─────────────┘    └──────────────┘    └──────────────┘    └──────────────┘
```

## Source Systems

| Source | Format | Location | Schedule |
|--------|--------|----------|----------|
| Sales Orders | CSV | s3://raw-data/sales/ | Daily 2am |

## Target Tables

| Table | Layer | Path |
|-------|-------|------|
| sales_bronze | Bronze | main.sales.sales_bronze |
| sales_silver | Silver | main.sales.sales_silver |

## Transformations

1. **Type Casting**: order_date string → DATE, quantity → INT, unit_price → DOUBLE
2. **Derived Columns**: total_amount = quantity × unit_price
3. **Deduplication**: By order_id, keeping the latest ingested record
4. **Metadata**: Added _ingestion_timestamp, _source_file, _batch_id

## Data Quality Rules

- order_id: NOT NULL, UNIQUE
- customer_id: NOT NULL
- quantity: > 0
- unit_price: > 0
- order_date: valid date format

## Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| env | dev | Environment (dev/staging/prod) |
| catalog | main | Unity Catalog name |
| source_schema | raw | Source schema |
| target_schema | sales | Target schema |
| run_date | today | Run date override |

## Schedule

Daily at 2:00 AM UTC via Databricks Workflows.

## Monitoring

- Pipeline audit logs written to console
- DQ check results logged per run
- Recommend setting up alerts on DQ failures
"""

DAG_JSON = {
    "nodes": [
        {
            "id": "source_0",
            "type": "source",
            "position": {"x": 0, "y": 60},
            "data": {
                "label": "S3 CSV Files",
                "system": "S3",
                "layer": "raw",
                "columns": ["order_id", "customer_id", "product_sku", "quantity", "unit_price", "order_date"],
                "transformations": [],
            },
        },
        {
            "id": "transform_0",
            "type": "transform",
            "position": {"x": 300, "y": 0},
            "data": {
                "label": "Bronze Ingestion",
                "system": "PySpark",
                "layer": "bronze",
                "columns": [],
                "transformations": ["Schema enforcement", "Add metadata columns"],
            },
        },
        {
            "id": "transform_1",
            "type": "transform",
            "position": {"x": 600, "y": 0},
            "data": {
                "label": "Silver Transform",
                "system": "PySpark",
                "layer": "silver",
                "columns": [],
                "transformations": ["Type casting", "Calculate total_amount", "Deduplicate by order_id"],
            },
        },
        {
            "id": "dq_check_0",
            "type": "dq_check",
            "position": {"x": 600, "y": 120},
            "data": {
                "label": "Data Quality",
                "system": "Great Expectations",
                "layer": "validation",
                "columns": [],
                "transformations": ["Null checks", "Range validation", "Uniqueness"],
            },
        },
        {
            "id": "target_0",
            "type": "target",
            "position": {"x": 900, "y": 0},
            "data": {
                "label": "main.sales.sales_bronze",
                "system": "Delta Lake",
                "layer": "bronze",
                "columns": [],
                "transformations": [],
            },
        },
        {
            "id": "target_1",
            "type": "target",
            "position": {"x": 900, "y": 120},
            "data": {
                "label": "main.sales.sales_silver",
                "system": "Delta Lake",
                "layer": "silver",
                "columns": [],
                "transformations": [],
            },
        },
    ],
    "edges": [
        {"id": "e_s0_t0", "source": "source_0", "target": "transform_0", "animated": True},
        {"id": "e_t0_t1", "source": "transform_0", "target": "transform_1", "animated": True},
        {"id": "e_t0_tgt0", "source": "transform_0", "target": "target_0", "animated": True},
        {"id": "e_t1_dq", "source": "transform_1", "target": "dq_check_0", "animated": True},
        {"id": "e_dq_tgt1", "source": "dq_check_0", "target": "target_1", "animated": True},
    ],
}


def seed():
    db_url = os.environ.get(
        "SYNC_DATABASE_URL",
        os.environ.get(
            "DATABASE_URL",
            "postgresql://dataforge:dataforge_secret@localhost:5432/dataforge",
        ),
    ).replace("postgresql+asyncpg://", "postgresql://")

    engine = create_engine(db_url)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        # Check if already seeded
        existing = session.get(User, DEMO_USER_ID)
        if existing:
            print("Demo data already exists. Skipping seed.")
            return

        # Create demo user
        user = User(
            id=DEMO_USER_ID,
            clerk_user_id="dev_user",
            email="dev@dataforge.ai",
            name="Dev User",
            credits_remaining=100,
        )
        session.add(user)

        # Create projects
        project1 = Project(
            id=PROJECT_1_ID,
            user_id=DEMO_USER_ID,
            name="E-commerce Analytics",
            description="End-to-end analytics pipeline for e-commerce platform",
        )
        project2 = Project(
            id=PROJECT_2_ID,
            user_id=DEMO_USER_ID,
            name="Financial Reporting",
            description="Financial data aggregation and reporting pipelines",
        )
        session.add_all([project1, project2])

        # Create pipelines
        pipeline1 = Pipeline(
            id=PIPELINE_1_ID,
            project_id=PROJECT_1_ID,
            user_id=DEMO_USER_ID,
            title="Sales Data Ingestion",
            description="Ingest daily CSV files from S3 into Bronze and Silver Delta tables",
            status="completed",
            pipeline_config={
                "pipeline_name": "sales_data_ingestion",
                "sources": [{"name": "S3 CSV Files", "system": "S3", "format": "csv", "location": "s3://raw-data/sales/"}],
                "transformations": ["Type casting", "Calculate total_amount", "Deduplicate by order_id"],
                "targets": [
                    {"name": "sales_bronze", "layer": "bronze", "catalog": "main", "schema": "sales", "table": "sales_bronze"},
                    {"name": "sales_silver", "layer": "silver", "catalog": "main", "schema": "sales", "table": "sales_silver"},
                ],
                "schedule": "0 2 * * *",
                "load_type": "incremental",
            },
            dag_json=DAG_JSON,
        )

        pipeline2 = Pipeline(
            id=PIPELINE_2_ID,
            project_id=PROJECT_1_ID,
            user_id=DEMO_USER_ID,
            title="Customer 360 View",
            description="Build a customer 360 pipeline joining Salesforce, orders, and support tickets",
            status="completed",
            pipeline_config={
                "pipeline_name": "customer_360",
                "sources": [
                    {"name": "Salesforce Customers", "system": "PostgreSQL", "format": "jdbc", "location": "salesforce.customers"},
                    {"name": "Order History", "system": "Delta", "format": "delta", "location": "raw.ecommerce.orders"},
                    {"name": "Support Tickets", "system": "Kafka", "format": "streaming", "location": "support.tickets"},
                ],
                "transformations": ["Join sources", "Calculate LTV", "Customer segmentation", "SCD Type 2"],
                "targets": [{"name": "customer_360", "layer": "gold", "catalog": "main", "schema": "analytics", "table": "customer_360"}],
                "schedule": "0 3 * * *",
                "load_type": "incremental",
                "scd_type": 2,
            },
        )

        pipeline3 = Pipeline(
            id=PIPELINE_3_ID,
            project_id=PROJECT_2_ID,
            user_id=DEMO_USER_ID,
            title="Revenue Aggregation",
            description="Aggregate daily revenue from multiple sources into a Gold reporting table",
            status="pending",
        )

        session.add_all([pipeline1, pipeline2, pipeline3])

        # Create artifacts for pipeline 1
        artifacts = [
            Artifact(
                id=uuid.uuid4(), pipeline_id=PIPELINE_1_ID,
                artifact_type="notebook", filename="sales_data_ingestion.py",
                content=NOTEBOOK_CONTENT, language="python",
            ),
            Artifact(
                id=uuid.uuid4(), pipeline_id=PIPELINE_1_ID,
                artifact_type="schema", filename="schema_ddl.sql",
                content=SCHEMA_DDL, language="sql",
            ),
            Artifact(
                id=uuid.uuid4(), pipeline_id=PIPELINE_1_ID,
                artifact_type="schema_meta", filename="schema_metadata.yaml",
                content=SCHEMA_META, language="yaml",
            ),
            Artifact(
                id=uuid.uuid4(), pipeline_id=PIPELINE_1_ID,
                artifact_type="dashboard", filename="dashboard_config.json",
                content=DASHBOARD_JSON, language="json",
            ),
            Artifact(
                id=uuid.uuid4(), pipeline_id=PIPELINE_1_ID,
                artifact_type="dq_rules", filename="dq_validation.yaml",
                content=DQ_RULES, language="yaml",
            ),
            Artifact(
                id=uuid.uuid4(), pipeline_id=PIPELINE_1_ID,
                artifact_type="readme", filename="README.md",
                content=README_CONTENT, language="markdown",
            ),
        ]
        session.add_all(artifacts)

        session.commit()
        print("Demo data seeded successfully!")
        print(f"  - 1 user: {user.email}")
        print(f"  - 2 projects: {project1.name}, {project2.name}")
        print(f"  - 3 pipelines")
        print(f"  - 6 artifacts for '{pipeline1.title}'")


if __name__ == "__main__":
    seed()
