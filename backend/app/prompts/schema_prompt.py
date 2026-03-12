SCHEMA_PROMPT_TEMPLATE = """Generate Unity Catalog schema artifacts for this pipeline:

PIPELINE CONFIG:
{pipeline_config_json}

ORIGINAL USER DESCRIPTION:
{user_description}

## REQUIRED OUTPUT

### 1. DDL File (schema_ddl.sql)
Generate complete CREATE TABLE statements with:
- Full 3-part Unity Catalog naming: `CREATE TABLE IF NOT EXISTS catalog.schema.table_name`
- All columns with correct Delta Lake data types
- COMMENT on table and each column
- TBLPROPERTIES including: delta.autoOptimize.optimizeWrite, delta.autoOptimize.autoCompact
- PARTITIONED BY clause where appropriate
- LOCATION for external tables (if applicable)

Example pattern:
```sql
CREATE TABLE IF NOT EXISTS {{catalog}}.{{schema}}.{{table_name}} (
  id BIGINT NOT NULL COMMENT 'Primary key',
  ...
  _ingestion_timestamp TIMESTAMP COMMENT 'Record ingestion time',
  _batch_id STRING COMMENT 'ETL batch identifier'
)
USING DELTA
COMMENT 'Description of this table'
TBLPROPERTIES (
  'delta.autoOptimize.optimizeWrite' = 'true',
  'delta.autoOptimize.autoCompact' = 'true',
  'quality' = 'silver'
);
```

### 2. Metadata YAML (schema_metadata.yaml)
Generate Unity Catalog metadata in this structure:
```yaml
catalog: main
schema: schema_name
tables:
  - name: table_name
    description: "Human readable description"
    layer: bronze|silver|gold
    owner: data_engineering
    tags:
      domain: finance|marketing|operations|etc
      pii: true|false
      refresh_frequency: daily|hourly|realtime
    columns:
      - name: column_name
        data_type: BIGINT|STRING|TIMESTAMP|etc
        description: "Column description"
        nullable: true|false
        pii: false
    primary_keys: [id]
    partition_columns: [date_partition]
    z_order_columns: [frequently_filtered_column]
```
"""
