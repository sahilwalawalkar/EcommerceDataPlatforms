# Architecture

```text
Olist CSV files
      |
      v
Python transformation (src/transform.py)
      |
      +--> Processed CSV files
      |
      v
PostgreSQL staging tables (src/load_to_postgres.py)
      |
      v
Warehouse star schema (sql/warehouse_schema.sql)
      |
      +--> SQL business analysis
      |
      v
Power BI semantic model and interactive report
```

## Layers

- **Raw layer:** unchanged downloaded CSV files.
- **Processed layer:** cleaned and type-normalized CSV files.
- **Database layer:** PostgreSQL tables loaded from processed data.
- **Warehouse layer:** dimensions and a delivered-order-item analytical fact table.
- **Presentation layer:** a PBIP semantic model and four-page Power BI report.

The repository stores code, SQL, report definitions, and documentation. Credentials, raw data, generated data, and local Power BI cache files stay outside version control.
