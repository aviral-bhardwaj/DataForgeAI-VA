DASHBOARD_PROMPT_TEMPLATE = """Generate a dashboard configuration for this data pipeline:

PIPELINE CONFIG:
{pipeline_config_json}

ORIGINAL USER DESCRIPTION:
{user_description}

## REQUIRED OUTPUT

Generate a JSON dashboard configuration that can be used with Recharts (React charting library)
and is also compatible with Databricks SQL dashboards.

The JSON should follow this structure:
```json
{{
  "dashboard_title": "Pipeline Dashboard",
  "description": "Dashboard description",
  "refresh_interval": "1h",
  "charts": [
    {{
      "id": "chart_1",
      "type": "bar|line|area|pie|scatter",
      "title": "Chart Title",
      "description": "What this chart shows",
      "data_source": {{
        "catalog": "main",
        "schema": "schema_name",
        "table": "table_name",
        "query": "SELECT ... GROUP BY ..."
      }},
      "config": {{
        "xAxis": {{ "dataKey": "column_name", "label": "X Label" }},
        "yAxis": {{ "label": "Y Label" }},
        "series": [
          {{ "dataKey": "metric_column", "name": "Display Name", "color": "#8884d8" }}
        ]
      }},
      "sample_data": [
        {{ "column1": "value1", "metric": 100 }},
        {{ "column1": "value2", "metric": 200 }}
      ],
      "layout": {{ "row": 0, "col": 0, "width": 6, "height": 4 }}
    }}
  ],
  "filters": [
    {{
      "id": "filter_1",
      "label": "Date Range",
      "type": "date_range",
      "column": "date_column",
      "default": "last_30_days"
    }}
  ]
}}
```

Generate 3-5 relevant charts based on the pipeline's data and business logic.
Include realistic sample data for each chart so the frontend can render previews.
"""
