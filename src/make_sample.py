from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_parquet(ROOT / "data" / "processed" / "sales_clean.parquet")

OUT = ROOT / "data_sample"
OUT.mkdir(exist_ok=True)

sample = df.sample(n=1000, random_state=42).sort_values("timestamp")
sample.to_csv(OUT / "sales_sample.csv", index=False)

print("Строк в выборке:", len(sample))
print("Сохранено:", OUT / "sales_sample.csv")
