# Olist E-Commerce Power BI Dashboard

Open `Olist E-Commerce Dashboard.pbip` with Power BI Desktop.

## Pages

- Executive Overview
- Products & Sellers
- Customers & Payments
- Delivery & Experience

The report uses a source-controlled PBIP structure. Commit the `.pbip`, `.Report`, `.SemanticModel`, screenshots, and documentation. Do not commit `.pbi` cache files, `.pbix` exports, or the generated CSV extracts in `data/`.

## Data location

The semantic model reads CSV extracts through the `DataFolder` Power Query parameter. This checkout is configured for:

```text
F:/Projects/EcommerceDataPlatforms/dashboards/powerbi/olist-ecommerce-dashboard/data
```

If you clone the repository to a different location, open Power BI Desktop, edit the `DataFolder` parameter, and refresh the model.
