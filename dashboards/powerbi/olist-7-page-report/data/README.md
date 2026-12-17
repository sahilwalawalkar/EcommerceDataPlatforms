# Model tables

The CSVs in this folder are generated and ignored by Git. Create them from the raw Olist files with:

```bash
python dashboards/powerbi/olist-7-page-report/scripts/build_model.py data/raw dashboards/powerbi/olist-7-page-report/data
```

| Table | Rows | Grain |
| --- | --- | --- |
| FactOrders | 99,441 | 1 order |
| FactOrderItems | 112,650 | 1 item in an order |
| FactPayments | 103,886 | 1 payment line |
| FactReviews | 99,224 | 1 review |
| DimCustomer | 96,096 | 1 person (`customer_unique_id`), with RFM segment and cohort month |
| DimProduct | 32,951 | 1 product, with English category and category group |
| DimSeller | 3,095 | 1 seller, with lifetime tier |
| DimState | 27 | 1 Brazilian state, with region and centroid |
| DimDate | 791 | 1 day, September 2016 to October 2018 |
| CohortRetention | 189 | cohort month x months since first order |
