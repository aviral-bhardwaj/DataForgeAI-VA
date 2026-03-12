DQ_PROMPT_TEMPLATE = """Generate data quality validation rules for this pipeline:

PIPELINE CONFIG:
{pipeline_config_json}

ORIGINAL USER DESCRIPTION:
{user_description}

## REQUIRED OUTPUT

Generate a Great Expectations-compatible validation suite in YAML format:
```yaml
validation_suite:
  name: "pipeline_name_validation"
  description: "Data quality checks for pipeline"
  target_table: "catalog.schema.table"
  run_frequency: "daily"

  expectations:
    - type: expect_column_to_exist
      column: column_name

    - type: expect_column_values_to_not_be_null
      column: critical_column
      severity: critical

    - type: expect_column_values_to_be_between
      column: numeric_column
      min_value: 0
      max_value: 1000000
      severity: warning

    - type: expect_column_values_to_be_unique
      column: primary_key_column
      severity: critical

    - type: expect_column_values_to_match_regex
      column: email_column
      regex: "^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\\\\.[a-zA-Z0-9-.]+$"
      severity: warning

    - type: expect_table_row_count_to_be_between
      min_value: 1
      max_value: 10000000
      severity: critical

    - type: expect_column_values_to_be_in_set
      column: status_column
      value_set: ["active", "inactive", "pending"]
      severity: warning

  alerts:
    on_failure:
      - type: log
        level: error
      - type: metric
        name: "dq_check_failed"
    on_warning:
      - type: log
        level: warning
```

Generate comprehensive DQ rules appropriate for the pipeline's data types and business logic.
Include at least 8-10 expectations covering nullability, uniqueness, ranges, formats, and row counts.
"""
