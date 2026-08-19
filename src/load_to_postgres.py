import os
import pandas as pd

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from pathlib import Path


# --------------------------------------------------
# Load environment variables
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# Project paths
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DATA_DIR = BASE_DIR / "data" / "processed"


# --------------------------------------------------
# Database credentials
# --------------------------------------------------

DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")


# --------------------------------------------------
# Create PostgreSQL connection
# --------------------------------------------------

DATABASE_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=int(DB_PORT),
    database=DB_NAME
)

engine = create_engine(DATABASE_URL)


# --------------------------------------------------
# Tables to load
# --------------------------------------------------

tables = [
    "customers",
    "geolocation",
    "order_items",
    "payments",
    "reviews",
    "orders",
    "products",
    "sellers",
    "category_translation"
]


# --------------------------------------------------
# Load all processed CSVs to PostgreSQL
# --------------------------------------------------

print("=" * 70)
print("LOADING PROCESSED DATA INTO POSTGRESQL")
print("=" * 70)

for table_name in tables:

    csv_path = (
        PROCESSED_DATA_DIR / f"{table_name}.csv"
    )

    print(f"\nLoading {table_name}...")

    df = pd.read_csv(csv_path)

    print(
        f"Rows: {len(df):,} | "
        f"Columns: {df.shape[1]}"
    )

    df.to_sql(
        name=table_name,
        con=engine,
        if_exists="replace",
        index=False,
        chunksize=5000,
        method="multi"
    )

    print(
        f"{table_name} loaded successfully."
    )


print("\n" + "=" * 70)
print("ALL TABLES LOADED SUCCESSFULLY")
print("=" * 70)