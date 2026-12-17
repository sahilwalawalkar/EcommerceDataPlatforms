# Olist e-commerce Power BI build guide

## Overview

This guide builds a 7-page Power BI report on the Olist Brazilian e-commerce dataset (99,441 orders, Sep 2016 to Oct 2018). It goes past the repo’s own 4-page report: a cleaner star schema, 85 DAX measures, a customer segmentation page, a geography page and a seller scorecard.

See every page with its real numbers in [`../screenshots/`](../screenshots/) before you start building.

### What is in the kit

| File | What it is |
| --- | --- |
| `data/*.csv` | 10 model-ready tables: 4 facts, 5 dimensions, 1 cohort table. Load these, not the raw Olist files. |
| `dax/measures.dax` | Every measure in this guide, grouped by display folder. Paste into DAX query view or Tabular Editor. |
| `theme/olist-theme.json` | Report theme (colours, fonts, card and visual defaults) and the wave header image, as PNG and SVG. |
| `scripts/build_model.py` | The Python that turns the 9 raw Olist CSVs into the 10 model tables. Re-run it to regenerate. |
| `README.md` | Overview of this report, its pages and how to build it. This guide lives in `docs/BUILD_GUIDE.md`. |

### The 7 pages

| # | Page | The question it answers |
| --- | --- | --- |
| 1 | Executive overview | How big is the marketplace, how fast is it growing, and is fulfilment healthy? |
| 2 | Products & sellers | Which categories drive GMV, and how concentrated is the seller base? |
| 3 | Customers & payments | How do customers pay, and do they come back? |
| 4 | Delivery & reviews | How fast and reliable is delivery, and how does that move review scores? |
| 5 | Customer segmentation | Which RFM segments hold the value, and how does each cohort retain? |
| 6 | Geography | Where are customers and sellers, and what does distance cost in freight and days? |
| 7 | Seller scorecard | Which sellers are top performers, and which put the customer experience at risk? |

### Design system

The look borrows from Brazilian modernism: a deep petrol header band carrying the Copacabana promenade wave, forest green and ipê-tree gold for data, and Georgia for titles and big numbers. Every page uses the same frame: a 1280 x 720 canvas on a pale sage page, the 104 px header band with the title and two slicers, one connected KPI strip of five values, then two or three chart cards. Cards are white with a 10 px radius and a hairline border, no shadow.

| Role | Hex | Used for |
| --- | --- | --- |
| Header petrol | `#0F2E2C` | Header band (`theme/header-wave.png`) |
| Wave | `#174541` | The wave pattern inside the band |
| Gold accent | `#E2B13C` | The short bar at the top of the band |
| Page sage | `#EEF2EF` | Canvas |
| Card | `#FFFFFF` | Every visual container, hairline border `#DCE3DF` |
| Primary text | `#1B2B29` | Titles, values |
| Secondary text | `#5E6B68` | Labels, axes, subtitles |
| Series 1, forest green | `#00856A` | The main measure on every chart |
| Series 2, ipê gold | `#D99A00` | Comparison series and warnings (At risk sellers, cross-state shipping) |
| Series 3, ipê purple | `#A23B72` | A third category |
| Muted | `#A9B5B1` | Context: rolling averages, share of customers, the Solid tier |
| Good / critical | `#0AAC23` / `#DC3C3D` | Status only, always with an icon or label |

The three series colours passed a colour-blind and contrast check in light and dark mode. Keep them in this order, and never put two y-axes on one chart.

## Step 1: Load the data and build the model

The model is a star schema with four fact tables. Every fact links to dimensions only, never to another fact on a shared date, so no relationship path is ambiguous.

### 1.1 Load the 10 CSVs

1. Create a folder parameter: Home > Transform data > Manage parameters > New. Name it `DataFolder`, type Text, value = the full path to the kit’s `data` folder (e.g. `C:\Projects\olist-powerbi\data\`).
2. Get data > Text/CSV, pick `FactOrders.csv`, click Transform data. In the Source step, replace the hard-coded path with `DataFolder & "FactOrders.csv"`. Set the encoding to 65001 (UTF-8) so state names like São Paulo keep their accents.
3. Repeat for the other 9 files (right-click the query > Duplicate, change the file name).
4. Set the column types below, then Close & Apply.

| Table | Rows | Grain | Columns to type explicitly |
| --- | --- | --- | --- |
| FactOrders | 99,441 | 1 order | `purchase_date` Date; the 5 timestamps Date/Time; all `is_*`, `has_comment`, `seller_shipped_late` True/False; `delivery_days`, `delivery_variance_days`, `*_hours`, `*_days` Decimal; money columns Fixed decimal |
| FactOrderItems | 112,650 | 1 item in an order | `purchase_date` Date; `is_delivered`, `is_same_state`, `seller_shipped_late`, `order_delivered_late` True/False; `price`, `freight_value`, `item_value` Fixed decimal |
| FactPayments | 103,886 | 1 payment line | `payment_value` Fixed decimal |
| FactReviews | 99,224 | 1 review | `review_score` Whole number; `has_comment`, `order_delivered_late` True/False |
| DimCustomer | 96,096 | 1 real person (`customer_unique_id`) | `first_order_date`, `cohort_month` Date; `delivered_value` Fixed decimal |
| DimProduct | 32,951 | 1 product |  |
| DimSeller | 3,095 | 1 seller | `first_sale_date` Date |
| DimState | 27 | 1 Brazilian state | `latitude`, `longitude` Decimal; set Data category Latitude / Longitude |
| DimDate | 791 | 1 day, Sep 2016 to Oct 2018 | `date`, `month_start` Date; `is_weekend`, `in_analysis_window` True/False |
| CohortRetention | 189 | cohort month x months since first order | `cohort_month` Date; `retention_rate` Percentage |

Olist gives every order a new `customer_id`. The kit keys customers on `customer_unique_id` (called `customer_key`), so repeat buyers are counted as one person. That is why there are 96,096 customers, not 99,441.

### 1.2 Create the relationships

Turn off Auto date/time first (File > Options > Current file > Data load). Then in Model view, create these 9 relationships, all one-to-many with single-direction filtering:

| From (one side) | To (many side) |
| --- | --- |
| DimDate\[date\] | FactOrders\[purchase\_date\] |
| DimDate\[date\] | FactOrderItems\[purchase\_date\] |
| DimCustomer\[customer\_key\] | FactOrders\[customer\_key\] |
| DimCustomer\[customer\_key\] | FactOrderItems\[customer\_key\] |
| DimState\[state\_code\] | DimCustomer\[customer\_state\] |
| DimProduct\[product\_id\] | FactOrderItems\[product\_id\] |
| DimSeller\[seller\_id\] | FactOrderItems\[seller\_id\] |
| FactOrders\[order\_id\] | FactPayments\[order\_id\] |
| FactOrders\[order\_id\] | FactReviews\[order\_id\] |

FactPayments and FactReviews have no date link of their own. They are filtered through FactOrders, which keeps a single path from DimDate.

### 1.3 Finish the model

1. Mark DimDate as the date table (Table tools > Mark as date table > `date`).
2. Sort by column: `DimDate[year_month]` by `year_month_sort`, `DimDate[month_name]` by `month_num`, `DimDate[weekday_name]` by `weekday_num`, `FactOrders[delivery_bucket]` by `delivery_bucket_sort`, `DimCustomer[rfm_segment]` by `rfm_segment_sort`, `DimSeller[seller_tier]` by `seller_tier_sort`.
3. Hide every key and sort column in Report view (`*_id`, `customer_key`, `*_sort`).
4. Add a report-level filter: `DimDate[in_analysis_window]` is True. This keeps Jan 2017 to Aug 2018, the 20 complete months. 2016 has only 329 orders and Sep to Oct 2018 has 20, so they distort every trend line and YoY figure.

## Step 2: Add the DAX measures

All 85 measures live in one file, `dax/measures.dax`, and load in one click.

1. Home > Enter data. Name the table `_Measures`, leave it empty, click Load.
2. Open DAX query view (left rail). Paste the whole `measures.dax` file.
3. Click **Update model with changes** above the `DEFINE` line. All measures land in `_Measures`.
4. Delete `Column1` from `_Measures`. The table moves to the top of the Data pane with a calculator icon.
5. In Model view, select measures in bulk and set the display folder and format string from the table below.

| Display folder | Measures | Format string |
| --- | --- | --- |
| 01 Sales | Delivered GMV, Product Sales, Freight Revenue, Average Order Value, GMV per Customer | `"R$" #,0.00` (cards: `"R$" #,0.0,,"M"` for GMV) |
| 01 Sales | Delivered Orders, Total Orders, Canceled Orders, Unique Customers | `#,0` |
| 01 Sales | Freight Share of GMV, Freight % of Product Value, Cancellation Rate | `0.0%` |
| 02 Time intelligence | GMV PY, GMV YTD, GMV YTD PY, GMV 3M Rolling Avg | `"R$" #,0` |
| 02 Time intelligence | GMV YoY %, GMV YTD Growth %, Orders YoY % | `+0.0%;-0.0%;0.0%` |
| 03 Products & sellers | Item GMV, GMV per Seller, Avg Item Price, Avg Item Freight | `"R$" #,0.00` |
| 03 Products & sellers | Category GMV Share, Item Freight % of Price, Top 10% Seller GMV Share, Same-State Item Share | `0.0%` |
| 04 Customers & payments | Payment Value, Avg Payment Value | `"R$" #,0.00` |
| 04 Customers & payments | Payment Share, Credit Card Share, Repeat Order Share, Repeat Customer Rate | `0.0%` |
| 05 Delivery & reviews | Avg Delivery Days, Avg Days vs Estimate, Avg Seller Handling Days, Avg Carrier Transit Days | `0.0` |
| 05 Delivery & reviews | Avg Review Score, Review Score On Time, Review Score Late, Item Review Score | `0.00` |
| 05 Delivery & reviews | On-Time Delivery Rate, Late Delivery Rate, Review Coverage, Negative Review Share | `0.0%` |
| 06 Segmentation | Segment Customer Share, Segment Value Share, Cohort Retention Rate, Month-1 Retention | `0.0%` (cohort cells: `0.00%`) |
| 07 Seller scorecard | Seller Late Ship Rate, Seller Cancel Rate, Tier GMV Share, SP Share of GMV | `0.0%` |

### Four measures worth understanding before an interview

- **Item Review Score** uses `AVERAGEX(SUMMARIZE(...order_id, order_review_score))`. A 3-item order has one review; averaging the item rows would count it three times. The same pattern powers Seller Review Score.
- **Top 10% Seller GMV Share** builds a virtual table of sellers with their GMV, keeps the top 10% with `TOPN`, and divides. It answers “how dependent is the marketplace on a few sellers?” in one card.
- **Repeat Customer Rate** counts each customer’s non-canceled orders inside the current filter, so it responds to the date slicer. A static column on DimCustomer would not.
- **GMV YTD Growth %** returns blank, not -100%, when there is no prior year, so the 2017 cards don’t show a false collapse.

## Step 3: Apply the theme and build one page template

Build page 1’s frame once, then duplicate the page six times. Every page then shares the header, slicers and card grid.

1. View > Themes > Browse for themes > `theme/olist-theme.json`. Cards, slicers, tables and charts pick up the white card style, 10 px radius, Georgia callout numbers and the green, gold and purple series order.
2. Format page > Canvas settings: 1280 x 720. The sage page background `#EEF2EF` comes from the theme.
3. Header band: Insert > Image > `theme/header-wave.png` at x 0, y 0, 1280 x 104 (the `.svg` is the same picture if you prefer a vector). Add a text box on it at x 24, y 14: page title in Georgia 24 pt `#F1F5F2`, then a subtitle line in Segoe UI 10 pt `#A7C1BA`.
4. Slicers on the band, right side: `DimDate[date]` as a Between slicer (x 860, y 14, 200 x 44) and `DimState[state_name]` as a dropdown (x 1070, y 14, 190 x 44), both with background `#FFFFFF` at 90% opacity. Turn on View > Sync slicers and sync both to all pages except page 5.
5. Page navigator: Insert > Buttons > Navigator > Page navigator, on the band at x 24, y 66, height 28. Shape Pill. Default: fill transparent, 1 px border `#3C5F5B`, text `#A7C1BA`. Selected: fill `#F1F5F2`, text `#0F2E2C`, bold.
6. KPI strip at y 120: one white rectangle (x 24, 1232 x 96, radius 14, border `#DCE3DF`), then five New Card visuals inside it with transparent backgrounds, divided by 1 px vertical lines in `#DCE3DF`. Each card carries a reference label, e.g. YoY growth under GMV.
7. Chart area from y 232 to y 704: two cards 608 wide, or three 400 wide, with 16 px gutters. Give the hero chart of each page the full width or a double-height slot.

Rules that keep every page clean:

- One measure per y-axis. Where the old report put GMV and prior-year GMV on one chart that is fine, they share a unit; never pair GMV with a count on two axes.
- Axis titles off (the theme does this); say the unit in the visual title instead, e.g. “Delivered GMV by month (R$)”.
- Data labels only on bar charts with 15 bars or fewer, and only for the value that matters.
- No donut charts for order status: 97% delivered makes every other slice unreadable. Use a sorted bar chart or a single cancellation-rate card.

## Step 4: Build the 7 pages

Each page lists its KPI cards with the value you should see with no slicer applied (Jan 2017 to Aug 2018), then the visuals by position. If your card shows a different number, check the relationship or type step before moving on.

### Page 1: Executive overview

Subtitle: “Marketplace size, growth and fulfilment health.”

| KPI card | Measure | Expected value | Reference label |
| --- | --- | --- | --- |
| Delivered GMV | Delivered GMV | R$ 15.38M | GMV YTD Growth % → +143% YTD vs last year |
| Delivered orders | Delivered Orders | 96,203 | Cancellation Rate → 1.2% |
| Customers | Unique Customers | 93,096 | Repeat Customer Rate → 3.0% |
| Average order value | Average Order Value | R$ 159.83 | Items per Order → 1.14 |
| On-time delivery | On-Time Delivery Rate | 93.2% | Avg Delivery Days → 12.5 |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 2/3 width | Line chart “Delivered GMV by month (R$)” | X `DimDate[year_month]`; Y Delivered GMV, GMV 3M Rolling Avg (dashed, grey `#A9B5B1`) |
| Right, 1/3 width, top | Clustered bar “GMV by category group” | Y `DimProduct[category_group]`; X Item GMV; sorted descending; data labels on |
| Right, 1/3 width, bottom | Clustered bar “Orders by status” | Y `FactOrders[order_status]`; X Total Orders; log scale off; exclude “delivered” with a visual filter and title it “Orders not delivered”, so the 2,881 exceptions are readable |

Talking point: GMV grew 143% year on year (Jan to Aug 2018 vs 2017), and the Black Friday spike in Nov 2017 is the single biggest month.

### Page 2: Products & sellers

Subtitle: “Which categories drive GMV, and how concentrated is supply?”

| KPI card | Measure | Expected value |
| --- | --- | --- |
| Item GMV | Item GMV | R$ 15.38M |
| Items sold | Items Sold | 109,872 |
| Avg item price | Avg Item Price | R$ 119.96 |
| Active sellers | Active Sellers | 2,945 |
| Top 10% seller share | Top 10% Seller GMV Share | 66.1% |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 1/2 | Bar “Top 15 categories by GMV (R$)” | Y `DimProduct[category]`; X Item GMV; Top N filter = 15 by Item GMV; tooltip Item Review Score, Item Freight % of Price |
| Right, 1/2, top | Scatter “Price vs review by category” | Details `DimProduct[category]`; X Avg Item Price; Y Item Review Score; Size Item GMV; visual filter Item Orders >= 200 |
| Right, 1/2, bottom | Bar “Freight as % of price, by weight” | Y `DimProduct[weight_band]`; X Item Freight % of Price |

Talking point: Health & beauty leads with R$ 1.41M. Ten percent of sellers produce 66% of GMV, so seller retention is a concentration risk.

### Page 3: Customers & payments

Subtitle: “How customers pay and whether they come back.”

| KPI card | Measure | Expected value |
| --- | --- | --- |
| Payment value | Payment Value | R$ 15.38M |
| Credit card share | Credit Card Share | 78.5% |
| Avg card installments | Avg Card Installments | 3.5 |
| Repeat customer rate | Repeat Customer Rate | 3.0% |
| GMV per customer | GMV per Customer | R$ 165 |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 1/3 | Bar “Payment value by method (R$)” | Y `FactPayments[payment_type]`; X Payment Value; tooltip Payment Share |
| Middle, 1/3 | Column “Card orders by installment plan” | Add a grouping on `FactPayments[payment_installments]`: 1, 2-3, 4-6, 7-10, 11+. X that group; Y Orders Paid; visual filter payment\_type = Credit card |
| Right, 1/3 | Stacked column “New vs repeat orders by month” | X `DimDate[year_month]`; Y New Customer Orders, Repeat Customer Orders (stacked: they sum to delivered orders) |

Talking point: 97% of customers buy once. The marketplace grows through acquisition, not loyalty, which sets up page 5.

### Page 4: Delivery & reviews

Subtitle: “How fast and reliable delivery is, and what it does to reviews.”

| KPI card | Measure | Expected value |
| --- | --- | --- |
| Avg delivery days | Avg Delivery Days | 12.5 |
| On-time delivery | On-Time Delivery Rate | 93.2% |
| Late orders | Late Orders | 6,531 |
| Avg review score | Avg Review Score | 4.16 |
| Review penalty for late | Review Penalty for Late | 2.02 (4.29 on time vs 2.27 late) |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 1/2 (hero) | Column “Review score by delivery time” | X `FactOrders[delivery_bucket]`; Y Avg Review Score; data labels on; tooltip Delivered Orders; Y axis starts at 0 |
| Right, 1/2, top | Line “On-time delivery rate by month” | X `DimDate[year_month]`; Y On-Time Delivery Rate; constant line at 0.90 labelled “90% target” |
| Right, 1/2, bottom left | Stacked bar “Where the days go” | One bar; values Avg Seller Handling Days (2.8) and Avg Carrier Transit Days (9.3). Together they cover the trip after approval (about 12.2 of the 12.5 days) |
| Right, 1/2, bottom right | Column “Reviews by star rating” | X `FactReviews[review_score]` (set to Don’t summarize); Y Reviews |

Talking point: orders that take 30+ days average 2.24 stars against 4.42 for orders delivered within a week. The carrier leg is 3x longer than the seller leg, so carrier performance is the lever.

### Page 5: Customer segmentation

Subtitle: “Who holds the value, and does anyone come back?” RFM segments and cohorts are lifetime attributes, so select the date slicer, then Format > Edit interactions and set every visual on this page to None. Unsync the state slicer here too. Add a page-level filter on CohortRetention\[cohort\_month\] from Jan 2017 to Feb 2018: later cohorts have not had 12 months to come back, and without the filter Month-1 Retention reads 0.45% instead of 0.48%.

| KPI card | Measure | Expected value |
| --- | --- | --- |
| Customers with a delivered order | Segment Customers | 93,350 |
| Avg customer value | Avg Customer Value | R$ 165 |
| Month-1 retention | Month-1 Retention | 0.48% |
| Champions | Segment Customers, filtered to Champions | 1,203 |
| At-risk high-value | Segment Value Share, filtered to At risk high-value | 27.5% of value |

How the segments are built (in `build_model.py`): recency and monetary value are split into quintiles, 5 = most recent or highest spend. Frequency is 1 for one order, 3 for two, 5 for three or more, because 97% of customers have one order and quintiles would be meaningless.

| Segment | Rule | Customers | Share of value |
| --- | --- | --- | --- |
| Champions | 2+ orders, R 4-5 | 1,203 | 2.5% |
| Loyal (lapsing) | 2+ orders, R 1-3 | 1,598 | 3.1% |
| New high-value | 1 order, R 4-5, M 4-5 | 14,412 | 28.2% |
| New low-value | 1 order, R 4-5, M 1-3 | 21,725 | 10.3% |
| Cooling | 1 order, R 3 | 18,068 | 17.7% |
| At risk high-value | 1 order, R 1-2, M 4-5 | 13,773 | 27.5% |
| Hibernating | 1 order, R 1-2, M 1-3 | 22,571 | 10.6% |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 1/2 | Clustered bar “Share of customers vs share of value” | Y `DimCustomer[rfm_segment]`; X Segment Customer Share (grey `#A9B5B1`), Segment Value Share (blue). Same unit, one axis |
| Right, 1/2 | Matrix “Cohort retention, months after first order” | Rows `CohortRetention[cohort_month]` (filter Jan 2017 to Feb 2018); Columns `months_since_first` (filter 1 to 12); Values Cohort Retention Rate; Cell elements > Background colour > gradient `#FFFFFF` to `#00856A` |

Talking point: 15% of customers are high-value one-timers who have gone quiet, and they hold 27.5% of lifetime value. A win-back campaign aimed at them is the clearest action in the dataset.

### Page 6: Geography

Subtitle: “Where demand sits, and what distance costs.” Enable map visuals first: File > Options > Security > Use Map and Filled Map visuals.

| KPI card | Measure | Expected value |
| --- | --- | --- |
| States served | States Served | 27 |
| São Paulo share of GMV | SP Share of GMV | 37.5% |
| Freight % of product value | Freight % of Product Value | 16.7% |
| Same-state items | Same-State Item Share | 36.2% |
| Avg delivery days | Avg Delivery Days | 12.5 |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 1/2 (full height) | Azure Map “Customer GMV by state” | Latitude `DimState[latitude]`; Longitude `DimState[longitude]`; Size Delivered GMV; Colour Avg Delivery Days, gradient `#DDF0E9` to `#00523F`; tooltip state\_name, On-Time Delivery Rate |
| Right, 1/2, top | Table “State scorecard” | `DimState[state_name]`, `region`, Delivered GMV, Avg Delivery Days, On-Time Delivery Rate, Freight % of Product Value, Avg Review Score. Data bars on GMV; red font when Avg Delivery Days > 20 |
| Right, 1/2, bottom | Clustered bar “Same-state vs cross-state shipping” | Y `FactOrderItems[is_same_state]` (rename values to Same state / Cross state with a grouping); X Item Delivery Days; tooltip Avg Item Freight |

Talking point: same-state orders arrive in 7.9 days vs 15.1 cross-state, with freight of R$ 13.49 vs R$ 23.68 per item. 1,751 of 2,945 sellers sit in São Paulo, so the North pays the most for distance: Roraima waits 29.9 days.

### Page 7: Seller scorecard

Subtitle: “Who to grow, who to coach.” The tier is a lifetime label set in `build_model.py`; the measures beside it respond to the slicers.

| Tier | Rule (lifetime) | Sellers | Share of GMV |
| --- | --- | --- | --- |
| Top performer | review 4.3+ and late shipping 5% or less | 273 | 13.1% |
| Solid | everything between | 740 | 64.5% |
| At risk | review below 3.5, or late shipping above 20%, or cancellations above 5% | 258 | 13.9% |
| Too few orders | fewer than 10 orders | 1,824 | 8.6% |

| KPI card | Measure | Expected value |
| --- | --- | --- |
| Active sellers | Active Sellers | 2,945 |
| GMV per seller | GMV per Seller | R$ 5,221 |
| Seller late-ship rate | Seller Late Ship Rate | 8.9% |
| Seller review score | Seller Review Score | 4.09 |
| At-risk share of GMV | Tier GMV Share, filtered to At risk | 13.9% |

| Position | Visual | Fields |
| --- | --- | --- |
| Left, 1/3 | Bar “GMV share by seller tier” | Y `DimSeller[seller_tier]`; X Tier GMV Share; data labels on |
| Right, 2/3, top | Scatter “Review score vs late shipping” | Details `DimSeller[seller_label]`; X Seller Late Ship Rate; Y Seller Review Score; Size Item GMV; Legend `seller_tier`; visual filter tier is not “Too few orders”. Colours: Top performer `#00856A`, Solid `#A9B5B1`, At risk `#D99A00` |
| Bottom, full width | Table “Top 25 sellers by GMV” | Seller GMV Rank, `seller_label`, `seller_state`, `seller_tier`, Item GMV, Seller Orders, Seller Review Score, Seller Late Ship Rate. Top N 25 on seller\_label by Item GMV. Font colour: field value CF Review Colour and CF Late Ship Colour |

Talking point: the second-largest seller (R$ 238K) is At risk, with a 3.49 review score and 30% of orders handed to the carrier late. Fixing one seller protects 1.5% of GMV.

## Step 5: Finishing touches

These four additions are what separate a portfolio report from a class exercise.

1. **Report-page tooltip.** New page “TT Category”, Page information > Allow use as tooltip, canvas Tooltip (320 x 240). Put Item GMV, Item Review Score, Avg Item Price and a small line of Item GMV by `year_month` on it. On page 2’s category bar, Format > Tooltips > Type Report page > TT Category.
2. **Drill-through to a seller.** New page “Seller detail”: add `DimSeller[seller_label]` to the drill-through well, then KPI cards for that seller, Item GMV by month, its top categories, and an order table (`order_id`, purchase\_date, Item GMV, order\_review\_score, seller\_shipped\_late). Right-click any seller on page 7 > Drill through.
3. **Reset button.** On every page add a Blank button with a bookmark “Reset filters” (Data on, Current page) captured with no slicer selections.
4. **Mobile layout and alt text.** View > Mobile layout: stack the KPI cards and the hero chart only. Give every visual alt text (Format > General > Alt text) with its one-line finding.

Before you publish: hide any helper column you did not use, collapse the filter pane (View > Filters, lock the report-level filter), set the landing page to page 1, and save as `.pbip` so the report diffs cleanly on GitHub.

## Metric definitions and data notes

| Metric | Definition |
| --- | --- |
| Delivered order | `order_status` = delivered and a customer delivery date exists (96,203 in the window) |
| GMV | Product price + freight on delivered orders. Not accounting revenue: Olist earns a commission on it |
| Average order value | Delivered GMV / delivered orders |
| On-time | Delivered on or before the estimated delivery date, compared as dates |
| Delivery days | Purchase timestamp to customer delivery timestamp, in fractional days |
| Seller late shipping | Order handed to the carrier after the item’s `shipping_limit_date` |
| Repeat customer | A `customer_unique_id` with 2+ non-canceled orders |
| Review score per order | The latest-answered review when an order has more than one (547 orders do) |
| Seller handling / carrier transit | Approval to carrier pickup, and carrier pickup to customer. About 1,400 Olist orders show a pickup before approval (a source-data error); those negative durations are left blank so they don’t pull the averages down |

### Why some numbers differ from the repo’s own report

- **On-time rate is 93.2%, not 91.9%, and late orders are 6.5K, not 8K.** The repo compares the delivery timestamp with the estimated date, which Olist stores at midnight, so an order delivered at 3 pm on the promised day counts as late. The repo’s README defines on-time as “on or before the estimated date”, which this kit follows. Reproducing the timestamp comparison on the raw data gives exactly 91.9% and 7,826 late orders.
- **GMV is R$ 15.38M, not R$ 15.42M.** This kit’s report-level filter drops the 349 orders from 2016 and Sep to Oct 2018. Remove the filter and you get R$ 15.42M, matching the repo.
- **One customer row per person.** The repo’s SQL `dim_customer` is a SELECT DISTINCT over unique id, zip, city and state, so a customer who moved appears twice. This kit keeps one row per `customer_unique_id`, with their latest address.

### Five findings to lead with

1. GMV grew 143% year on year (Jan to Aug 2018 vs 2017), with Nov 2017 (Black Friday) the largest month at R$ 1.15M.
2. Delivery time drives satisfaction: 4.42 stars within a week, 2.24 stars past 30 days, and a 2.0-star penalty for any late order.
3. 97% of customers order once. Month-1 retention is 0.48%, so growth is bought through acquisition.
4. At-risk high-value one-time buyers (13,773 people) hold 27.5% of lifetime value: the obvious win-back audience.
5. Shipping within a state halves delivery time (7.9 vs 15.1 days) and cuts freight 43%, but 59% of sellers are in São Paulo.

Data: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0. Project repo: [sahilwalawalkar/EcommerceDataPlatforms](https://github.com/sahilwalawalkar/EcommerceDataPlatforms).
