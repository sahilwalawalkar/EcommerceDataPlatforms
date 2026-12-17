# Olist E-Commerce Data Platform

An end-to-end analytics project built with Python, PostgreSQL, SQL, and Power BI. It transforms the Olist Brazilian e-commerce dataset into cleaned analytical tables, a star-schema warehouse, reusable business queries, and an interactive executive dashboard.

![Executive dashboard](dashboards/powerbi/olist-ecommerce-dashboard/screenshots/Executive%20Overview.png)

## Project highlights

- Reproducible Python ETL using project-relative paths
- PostgreSQL warehouse with customer, product, seller, date, and order-item tables
- Business analysis for GMV, order volume, customers, sellers, delivery, and reviews
- Source-controlled Power BI Project (`.pbip`) with four interactive pages
- A second, seven-page Power BI report with RFM segmentation, cohort retention, geography and a seller scorecard ([`dashboards/powerbi/olist-7-page-report`](dashboards/powerbi/olist-7-page-report/))
- Credentials and generated datasets excluded from version control

## Repository structure

```text
EcommerceDataPlatforms/
|-- dashboards/powerbi/olist-ecommerce-dashboard/
|   |-- Olist E-Commerce Dashboard.pbip
|   |-- Olist E-Commerce Dashboard.Report/
|   |-- Olist E-Commerce Dashboard.SemanticModel/
|   |-- data/                         # local Power BI extracts, ignored by Git
|   `-- screenshots/
|-- data/
|   |-- raw/                          # source CSVs, ignored by Git
|   `-- processed/                    # generated CSVs, ignored by Git
|-- docs/
|-- notebooks/
|-- sql/
|-- src/
|-- .env.example
`-- requirements.txt
```

## Data source and license

The project uses the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). The source dataset contains anonymized marketplace orders from 2016 to 2018 and is distributed separately under **CC BY-NC-SA 4.0**. Dataset files are intentionally not committed to this repository. The MIT license in this repository applies to the project code and documentation, not to the Olist dataset.

## Local setup

### 1. Create a Python environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Configure PostgreSQL

Copy `.env.example` to `.env` and replace the placeholder password:

```powershell
Copy-Item .env.example .env
```

Create the database named in `.env`, then test the connection:

```powershell
python src/test_database.py
```

### 3. Download and transform the data

Download the Olist CSV files from Kaggle and place them in `data/raw/`. Then run:

```powershell
python src/transform.py
python src/load_to_postgres.py
```

### 4. Build the warehouse

Run the SQL scripts in this order:

1. `sql/warehouse_schema.sql`
2. `sql/business_queries.sql`

### 5. Open the Power BI dashboard

Open:

```text
dashboards/powerbi/olist-ecommerce-dashboard/Olist E-Commerce Dashboard.pbip
```

The included local dashboard extracts are ignored by Git. On another computer, generate or copy the required extracts into the dashboard's `data/` folder and update the `DataFolder` parameter in Power BI if the repository is stored elsewhere.

## Metric definitions

- **GMV:** product price plus freight on delivered orders; it is not accounting revenue.
- **Product sales:** product price excluding freight.
- **Average order value:** delivered GMV divided by delivered orders.
- **On-time delivery rate:** delivered orders received on or before the estimated date divided by delivered orders.
- **Review coverage:** delivered orders with at least one review divided by delivered orders.

## Dashboard pages

1. Executive Overview
2. Products & Sellers
3. Customers & Payments
4. Delivery & Experience

## Security

Never commit `.env`, database dumps, credentials, Power BI local caches, or generated extracts. Use `.env.example` only as a configuration template.

## License

Project code and documentation are available under the [MIT License](LICENSE). The source dataset has its own license as described above.
