"""Clean the raw data, print the 12 answers and rebuild the dashboard data.

Run from the repository root, with the dataset unzipped into data/raw:
    python src/rebuild.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "dashboard" / "data"
LAUNCH = pd.Timestamp("2026-09-28")

raw = pd.read_csv(RAW / "orders.csv")
stores = pd.read_csv(RAW / "stores.csv")
riders = pd.read_csv(RAW / "cost_rider_by_hour.csv")
groups = pd.read_csv(RAW / "experiment_assignment.csv").merge(pd.read_csv(RAW / "customers.csv"), on="customer_id")
costs = json.loads((RAW / "cost_sheet.json").read_text())
store_night_cost = costs["night_store_cost_per_store_per_night_inr"]

# 1. Timestamps: rows ending in Z are UTC, so add 5h30m. The rest are already IST.
is_utc = raw["created_at"].str.endswith("Z")
clock = pd.to_datetime(raw["created_at"].str.rstrip("Z").str.replace("T", " "), format="%Y-%m-%d %H:%M:%S")
raw["ist"] = clock + pd.to_timedelta(np.where(is_utc, 330, 0), unit="m")
# 2. City: 13 spellings become 4 by using the store's own city.
raw["city"] = raw["store_id"].map(stores.set_index("store_id")["city"])
# 3. Duplicates: keep one row per order. 4. Drop test orders.
unique = raw.drop_duplicates("order_id")
clean = unique[~unique["is_test"]]
# 5. Refunds are separate negative rows named <order_id>-R. Link each to its original order.
refunds = clean[clean["status"] == "REFUNDED"]
refund_gmv = pd.Series(-refunds["gmv"].values, index=refunds["order_id"].str.removesuffix("-R"))

d = clean[clean["status"] == "DELIVERED"].copy()
d["hour"], d["date"] = d["ist"].dt.hour, d["ist"].dt.normalize()
d["period"] = np.where(d["hour"] < 4, "night", "day")
d["refund_gmv"] = d["order_id"].map(refund_gmv).fillna(0)
d["on_time"] = d["delivered_minutes"] <= d["promised_minutes"]
d = d.merge(riders, on="hour").merge(groups[["customer_id", "experiment_group"]], on="customer_id")
d["net_revenue"] = costs["gross_margin_on_goods"] * (d["gmv"] - d["discount"]) + d["delivery_fee"]
at_night = d["period"] == "night"
d["store_cost"] = 0.0
d.loc[at_night, "store_cost"] = store_night_cost / d[at_night].groupby(["store_id", "date"])["order_id"].transform("size")
d["cm"] = d["net_revenue"] - d["rider_cost_per_order"] - costs["packaging_cost_per_order"] - d["store_cost"]

post = d[d["date"] >= LAUNCH]
night = post[post["period"] == "night"]
# The full fixed cost must be covered, even if some enabled store-night had no orders.
store_nights = int(stores["night_enabled"].sum()) * post["date"].nunique()
empty_nights = store_nights - night.groupby(["store_id", "date"]).ngroups
night_cm = night["cm"].sum() - empty_nights * store_night_cost
by = post.groupby("period")
per_user = night.groupby("customer_id").size().reindex(groups["customer_id"], fill_value=0)
frequency = per_user.groupby(groups["experiment_group"].values).mean()

print("Q1  delivered orders:", f"{len(d):,}")
city = post.groupby("city")
print("Q2  net GMV:", (city["gmv"].sum() - city["refund_gmv"].sum()).sort_values(ascending=False).round(2).to_dict())
print("Q3  night share %:", round(100 * len(night) / len(post), 2))
print("Q4  AOV:", by["gmv"].mean().round(2).to_dict())
print("Q5  on-time %:", (100 * by["on_time"].mean()).round(2).to_dict())
print("Q6  margin per order: day", round(by["cm"].mean()["day"], 2), "| night", round(night_cm / len(night), 2),
      f"| {store_nights} store-nights, {empty_nights} with no orders")
print("Q7  night margin per order by city:", night.groupby("city")["cm"].mean().round(2).sort_values().to_dict())
print("Q8  night repeat rate %:", round(100 * (night["customer_id"].value_counts() >= 2).mean(), 2))
print("Q9  refund rate %:", (100 * by["refund_gmv"].sum() / by["gmv"].sum()).round(2).to_dict())
print("Q10 duplicate rows removed:", f"{len(raw) - len(unique):,}")
print("Q11 raw UTC rows:", f"{is_utc.sum():,}")
print("Q12 night orders per user:", frequency.round(4).to_dict(),
      "| lift %:", round(100 * (frequency["free_delivery"] / frequency["control"] - 1), 2))

# Dashboard data: totals only, so no customer or single-customer history is published.
names = {"control": "Control", "free_delivery": "Free Delivery"}
band_edges = [0, 4, 12, 17, 22, 24]
d["group"] = d["experiment_group"].map(names)
d["band"] = pd.cut(d["hour"], band_edges, right=False, labels=False)
d["week"] = (d["date"] - pd.Timestamp("2026-08-03")).dt.days // 7 + 1
assert d.groupby("customer_id")["city"].nunique().max() == 1, "customers must belong to one city"

cells = (d.assign(store=d["store_id"], gmv_sq=d["gmv"] ** 2, rider_cost=d["rider_cost_per_order"])
         .groupby(["date", "hour", "city", "store", "group"])
         .agg(orders=("gmv", "size"), gmv=("gmv", "sum"), gmv_sq=("gmv_sq", "sum"), net_revenue=("net_revenue", "sum"),
              rider_cost=("rider_cost", "sum"), store_cost=("store_cost", "sum"), cm=("cm", "sum"),
              refund_gmv=("refund_gmv", "sum"), on_time=("on_time", "sum")).reset_index())


def repeat_counts(level):
    """Customers and repeat customers for every week range and hour-band choice."""
    keys = [level, "group"]
    counts = d.groupby([*keys, "customer_id", "band", "week"]).size().unstack(["band", "week"], fill_value=0)
    counts = counts.reindex(columns=pd.MultiIndex.from_product([range(5), range(1, 17)]), fill_value=0)
    cube = counts.to_numpy(dtype="int32").reshape(len(counts), 5, 16)
    running = np.concatenate([np.zeros((len(counts), 5, 1), dtype="int32"), cube.cumsum(axis=2)], axis=2)
    labels = counts.index.droplevel("customer_id")
    codes, places = pd.factorize(labels)
    rows = []
    for mask in range(1, 32):
        chosen = running[:, [b for b in range(5) if mask >> b & 1], :].sum(axis=1)
        for first in range(1, 17):
            for last in range(first, 17):
                n = chosen[:, last] - chosen[:, first - 1]
                rows.append(pd.DataFrame({
                    "place": [x[0] for x in places], "group": [x[1] for x in places], "bands": mask, "first": first, "last": last,
                    "customers": np.bincount(codes, n >= 1, len(places)).astype(int),
                    "repeaters": np.bincount(codes, n >= 2, len(places)).astype(int)}))
    return pd.concat(rows)


repeats = pd.concat([repeat_counts("city"), repeat_counts("store_id")])
repeats = repeats[repeats["customers"] > 0]

trial = d[d["band"].eq(0)].assign(before_store=lambda x: x["cm"] + x["store_cost"])
sums = []
for first in range(9, 17):
    for last in range(first, 17):
        users = (trial[trial["week"].between(first, last)].groupby(["city", "group", "customer_id"])
                 .agg(orders=("gmv", "size"), cm=("cm", "sum"), before_store=("before_store", "sum")).assign(converted=1.0))
        for metric in users:
            x = users[metric].groupby(["city", "group"]).agg(total="sum", squares=lambda v: (v ** 2).sum()).reset_index()
            sums.append(x.assign(metric=metric, first=first, last=last))
experiment = pd.concat(sums)

OUT.mkdir(parents=True, exist_ok=True)
cells.to_parquet(OUT / "orders_by_hour.parquet", index=False, compression="zstd")
repeats.astype({"place": "category", "group": "category"}).to_parquet(OUT / "repeat_customers.parquet", index=False, compression="zstd")
experiment.to_parquet(OUT / "experiment_sums.parquet", index=False, compression="zstd")
(groups.assign(group=groups["experiment_group"].map(names)).groupby(["group", "city"]).size()
 .rename("assigned").reset_index().to_csv(OUT / "assigned.csv", index=False))
print("Dashboard data written to", OUT.relative_to(ROOT))
