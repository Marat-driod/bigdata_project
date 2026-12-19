from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
df = pd.read_parquet(ROOT / "data" / "processed" / "sales_clean.parquet")
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)
sns.set_theme(style="whitegrid")
df["timestamp"] = pd.to_datetime(df["timestamp"])

# 1. Выручка по месяцам (без неполных месяцев)
m = df[(df.year_month >= "2017-01") & (df.year_month <= "2018-08")]
monthly = m.groupby("year_month")["revenue"].sum() / 1e3
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(monthly.index, monthly.values, marker="o")
ax.set_title("Выручка по месяцам, тыс. реалов (доставленные заказы)")
ax.tick_params(axis="x", rotation=90)
fig.tight_layout(); fig.savefig(OUT / "1_revenue_by_month.png", dpi=150); plt.close(fig)

# 2. Топ-10 категорий по выручке
cat = df.groupby("category")["revenue"].sum().sort_values(ascending=False)
top10 = (cat.head(10) / 1e3).sort_values()
fig, ax = plt.subplots(figsize=(9, 5))
ax.barh(top10.index, top10.values)
ax.set_title("Топ-10 категорий по выручке, тыс. реалов")
fig.tight_layout(); fig.savefig(OUT / "2_top_categories.png", dpi=150); plt.close(fig)

# 3. Заказы по дням и пиковые дни
orders = df.drop_duplicates("order_id").copy()
d = orders.groupby(pd.to_datetime(orders["order_date"])).size()
d = d[(d.index >= "2017-01-01") & (d.index < "2018-08-30")]
mean30 = d.rolling(30, min_periods=14).mean().shift(1)
std30 = d.rolling(30, min_periods=14).std().shift(1)
peak = d[d > mean30 + 2 * std30]
fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(d.index, d.values, lw=1)
ax.scatter(peak.index, peak.values, color="red", s=18, label="пиковые дни")
ax.annotate("24.11.2017", (d.idxmax(), d.max()), xytext=(10, -5), textcoords="offset points")
ax.set_title("Заказы по дням и пиковые дни"); ax.legend()
fig.tight_layout(); fig.savefig(OUT / "3_daily_orders_peaks.png", dpi=150); plt.close(fig)

# 4. Нагрузка: час x день недели
orders["hour"] = orders["timestamp"].dt.hour
orders["weekday"] = orders["timestamp"].dt.dayofweek
heat = orders.pivot_table(index="weekday", columns="hour", values="order_id", aggfunc="count")
heat.index = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
fig, ax = plt.subplots(figsize=(10, 4))
sns.heatmap(heat, cmap="YlOrRd", ax=ax)
ax.set_title("Число заказов: день недели и час")
fig.tight_layout(); fig.savefig(OUT / "4_heatmap_hour_weekday.png", dpi=150); plt.close(fig)

# 5. Цены по топ-8 категориям
top8 = list(cat.head(8).index)
fig, ax = plt.subplots(figsize=(10, 5))
sns.boxplot(data=df[df.category.isin(top8)], x="category", y="unit_price", order=top8, showfliers=False, ax=ax)
ax.set_title("Распределение цен в топ-8 категориях")
ax.tick_params(axis="x", rotation=45)
fig.tight_layout(); fig.savefig(OUT / "5_price_by_category.png", dpi=150); plt.close(fig)

# Числа для рекомендаций
print("Доля топ-5 категорий в выручке, %:", round(cat.head(5).sum() / cat.sum() * 100, 1))
mm = df.groupby("year_month")["revenue"].sum()
print("Рост ноя-2017 к окт-2017, %:", round((mm["2017-11"] / mm["2017-10"] - 1) * 100, 1))
print("Пиковый час:", int(heat.sum().idxmax()), "| пиковый день недели:", heat.sum(axis=1).idxmax())
print("Пиковых дней:", len(peak))
print("Графики сохранены в", OUT)
