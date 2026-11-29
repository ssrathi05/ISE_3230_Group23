from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"

FIGURES.mkdir(exist_ok=True)

# Load results
shipments = pd.read_csv(RESULTS / "shipments.csv")
costs = pd.read_csv(RESULTS / "cost_breakdown.csv")
demand = pd.read_csv(RESULTS / "demand_sensitivity.csv")
storage = pd.read_csv(RESULTS / "storage_sensitivity.csv")
service = pd.read_csv(RESULTS / "service_sensitivity.csv")
shelf = pd.read_csv(RESULTS / "shelf_sensitivity.csv")


# Figure 1: Operating cost breakdown
costs = costs[costs["cost_category"] != "Total"]

plt.figure(figsize=(8, 5))
plt.bar(costs["cost_category"], costs["cost"])
plt.title("Optimal Operating Cost Breakdown")
plt.xlabel("Cost Category")
plt.ylabel("Cost ($)")
plt.xticks(rotation=20)
plt.tight_layout()
plt.savefig(FIGURES / "cost_breakdown.png", dpi=300)
plt.close()


# Figure 2: Daily shipments by store
daily = shipments.pivot_table(
    index="day",
    columns="store",
    values="quantity",
    aggfunc="sum",
    fill_value=0
).reindex(range(1, 8), fill_value=0)

daily.plot(kind="bar", stacked=True, figsize=(8, 5))
plt.title("Daily Shipments by Store")
plt.xlabel("Day")
plt.ylabel("Units Shipped")
plt.xticks(rotation=0)
plt.legend(title="Store")
plt.tight_layout()
plt.savefig(FIGURES / "daily_shipments.png", dpi=300)
plt.close()


# Figure 3: Demand sensitivity
plt.figure(figsize=(8, 5))
plt.plot(
    demand["demand_factor"] * 100,
    demand["total_cost"],
    marker="o"
)
plt.title("Impact of Customer Demand on Total Cost")
plt.xlabel("Demand (% of Baseline)")
plt.ylabel("Total Cost ($)")
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(FIGURES / "demand_sensitivity.png", dpi=300)
plt.close()


# Figure 4: Storage capacity sensitivity
plt.figure(figsize=(8, 5))
plt.plot(
    storage["storage_capacity"],
    storage["total_cost"],
    marker="o"
)
plt.title("Impact of Storage Capacity on Total Cost")
plt.xlabel("Storage Capacity per Store (Units)")
plt.ylabel("Total Cost ($)")
plt.grid(alpha=0.3)
plt.tight_layout()
plt.savefig(FIGURES / "storage_sensitivity.png", dpi=300)
plt.close()


# Print remaining sensitivity results
print("\n--- SERVICE LEVEL SENSITIVITY ---")
print(service.round(2).to_string(index=False))

print("\n--- SHELF-LIFE SENSITIVITY ---")
print(shelf.round(2).to_string(index=False))

print("\nAll figures generated successfully.")