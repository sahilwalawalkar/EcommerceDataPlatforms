# Olist marketplace performance: 7-page Power BI report

A second, deeper Power BI report on the Olist Brazilian e-commerce dataset. It extends the [4-page dashboard](../olist-ecommerce-dashboard/) with a cleaner star schema, 85 DAX measures, customer segmentation (RFM and cohort retention), a geography page and a seller scorecard.

![Executive overview](screenshots/01-executive-overview.png)

The window is the 20 complete months from January 2017 to August 2018 (96,203 delivered orders). The screenshots show the design target with the real figures.

## Pages

| Page | The question it answers | Preview |
| --- | --- | --- |
| Executive overview | How big is the marketplace, how fast is it growing, and is fulfilment healthy? | [view](screenshots/01-executive-overview.png) |
| Products and sellers | Which categories drive GMV, and how concentrated is the seller base? | [view](screenshots/02-products-and-sellers.png) |
| Customers and payments | How do customers pay, and do they come back? | [view](screenshots/03-customers-and-payments.png) |
| Delivery and reviews | How fast and reliable is delivery, and how does that move review scores? | [view](screenshots/04-delivery-and-reviews.png) |
| Customer segments | Which RFM segments hold the value, and how does each cohort retain? | [view](screenshots/05-customer-segments.png) |
| Geography | Where are customers and sellers, and what does distance cost in freight and days? | [view](screenshots/06-geography.png) |
| Seller scorecard | Which sellers are top performers, and which put the customer experience at risk? | [view](screenshots/07-seller-scorecard.png) |

## Findings

1. **Growth.** Delivered GMV reached R$ 15.38M. January to August 2018 ran 143% ahead of the same months in 2017, and November 2017 (Black Friday) was the largest month at R$ 1.15M.
2. **Delivery drives satisfaction.** Orders delivered within a week average 4.42 stars; past 30 days, 2.24. A late order costs about 2 stars.
3. **Almost nobody comes back.** 97% of customers order once and month-1 retention is 0.48%, so growth comes from acquisition.
4. **A clear win-back audience.** 13,773 high-value one-time buyers who have gone quiet hold 27.5% of lifetime customer value.
5. **Distance is expensive.** Same-state shipments arrive in 7.9 days against 15.1 across states, with 43% lower freight per item, yet 59% of sellers are in São Paulo.
6. **Seller risk is concentrated.** The top 10% of sellers bring 66% of GMV, and the second-largest seller is at risk (3.49 review score, 30% of orders shipped late).

## What is in this folder

```text
olist-7-page-report/
|-- Olist Marketplace Report.pbip             # open this in Power BI Desktop
|-- Olist Marketplace Report.Report/          # 7 pages, 47 visuals, theme and page background
|-- Olist Marketplace Report.SemanticModel/   # 10 tables, 9 relationships, 102 measures (TMDL)
|-- dax/measures.dax            # the 85 core measures, for loading into another model
|-- theme/                      # report theme, wave header and page background
|-- scripts/build_model.py      # raw Olist CSVs -> 10 model-ready tables
|-- scripts/gen_pbip.py         # regenerates the .pbip from the tables, measures and theme
|-- data/                       # generated tables, ignored by Git (see data/README.md)
|-- docs/BUILD_GUIDE.md         # model, relationships, measures, page-by-page layout
`-- screenshots/                # the 7 pages
```

## Open it

1. Put the 9 raw Olist CSVs in `data/raw/` at the repository root (see [`data/raw/README.md`](../../../data/raw/README.md)).
2. From the repository root, generate the model tables:

   ```bash
   pip install pandas numpy
   python dashboards/powerbi/olist-7-page-report/scripts/build_model.py data/raw dashboards/powerbi/olist-7-page-report/data
   ```

3. Open `Olist Marketplace Report.pbip` in Power BI Desktop (2024 or later).
4. Go to **Transform data > Edit parameters** and set `DataFolder` to the full path of this folder's `data` directory, using forward slashes (for example `C:/Projects/EcommerceDataPlatforms/dashboards/powerbi/olist-7-page-report/data`). Click **Apply changes**, then **Refresh**.
5. Check the first card: Delivered GMV should read R$ 15.38M. [`docs/BUILD_GUIDE.md`](docs/BUILD_GUIDE.md) lists the expected value of every KPI.

The report filter keeps the 20 complete months (January 2017 to August 2018). The cohort table is loaded for cohorts from January 2017 to February 2018, so every cohort has had time to return. Seventeen helper measures in the `09 Visual helpers` folder hold the top-N cut-offs and minimum-order rules that the charts use. The geography page uses a ranked state chart rather than a map, because map visuals must first be enabled in Power BI's security options.

## Model

Four fact tables (orders, order items, payments, reviews), five dimensions (customer, product, seller, state, date) and a cohort table. Customers are keyed on `customer_unique_id`, so a repeat buyer counts once. Payments and reviews reach the date table through orders, which keeps a single filter path.

## Metric notes

- **GMV** is product price plus freight on delivered orders. It is not accounting revenue.
- **On-time** means delivered on or before the estimated date, compared as dates. Comparing timestamps instead gives 91.9%, the figure in the 4-page report.
- About 1,400 source orders show a carrier pickup before approval. Those negative durations are left blank so they do not pull the averages down.

Data: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0.
