"""Build Power BI-ready star-schema tables from the raw Olist CSVs.

Usage: python build_model.py <raw_dir> <out_dir>
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAW = Path(sys.argv[1])
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


def rd(name, **kw):
    return pd.read_csv(RAW / f"{name}.csv", **kw)


orders = rd("olist_orders_dataset")
items = rd("olist_order_items_dataset")
pays = rd("olist_order_payments_dataset")
revs = rd("olist_order_reviews_dataset")
custs = rd("olist_customers_dataset", dtype={"customer_zip_code_prefix": str})
prods = rd("olist_products_dataset")
sellers = rd("olist_sellers_dataset", dtype={"seller_zip_code_prefix": str})
trans = rd("product_category_name_translation")
geo = rd("olist_geolocation_dataset", dtype={"geolocation_zip_code_prefix": str})

for c in ["order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
          "order_delivered_customer_date", "order_estimated_delivery_date"]:
    orders[c] = pd.to_datetime(orders[c], errors="coerce")
items["shipping_limit_date"] = pd.to_datetime(items["shipping_limit_date"], errors="coerce")
revs["review_creation_date"] = pd.to_datetime(revs["review_creation_date"], errors="coerce")
revs["review_answer_timestamp"] = pd.to_datetime(revs["review_answer_timestamp"], errors="coerce")

# ---------------------------------------------------------------- reference data
STATES = {
    "AC": ("Acre", "North"), "AL": ("Alagoas", "Northeast"), "AM": ("Amazonas", "North"),
    "AP": ("Amapá", "North"), "BA": ("Bahia", "Northeast"), "CE": ("Ceará", "Northeast"),
    "DF": ("Distrito Federal", "Center-West"), "ES": ("Espírito Santo", "Southeast"),
    "GO": ("Goiás", "Center-West"), "MA": ("Maranhão", "Northeast"),
    "MG": ("Minas Gerais", "Southeast"), "MS": ("Mato Grosso do Sul", "Center-West"),
    "MT": ("Mato Grosso", "Center-West"), "PA": ("Pará", "North"), "PB": ("Paraíba", "Northeast"),
    "PE": ("Pernambuco", "Northeast"), "PI": ("Piauí", "Northeast"), "PR": ("Paraná", "South"),
    "RJ": ("Rio de Janeiro", "Southeast"), "RN": ("Rio Grande do Norte", "Northeast"),
    "RO": ("Rondônia", "North"), "RR": ("Roraima", "North"), "RS": ("Rio Grande do Sul", "South"),
    "SC": ("Santa Catarina", "South"), "SE": ("Sergipe", "Northeast"), "SP": ("São Paulo", "Southeast"),
    "TO": ("Tocantins", "North"),
}

CATEGORY_GROUP = {
    "Home & Furniture": ["bed_bath_table", "furniture_decor", "housewares", "furniture_living_room",
                         "furniture_bedroom", "furniture_mattress_and_upholstery", "office_furniture",
                         "kitchen_dining_laundry_garden_furniture", "home_confort", "home_comfort_2",
                         "la_cuisine", "christmas_supplies", "flowers", "party_supplies"],
    "Health & Beauty": ["health_beauty", "perfumery", "diapers_and_hygiene"],
    "Electronics & Tech": ["computers_accessories", "computers", "telephony", "fixed_telephony",
                           "electronics", "audio", "consoles_games", "tablets_printing_image",
                           "cine_photo", "pc_gamer"],
    "Appliances": ["home_appliances", "home_appliances_2", "small_appliances",
                   "small_appliances_home_oven_and_coffee", "air_conditioning",
                   "portable_kitchen_and_food_preparers"],
    "Sports & Leisure": ["sports_leisure", "fashion_sport", "luggage_accessories"],
    "Gifts, Toys & Baby": ["watches_gifts", "toys", "baby", "cool_stuff"],
    "Fashion": ["fashion_bags_accessories", "fashion_shoes", "fashion_male_clothing",
                "fashio_female_clothing", "fashion_underwear_beach", "fashion_childrens_clothes"],
    "Tools, Garden & Construction": ["garden_tools", "construction_tools_construction",
                                     "construction_tools_lights", "construction_tools_safety",
                                     "costruction_tools_garden", "costruction_tools_tools",
                                     "home_construction", "signaling_and_security",
                                     "security_and_services"],
    "Auto": ["auto"],
    "Pets": ["pet_shop"],
    "Food & Drink": ["food", "drinks", "food_drink"],
    "Books, Media & Stationery": ["books_general_interest", "books_imported", "books_technical",
                                  "cds_dvds_musicals", "dvds_blu_ray", "music", "musical_instruments",
                                  "stationery", "art", "arts_and_craftmanship"],
    "Business & Industry": ["agro_industry_and_commerce", "industry_commerce_and_business", "market_place"],
}
CAT2GROUP = {c: g for g, cs in CATEGORY_GROUP.items() for c in cs}


def pretty(s):
    fixes = {"fashio_female_clothing": "fashion_female_clothing", "home_confort": "home_comfort",
             "costruction_tools_garden": "construction_tools_garden",
             "costruction_tools_tools": "construction_tools_tools"}
    s = fixes.get(s, s)
    return s.replace("_", " ").capitalize()


# ---------------------------------------------------------------- order-level facts
o = orders.merge(custs, on="customer_id", how="left")
o["purchase_date"] = o["order_purchase_timestamp"].dt.normalize()

it = items.groupby("order_id").agg(item_count=("order_item_id", "count"),
                                    product_value=("price", "sum"),
                                    freight_value=("freight_value", "sum"),
                                    seller_count=("seller_id", "nunique"),
                                    shipping_limit=("shipping_limit_date", "max")).reset_index()
o = o.merge(it, on="order_id", how="left")
o[["item_count", "product_value", "freight_value", "seller_count"]] = \
    o[["item_count", "product_value", "freight_value", "seller_count"]].fillna(0)
o["order_value"] = o["product_value"] + o["freight_value"]

pagg = pays.groupby("order_id").agg(payment_value=("payment_value", "sum"),
                                    installments=("payment_installments", "max")).reset_index()
ptype = (pays.sort_values(["order_id", "payment_value"], ascending=[True, False])
         .drop_duplicates("order_id")[["order_id", "payment_type"]]
         .rename(columns={"payment_type": "primary_payment_type"}))
o = o.merge(pagg, on="order_id", how="left").merge(ptype, on="order_id", how="left")

# reviews: one score per order = latest review answered
rv = (revs.sort_values("review_answer_timestamp")
      .groupby("order_id").agg(review_score=("review_score", "last"),
                               review_count=("review_id", "count"),
                               has_comment=("review_comment_message", lambda s: s.notna().any()))
      .reset_index())
o = o.merge(rv, on="order_id", how="left")

o["is_delivered"] = (o["order_status"] == "delivered") & o["order_delivered_customer_date"].notna()
o["is_canceled"] = o["order_status"].isin(["canceled", "unavailable"])
o["delivery_days"] = np.where(o["is_delivered"],
                              (o["order_delivered_customer_date"] - o["order_purchase_timestamp"])
                              .dt.total_seconds() / 86400, np.nan)
o["delivery_variance_days"] = np.where(o["is_delivered"],
                                       (o["order_delivered_customer_date"] - o["order_estimated_delivery_date"])
                                       .dt.total_seconds() / 86400, np.nan)
o["is_on_time"] = o["is_delivered"] & (o["order_delivered_customer_date"].dt.normalize()
                                       <= o["order_estimated_delivery_date"].dt.normalize())
o["is_late"] = o["is_delivered"] & ~o["is_on_time"]
o["approval_hours"] = (o["order_approved_at"] - o["order_purchase_timestamp"]).dt.total_seconds() / 3600
o["seller_to_carrier_days"] = (o["order_delivered_carrier_date"] - o["order_approved_at"]).dt.total_seconds() / 86400
o["carrier_to_customer_days"] = np.where(o["is_delivered"],
    (o["order_delivered_customer_date"] - o["order_delivered_carrier_date"]).dt.total_seconds() / 86400, np.nan)
o["seller_shipped_late"] = o["order_delivered_carrier_date"] > o["shipping_limit"]
# Olist data error: ~1.4K orders show a carrier pickup before approval (or delivery before pickup).
# Negative leg durations are blanked so they don't drag the averages down.
o.loc[o["seller_to_carrier_days"] < 0, "seller_to_carrier_days"] = np.nan
o.loc[o["carrier_to_customer_days"] < 0, "carrier_to_customer_days"] = np.nan


def bucket(d):
    if pd.isna(d):
        return None
    if d <= 7: return "0-7 days"
    if d <= 14: return "8-14 days"
    if d <= 21: return "15-21 days"
    if d <= 30: return "22-30 days"
    return "30+ days"


o["delivery_bucket"] = o["delivery_days"].apply(bucket)
o["delivery_bucket_sort"] = o["delivery_bucket"].map(
    {"0-7 days": 1, "8-14 days": 2, "15-21 days": 3, "22-30 days": 4, "30+ days": 5})

# customer order sequence (non-canceled orders)
o = o.sort_values("order_purchase_timestamp")
valid = ~o["is_canceled"]
o.loc[valid, "customer_order_seq"] = o[valid].groupby("customer_unique_id").cumcount() + 1
o["customer_order_type"] = np.where(o["customer_order_seq"] == 1, "New",
                                    np.where(o["customer_order_seq"] > 1, "Repeat", "Canceled"))

fact_orders = o[["order_id", "customer_unique_id", "customer_state", "purchase_date",
                 "order_purchase_timestamp", "order_approved_at", "order_delivered_carrier_date",
                 "order_delivered_customer_date", "order_estimated_delivery_date", "order_status",
                 "item_count", "seller_count", "product_value", "freight_value", "order_value",
                 "payment_value", "installments", "primary_payment_type", "review_score",
                 "review_count", "has_comment", "is_delivered", "is_canceled", "is_on_time", "is_late",
                 "delivery_days", "delivery_variance_days", "delivery_bucket", "delivery_bucket_sort",
                 "approval_hours", "seller_to_carrier_days", "carrier_to_customer_days",
                 "seller_shipped_late", "customer_order_seq", "customer_order_type"]].copy()
fact_orders = fact_orders.rename(columns={"customer_unique_id": "customer_key"})

# ---------------------------------------------------------------- item-level fact
fi = items.merge(o[["order_id", "customer_unique_id", "customer_state", "purchase_date", "order_status",
                    "is_delivered", "order_delivered_carrier_date", "review_score", "is_late", "delivery_days"]],
                 on="order_id", how="left")
fi = fi.merge(sellers[["seller_id", "seller_state"]], on="seller_id", how="left")
fi["is_same_state"] = fi["seller_state"] == fi["customer_state"]
fi["ship_route"] = np.where(fi["is_same_state"], "Same state", "Cross state")
fi["item_value"] = fi["price"] + fi["freight_value"]
fi["seller_shipped_late"] = fi["order_delivered_carrier_date"] > fi["shipping_limit_date"]
fact_items = fi[["order_id", "order_item_id", "product_id", "seller_id", "customer_unique_id",
                 "purchase_date", "order_status", "is_delivered", "price", "freight_value",
                 "item_value", "shipping_limit_date", "seller_shipped_late", "review_score", "is_late",
                 "delivery_days", "customer_state", "seller_state", "is_same_state", "ship_route"]] \
    .rename(columns={"customer_unique_id": "customer_key", "review_score": "order_review_score",
                     "is_late": "order_delivered_late"})

# ---------------------------------------------------------------- payments + reviews facts
fp = pays.merge(o[["order_id", "purchase_date", "order_status"]], on="order_id", how="left")
fp["payment_type"] = fp["payment_type"].replace({"credit_card": "Credit card", "boleto": "Boleto",
                                                 "voucher": "Voucher", "debit_card": "Debit card",
                                                 "not_defined": "Not defined"})
fp["installment_band"] = pd.cut(fp["payment_installments"], [-1, 1, 3, 6, 10, 100],
                                labels=["1x", "2-3x", "4-6x", "7-10x", "11x+"]).astype(str)
fp["installment_band_sort"] = fp["installment_band"].map({"1x": 1, "2-3x": 2, "4-6x": 3, "7-10x": 4, "11x+": 5})
fact_payments = fp[["order_id", "payment_sequential", "payment_type", "payment_installments", "installment_band",
                    "installment_band_sort", "payment_value", "purchase_date", "order_status"]]
fact_orders["primary_payment_type"] = fact_orders["primary_payment_type"].replace(
    {"credit_card": "Credit card", "boleto": "Boleto", "voucher": "Voucher", "debit_card": "Debit card",
     "not_defined": "Not defined"})

fr = revs.merge(o[["order_id", "purchase_date", "delivery_days", "is_late"]], on="order_id", how="left")
fr["has_comment"] = fr["review_comment_message"].notna()
fr["sentiment"] = pd.cut(fr["review_score"], [0, 2, 3, 5], labels=["Negative (1-2)", "Neutral (3)",
                                                                    "Positive (4-5)"]).astype(str)
fact_reviews = fr[["review_id", "order_id", "review_score", "sentiment", "has_comment",
                   "review_creation_date", "review_answer_timestamp", "purchase_date", "is_late"]] \
    .rename(columns={"is_late": "order_delivered_late"})

# ---------------------------------------------------------------- dim product
dp = prods.merge(trans, on="product_category_name", how="left")
dp["category_raw"] = dp["product_category_name_english"].fillna(dp["product_category_name"])
dp["category_raw"] = dp["category_raw"].replace({"portateis_cozinha_e_preparadores_de_alimentos":
                                                 "portable_kitchen_and_food_preparers"})
dp["category_raw"] = dp["category_raw"].fillna("unknown")
dp["category"] = dp["category_raw"].apply(lambda s: "Unknown" if s == "unknown" else pretty(s))
dp["category_group"] = dp["category_raw"].map(CAT2GROUP).fillna("Unknown")
dim_product = dp[["product_id", "category", "category_group", "product_photos_qty", "product_weight_g",
                  "product_length_cm", "product_height_cm", "product_width_cm"]].rename(
    columns={"product_photos_qty": "photos_qty", "product_weight_g": "weight_g",
             "product_length_cm": "length_cm", "product_height_cm": "height_cm", "product_width_cm": "width_cm"})
dim_product["weight_band"] = pd.cut(dim_product["weight_g"], [-1, 500, 2000, 10000, 1e9],
                                    labels=["< 0.5 kg", "0.5-2 kg", "2-10 kg", "10+ kg"]).astype(object).fillna("Unknown")
dim_product["weight_band_sort"] = dim_product["weight_band"].map({"< 0.5 kg": 1, "0.5-2 kg": 2, "2-10 kg": 3, "10+ kg": 4, "Unknown": 5})

# ---------------------------------------------------------------- dim state (with centroids)
g = geo[(geo.geolocation_lat.between(-34, 6)) & (geo.geolocation_lng.between(-74, -34))]
cent = g.groupby("geolocation_state")[["geolocation_lat", "geolocation_lng"]].median()
dim_state = pd.DataFrame([{"state_code": k, "state_name": v[0], "region": v[1],
                           "map_location": f"{v[0]}, Brazil",
                           "latitude": round(cent.loc[k, "geolocation_lat"], 4),
                           "longitude": round(cent.loc[k, "geolocation_lng"], 4)} for k, v in STATES.items()])

# ---------------------------------------------------------------- dim seller + scorecard
s = fact_items.groupby("seller_id").agg(
    orders=("order_id", "nunique"), items=("order_item_id", "count"),
    gmv_all=("item_value", "sum")).reset_index()
sd = fact_items[fact_items.is_delivered].groupby("seller_id").agg(
    delivered_gmv=("item_value", "sum"), delivered_orders=("order_id", "nunique")).reset_index()
# seller-level review: one score per (seller, order)
so = fact_items.drop_duplicates(["seller_id", "order_id"])
sr = so.groupby("seller_id").agg(avg_review=("order_review_score", "mean"),
                                 late_delivery_rate=("order_delivered_late", "mean")).reset_index()
shipped = so[so.order_status.isin(["shipped", "delivered"])]
ssl = shipped.groupby("seller_id")["seller_shipped_late"].mean().rename("late_ship_rate").reset_index()
scan = so.assign(c=so.order_status.isin(["canceled", "unavailable"])).groupby("seller_id")["c"].mean() \
    .rename("cancel_rate").reset_index()
first = so.groupby("seller_id")["purchase_date"].min().rename("first_sale_date").reset_index()
sc = (sellers.merge(s, on="seller_id", how="left").merge(sd, on="seller_id", how="left")
      .merge(sr, on="seller_id", how="left").merge(ssl, on="seller_id", how="left")
      .merge(scan, on="seller_id", how="left").merge(first, on="seller_id", how="left"))
sc["delivered_gmv"] = sc["delivered_gmv"].fillna(0)


def tier(r):
    if pd.isna(r.orders) or r.orders < 10:
        return "Too few orders (<10)"
    risk = (r.avg_review < 3.5) or (r.late_ship_rate > 0.20) or (r.cancel_rate > 0.05)
    if risk:
        return "At risk"
    if r.avg_review >= 4.3 and r.late_ship_rate <= 0.05:
        return "Top performer"
    return "Solid"


sc["seller_tier"] = sc.apply(tier, axis=1)
sc["seller_tier_sort"] = sc["seller_tier"].map({"Top performer": 1, "Solid": 2, "At risk": 3,
                                               "Too few orders (<10)": 4})
sc["gmv_rank"] = sc["delivered_gmv"].rank(ascending=False, method="min").astype(int)
sc["seller_label"] = "Seller " + sc["seller_id"].str[:8]
assert sc["seller_label"].is_unique
dim_seller = sc[["seller_id", "seller_label", "seller_city", "seller_state", "seller_zip_code_prefix",
                 "first_sale_date", "seller_tier", "seller_tier_sort", "gmv_rank"]].copy()
dim_seller["seller_city"] = dim_seller["seller_city"].str.title()

# ---------------------------------------------------------------- dim customer + RFM
c_last = (o.sort_values("order_purchase_timestamp")
          .groupby("customer_unique_id").agg(customer_city=("customer_city", "last"),
                                             customer_state=("customer_state", "last"),
                                             customer_zip=("customer_zip_code_prefix", "last"))
          .reset_index())
dlv = o[o.is_delivered]
ref_date = o["order_purchase_timestamp"].max().normalize() + pd.Timedelta(days=1)
rfm = dlv.groupby("customer_unique_id").agg(
    last_purchase=("order_purchase_timestamp", "max"), first_purchase=("order_purchase_timestamp", "min"),
    frequency=("order_id", "nunique"), monetary=("order_value", "sum")).reset_index()
rfm["recency_days"] = (ref_date - rfm["last_purchase"]).dt.days
rfm["R"] = pd.qcut(rfm["recency_days"].rank(method="first"), 5, labels=[5, 4, 3, 2, 1]).astype(int)
rfm["M"] = pd.qcut(rfm["monetary"].rank(method="first"), 5, labels=[1, 2, 3, 4, 5]).astype(int)
rfm["F"] = np.select([rfm.frequency >= 3, rfm.frequency == 2], [5, 3], 1)


def segment(r):
    if r.frequency >= 2 and r.R >= 4:
        return "Champions"
    if r.frequency >= 2:
        return "Loyal (lapsing)"
    if r.R >= 4 and r.M >= 4:
        return "New high-value"
    if r.R >= 4:
        return "New low-value"
    if r.R == 3:
        return "Cooling"
    if r.M >= 4:
        return "At risk high-value"
    return "Hibernating"


rfm["rfm_segment"] = rfm.apply(segment, axis=1)
seg_sort = {"Champions": 1, "Loyal (lapsing)": 2, "New high-value": 3, "New low-value": 4,
            "Cooling": 5, "At risk high-value": 6, "Hibernating": 7}
rfm["rfm_segment_sort"] = rfm["rfm_segment"].map(seg_sort)
rfm["rfm_score"] = rfm["R"].astype(str) + rfm["F"].astype(str) + rfm["M"].astype(str)

first_any = o[~o.is_canceled].groupby("customer_unique_id")["purchase_date"].min().rename("first_order_date")
n_any = o[~o.is_canceled].groupby("customer_unique_id")["order_id"].nunique().rename("lifetime_orders")
dc = (c_last.merge(first_any, on="customer_unique_id", how="left")
      .merge(n_any, on="customer_unique_id", how="left")
      .merge(rfm[["customer_unique_id", "recency_days", "frequency", "monetary", "R", "F", "M",
                  "rfm_score", "rfm_segment", "rfm_segment_sort"]], on="customer_unique_id", how="left"))
dc["cohort_month"] = dc["first_order_date"].dt.to_period("M").dt.to_timestamp()
dc["lifetime_orders"] = dc["lifetime_orders"].fillna(0).astype(int)
dc["customer_type"] = np.where(dc["lifetime_orders"] >= 2, "Repeat customer",
                               np.where(dc["lifetime_orders"] == 1, "One-time customer", "No valid order"))
dc["rfm_segment"] = dc["rfm_segment"].fillna("No delivered order")
dc["rfm_segment_sort"] = dc["rfm_segment_sort"].fillna(8).astype(int)
dc["customer_city"] = dc["customer_city"].str.title()
dim_customer = dc.rename(columns={"customer_unique_id": "customer_key", "monetary": "delivered_value",
                                  "frequency": "delivered_orders"})

# ---------------------------------------------------------------- cohort retention
ov = o[~o.is_canceled][["customer_unique_id", "purchase_date"]].copy()
ov = ov.merge(dc[["customer_unique_id", "cohort_month"]] if "customer_unique_id" in dc else
              dim_customer[["customer_key", "cohort_month"]].rename(columns={"customer_key": "customer_unique_id"}),
              on="customer_unique_id")
ov["order_month"] = ov["purchase_date"].dt.to_period("M").dt.to_timestamp()
ov["months_since_first"] = ((ov.order_month.dt.year - ov.cohort_month.dt.year) * 12
                            + (ov.order_month.dt.month - ov.cohort_month.dt.month))
coh = ov.groupby(["cohort_month", "months_since_first"])["customer_unique_id"].nunique() \
    .rename("active_customers").reset_index()
size = coh[coh.months_since_first == 0][["cohort_month", "active_customers"]].rename(
    columns={"active_customers": "cohort_size"})
coh = coh.merge(size, on="cohort_month")
coh["retention_rate"] = coh["active_customers"] / coh["cohort_size"]
coh = coh[coh.months_since_first <= 12]
cohort_retention = coh

# ---------------------------------------------------------------- dim date
dates = pd.date_range("2016-09-01", "2018-10-31", freq="D")
dd = pd.DataFrame({"date": dates})
dd["year"] = dd.date.dt.year
dd["quarter"] = "Q" + dd.date.dt.quarter.astype(str)
dd["year_quarter"] = dd["year"].astype(str) + " " + dd["quarter"]
dd["month_num"] = dd.date.dt.month
dd["month_name"] = dd.date.dt.strftime("%b")
dd["year_month"] = dd.date.dt.strftime("%Y-%m")
dd["year_month_sort"] = dd["year"] * 100 + dd["month_num"]
dd["month_start"] = dd.date.dt.to_period("M").dt.to_timestamp()
dd["weekday_num"] = dd.date.dt.weekday + 1
dd["weekday_name"] = dd.date.dt.strftime("%a")
dd["is_weekend"] = dd.weekday_num >= 6
# Complete-month window: Jan 2017 - Aug 2018 (2016 and Sep-Oct 2018 are sparse in the source)
dd["in_analysis_window"] = (dd.date >= "2017-01-01") & (dd.date <= "2018-08-31")
dim_date = dd

# ---------------------------------------------------------------- write
tables = {
    "FactOrders": fact_orders, "FactOrderItems": fact_items, "FactPayments": fact_payments,
    "FactReviews": fact_reviews, "DimCustomer": dim_customer, "DimProduct": dim_product,
    "DimSeller": dim_seller, "DimState": dim_state, "DimDate": dim_date,
    "CohortRetention": cohort_retention,
}
for name, df in tables.items():
    df = df.copy()
    for col in df.columns:
        if pd.api.types.is_datetime64_any_dtype(df[col]):
            if (df[col].dropna().dt.normalize() == df[col].dropna()).all():
                df[col] = df[col].dt.strftime("%Y-%m-%d")
            else:
                df[col] = df[col].dt.strftime("%Y-%m-%d %H:%M:%S")
        elif pd.api.types.is_float_dtype(df[col]):
            df[col] = df[col].round(4)
    df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8")
    print(f"{name:16s} {len(df):>8,} rows  {df.shape[1]} cols")
