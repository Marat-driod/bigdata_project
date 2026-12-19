import os, sys, json
from pathlib import Path
os.environ["PYSPARK_PYTHON"] = sys.executable
os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
from pyspark.sql import SparkSession, functions as F

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "sales_clean.parquet"
REPORT = ROOT / "outputs" / "quality_report.json"

spark = (SparkSession.builder.master("local[*]").appName("olist_etl")
         .config("spark.driver.memory", "4g")
         .config("spark.python.unix.domain.socket.enabled", "false")
         .config("spark.sql.session.timeZone", "UTC").getOrCreate())
spark.sparkContext.setLogLevel("ERROR")

def read(name):
    return spark.read.csv((RAW / name).as_posix(), header=True, inferSchema=True)

# EXTRACT
orders = read("olist_orders_dataset.csv")
items = read("olist_order_items_dataset.csv")
products = read("olist_products_dataset.csv")
trans = read("product_category_name_translation.csv")

sales = (items.join(orders, "order_id")
         .join(products, "product_id", "left")
         .join(trans, "product_category_name", "left")
         .select("order_id", "order_item_id",
                 F.col("order_purchase_timestamp").alias("timestamp"),
                 F.coalesce("product_category_name_english", F.lit("unknown")).alias("category"),
                 F.lit(1).alias("quantity"),
                 F.col("price").alias("unit_price"),
                 "order_status"))

# TRANSFORM + проверки качества
report = {"rows_raw": sales.count()}
step = sales.dropna(subset=["order_id", "timestamp", "unit_price"])
report["after_drop_nulls"] = step.count()
step = step.dropDuplicates(["order_id", "order_item_id"])
report["after_drop_duplicates"] = step.count()
step = step.filter(F.col("unit_price") > 0)
report["after_price_positive"] = step.count()
step = step.filter(F.col("order_status") == "delivered")
report["after_only_delivered"] = step.count()

clean = (step.withColumn("revenue", F.col("quantity") * F.col("unit_price"))
         .withColumn("order_date", F.to_date("timestamp"))
         .withColumn("year_month", F.date_format("timestamp", "yyyy-MM")))

nulls = clean.select([F.sum(F.col(c).isNull().cast("int")).alias(c) for c in clean.columns]).first().asDict()
report["nulls_in_clean"] = nulls
assert report["after_only_delivered"] > 0, "Пустой результат"
assert sum(nulls.values()) == 0, "В чистой таблице остались пропуски"

# LOAD
os.makedirs(OUT.parent, exist_ok=True)
os.makedirs(REPORT.parent, exist_ok=True)
clean.toPandas().to_parquet(OUT, index=False)
REPORT.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
print(json.dumps(report, indent=2, ensure_ascii=False))
print("Готово:", OUT)
spark.stop()
