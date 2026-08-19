import pandas as pd
from pathlib import Path


# --------------------------------------------------
# Project Paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DATA_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"


# --------------------------------------------------
# Load Raw Data
# --------------------------------------------------

def load_data():
    """Load all raw Olist CSV datasets."""

    datasets = {
        "customers": pd.read_csv(
            RAW_DATA_DIR / "olist_customers_dataset.csv"
        ),

        "geolocation": pd.read_csv(
            RAW_DATA_DIR / "olist_geolocation_dataset.csv"
        ),

        "order_items": pd.read_csv(
            RAW_DATA_DIR / "olist_order_items_dataset.csv"
        ),

        "payments": pd.read_csv(
            RAW_DATA_DIR / "olist_order_payments_dataset.csv"
        ),

        "reviews": pd.read_csv(
            RAW_DATA_DIR / "olist_order_reviews_dataset.csv"
        ),

        "orders": pd.read_csv(
            RAW_DATA_DIR / "olist_orders_dataset.csv"
        ),

        "products": pd.read_csv(
            RAW_DATA_DIR / "olist_products_dataset.csv"
        ),

        "sellers": pd.read_csv(
            RAW_DATA_DIR / "olist_sellers_dataset.csv"
        ),

        "category_translation": pd.read_csv(
            RAW_DATA_DIR / "product_category_name_translation.csv"
        )
    }

    return datasets


# --------------------------------------------------
# Transform / Clean Data
# --------------------------------------------------

def transform_data(datasets):
    """Clean and transform the raw Olist datasets."""

    cleaned = {
        name: df.copy()
        for name, df in datasets.items()
    }

    # --------------------------------------------------
    # 1. Geolocation
    # Remove exact duplicate rows
    # --------------------------------------------------

    before_rows = len(cleaned["geolocation"])

    cleaned["geolocation"] = (
        cleaned["geolocation"]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    after_rows = len(cleaned["geolocation"])

    print(
        f"Geolocation duplicates removed: "
        f"{before_rows - after_rows:,}"
    )


    # --------------------------------------------------
    # 2. Orders
    # Convert timestamp columns to datetime
    # --------------------------------------------------

    order_date_columns = [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date"
    ]

    for column in order_date_columns:
        cleaned["orders"][column] = pd.to_datetime(
            cleaned["orders"][column],
            errors="coerce"
        )


    # --------------------------------------------------
    # 3. Order Items
    # Convert shipping limit timestamp
    # --------------------------------------------------

    cleaned["order_items"]["shipping_limit_date"] = pd.to_datetime(
        cleaned["order_items"]["shipping_limit_date"],
        errors="coerce"
    )


    # --------------------------------------------------
    # 4. Reviews
    # Convert review dates and fill optional text fields
    # --------------------------------------------------

    review_date_columns = [
        "review_creation_date",
        "review_answer_timestamp"
    ]

    for column in review_date_columns:
        cleaned["reviews"][column] = pd.to_datetime(
            cleaned["reviews"][column],
            errors="coerce"
        )

    cleaned["reviews"]["review_comment_title"] = (
        cleaned["reviews"]["review_comment_title"]
        .fillna("")
    )

    cleaned["reviews"]["review_comment_message"] = (
        cleaned["reviews"]["review_comment_message"]
        .fillna("")
    )


    # --------------------------------------------------
    # 5. Products
    # Preserve products with unknown categories
    # --------------------------------------------------

    cleaned["products"]["product_category_name"] = (
        cleaned["products"]["product_category_name"]
        .fillna("unknown")
    )


    # --------------------------------------------------
    # 6. Payments
    # Basic validation
    # --------------------------------------------------

    cleaned["payments"] = cleaned["payments"][
        cleaned["payments"]["payment_value"] >= 0
    ].copy()


    # --------------------------------------------------
    # 7. Order Items
    # Basic validation for price and freight
    # --------------------------------------------------

    cleaned["order_items"] = cleaned["order_items"][
        (cleaned["order_items"]["price"] >= 0) &
        (cleaned["order_items"]["freight_value"] >= 0)
    ].copy()


    return cleaned


# --------------------------------------------------
# Save Processed Data
# --------------------------------------------------

def save_data(datasets):
    """Save cleaned datasets into data/processed."""

    PROCESSED_DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for name, df in datasets.items():

        output_path = (
            PROCESSED_DATA_DIR / f"{name}.csv"
        )

        df.to_csv(
            output_path,
            index=False
        )

        print(
            f"Saved {name:<22} "
            f"{len(df):>10,} rows"
        )


# --------------------------------------------------
# Data Quality Summary
# --------------------------------------------------

def print_quality_summary(datasets):
    """Print a simple quality summary after transformation."""

    print("\n" + "=" * 70)
    print("DATA QUALITY SUMMARY")
    print("=" * 70)

    for name, df in datasets.items():

        duplicate_count = df.duplicated().sum()
        missing_count = df.isnull().sum().sum()

        print(
            f"{name:<22} "
            f"Rows: {len(df):>10,} | "
            f"Duplicates: {duplicate_count:>8,} | "
            f"Missing: {missing_count:>8,}"
        )


# --------------------------------------------------
# Main ETL Execution
# --------------------------------------------------

if __name__ == "__main__":

    print("=" * 70)
    print("OLIST E-COMMERCE DATA TRANSFORMATION")
    print("=" * 70)

    print("\n1. Loading raw datasets...")

    datasets = load_data()

    print("Raw datasets loaded successfully.")

    print("\n2. Transforming datasets...")

    cleaned_datasets = transform_data(datasets)

    print("Transformations completed successfully.")

    print("\n3. Data quality check...")

    print_quality_summary(cleaned_datasets)

    print("\n4. Saving processed datasets...")

    save_data(cleaned_datasets)

    print("\n" + "=" * 70)
    print("ETL TRANSFORMATION COMPLETED SUCCESSFULLY")
    print("=" * 70)