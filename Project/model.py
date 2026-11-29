from pathlib import Path
import csv
import random
import gurobipy as gp
from gurobipy import GRB

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data' if (ROOT / 'data').is_dir() else ROOT

def read(name):
    with (DATA / name).open(newline='') as f:
        return list(csv.DictReader(f))

routes, stores, supply = [
    read(n) for n in (
        'routes.csv',
        'stores.csv',
        'supply.csv'
    )
]

# Define sets
I = sorted({r['warehouse'] for r in routes})
J = sorted({r['store'] for r in stores})
K = sorted({r['product'] for r in supply})
T = list(range(1, 8))

# Transportation cost per unit
c = {
    (r['warehouse'], r['store']):
    float(r['transportation_cost'])
    for r in routes
}

# Fixed delivery cost
f = {
    (r['warehouse'], r['store']):
    float(r['fixed_delivery_cost'])
    for r in routes
}

# Route capacity
R = {
    (r['warehouse'], r['store']):
    float(r['route_capacity'])
    for r in routes
}

# Store storage capacity
C = {
    r['store']: float(r['storage_capacity'])
    for r in stores
}

# Daily warehouse supply
S = {
    (r['warehouse'], r['product'], int(r['day'])):
    float(r['available_supply'])
    for r in supply
}

# Daily warehouse throughput capacity
Q = {i: 650 for i in I}

# Minimum service level
alpha = 0.95

# Product shelf life (days)
L = {
    'Strawberries': 3,
    'Chicken': 2,
    'Apples': 7
}

# Remaining shelf life indices
A = {
    k: list(range(1, L[k] + 1))
    for k in K
}

# Holding cost per unit per day
h = {
    'Strawberries': 0.06,
    'Chicken': 0.10,
    'Apples': 0.03
}

# Waste cost per unit
w = {
    'Strawberries': 3.50,
    'Chicken': 6.00,
    'Apples': 2.00
}

# Shortage cost per unit
p = {
    'Strawberries': 5.00,
    'Chicken': 8.00,
    'Apples': 3.50
}

# Base daily customer demand
base_demand = {
    ('A', 'Strawberries'): 100,
    ('A', 'Chicken'): 150,
    ('A', 'Apples'): 120,
    ('B', 'Strawberries'): 120,
    ('B', 'Chicken'): 170,
    ('B', 'Apples'): 140,
    ('C', 'Strawberries'): 85,
    ('C', 'Chicken'): 130,
    ('C', 'Apples'): 100
}

# Daily demand multipliers (Monday-Sunday)
day_factor = {
    1: 0.90,
    2: 0.85,
    3: 0.95,
    4: 1.00,
    5: 1.15,
    6: 1.35,
    7: 1.25
}

# Generate daily demand
d = {
    (j, k, t): round(base_demand[j, k] * day_factor[t])
    for j in J
    for k in K
    for t in T
}

# Initialize Gurobi model
model = gp.Model("Costco_Inventory_Optimization")

# Shipment quantity
x = model.addVars(
    I, J, K, T,
    lb=0, vtype=GRB.CONTINUOUS, name="x"
)

# Route activation
y = model.addVars(
    I, J, T,
    vtype=GRB.BINARY, name="y"
)

# Age-based inventory indices
age_indices = [
    (j, k, t, a)
    for j in J
    for k in K
    for t in T
    for a in A[k]
]

# Unsold inventory by remaining shelf life
inv = model.addVars(
    age_indices,
    lb=0, vtype=GRB.CONTINUOUS, name="Inventory"
)

# Sales by remaining shelf life
s = model.addVars(
    age_indices,
    lb=0, vtype=GRB.CONTINUOUS, name="Sales"
)

# Expired inventory
W = model.addVars(
    J, K, T,
    lb=0, vtype=GRB.CONTINUOUS, name="Waste"
)

# Unmet customer demand
U = model.addVars(
    J, K, T,
    lb=0, vtype=GRB.CONTINUOUS, name="Shortage"
)

model.update()

# Transportation cost
transport_cost = gp.quicksum(
    c[i, j] * x[i, j, k, t]
    for i in I for j in J
    for k in K for t in T
)

# Fixed delivery cost
delivery_cost = gp.quicksum(
    f[i, j] * y[i, j, t]
    for i in I for j in J for t in T
)

# Inventory holding cost
holding_cost = gp.quicksum(
    h[k] * inv[j, k, t, a]
    for j in J for k in K
    for t in T for a in A[k]
    if a > 1
)

# Waste cost
waste_cost = gp.quicksum(
    w[k] * W[j, k, t]
    for j in J for k in K for t in T
)

# Shortage cost
shortage_cost = gp.quicksum(
    p[k] * U[j, k, t]
    for j in J for k in K for t in T
)

# Minimize total operational cost
model.setObjective(
    transport_cost
    + delivery_cost
    + holding_cost
    + waste_cost
    + shortage_cost,
    GRB.MINIMIZE
)

model.update()

# Constraint 1: Warehouse supply capacity
model.addConstrs(
    (
        gp.quicksum(x[i, j, k, t] for j in J)
        <= S[i, k, t]
        for i in I for k in K for t in T
    ),
    name="SupplyCapacity"
)

# Constraint 2: Route capacity and activation
model.addConstrs(
    (
        gp.quicksum(x[i, j, k, t] for k in K)
        <= R[i, j] * y[i, j, t]
        for i in I for j in J for t in T
    ),
    name="RouteCapacity"
)

# Constraint 3: Warehouse throughput capacity
model.addConstrs(
    (
        gp.quicksum(
            x[i, j, k, t] for j in J for k in K
        ) <= Q[i]
        for i in I for t in T
    ),
    name="WarehouseThroughput"
)

model.update()

# Constraint 4: Store storage capacity
model.addConstrs(
    (
        gp.quicksum(
            inv[j, k, t, a] + s[j, k, t, a]
            for k in K for a in A[k]
        ) <= C[j]
        for j in J for t in T
    ),
    name="StorageCapacity"
)

# Constraint 5: Newly delivered inventory
model.addConstrs(
    (
        inv[j, k, t, L[k]] + s[j, k, t, L[k]]
        == gp.quicksum(x[i, j, k, t] for i in I)
        for j in J for k in K for t in T
    ),
    name="FreshInventory"
)

# Constraint 6a: Inventory aging
model.addConstrs(
    (
        inv[j, k, t, a] + s[j, k, t, a]
        == inv[j, k, t - 1, a + 1]
        for j in J for k in K for t in T
        for a in A[k]
        if t > 1 and a < L[k]
    ),
    name="InventoryAging"
)

# Constraint 6b: Zero initial inventory
model.addConstrs(
    (
        inv[j, k, 1, a] + s[j, k, 1, a] == 0
        for j in J for k in K
        for a in A[k]
        if a < L[k]
    ),
    name="InitialInventory"
)

model.update()

# Constraint 7: Expired inventory
model.addConstrs(
    (
        W[j, k, t] == inv[j, k, t, 1]
        for j in J for k in K for t in T
    ),
    name="ExpiredInventory"
)

# Constraint 8: Customer demand balance
model.addConstrs(
    (
        gp.quicksum(s[j, k, t, a] for a in A[k])
        + U[j, k, t] == d[j, k, t]
        for j in J for k in K for t in T
    ),
    name="DemandBalance"
)

# Constraint 9: Minimum weekly service level
model.addConstrs(
    (
        gp.quicksum(
            s[j, k, t, a]
            for t in T for a in A[k]
        ) >= alpha * gp.quicksum(
            d[j, k, t] for t in T
        )
        for j in J for k in K
    ),
    name="ServiceLevel"
)

# Solve the optimization model
model.optimize()

# Check optimization status
if model.status == GRB.OPTIMAL:
    print("\nOptimal solution found!")
    print(f"Total optimal cost: ${model.ObjVal:,.2f}")

elif model.status == GRB.INFEASIBLE:
    print("\nModel is infeasible.")
    model.computeIIS()
    model.write("infeasible.ilp")

else:
    print("Optimization status:", model.status)

# Display optimal results
if model.status == GRB.OPTIMAL:

    print("\n--- COST BREAKDOWN ---")
    print(f"Transportation: ${transport_cost.getValue():,.2f}")
    print(f"Fixed delivery: ${delivery_cost.getValue():,.2f}")
    print(f"Inventory holding: ${holding_cost.getValue():,.2f}")
    print(f"Waste: ${waste_cost.getValue():,.2f}")
    print(f"Shortage: ${shortage_cost.getValue():,.2f}")

    # Operational performance
    total_demand = sum(d.values())
    total_sales = sum(v.X for v in s.values())
    total_waste = sum(v.X for v in W.values())
    total_shortage = sum(v.X for v in U.values())
    total_shipped = sum(v.X for v in x.values())
    total_deliveries = sum(v.X for v in y.values())

    service_level = total_sales / total_demand * 100

    print("\n--- OPERATIONAL PERFORMANCE ---")
    print(f"Total demand: {total_demand:,.0f}")
    print(f"Total units shipped: {total_shipped:,.2f}")
    print(f"Total units sold: {total_sales:,.2f}")
    print(f"Total units wasted: {total_waste:,.2f}")
    print(f"Total unmet demand: {total_shortage:,.2f}")
    print(f"Total deliveries: {total_deliveries:.0f}")
    print(f"Overall service level: {service_level:.2f}%")

# Export optimal results
if model.status == GRB.OPTIMAL:

    output = ROOT / "results"
    output.mkdir(exist_ok=True)

    # Shipment and distribution results
    with (output / "shipments.csv").open(
        "w", newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "warehouse", "store", "product",
            "day", "quantity"
        ])

        for i in I:
            for j in J:
                for k in K:
                    for t in T:
                        if x[i, j, k, t].X > 1e-6:
                            writer.writerow([
                                i, j, k, t,
                                round(x[i, j, k, t].X, 4)
                            ])

    # Daily inventory and demand results
    with (output / "inventory_results.csv").open(
        "w", newline=""
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "store", "product", "day", "demand",
            "sales", "remaining_inventory",
            "waste", "shortage"
        ])

        for j in J:
            for k in K:
                for t in T:
                    writer.writerow([
                        j, k, t, d[j, k, t],
                        round(sum(
                            s[j, k, t, a].X
                            for a in A[k]
                        ), 4),
                        round(sum(
                            inv[j, k, t, a].X
                            for a in A[k] if a > 1
                        ), 4),
                        round(W[j, k, t].X, 4),
                        round(U[j, k, t].X, 4)
                    ])

    # Cost breakdown
    with (output / "cost_breakdown.csv").open(
        "w", newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["cost_category", "cost"])

        writer.writerows([
            ["Transportation", transport_cost.getValue()],
            ["Fixed Delivery", delivery_cost.getValue()],
            ["Inventory Holding", holding_cost.getValue()],
            ["Waste", waste_cost.getValue()],
            ["Shortage", shortage_cost.getValue()],
            ["Total", model.ObjVal]
        ])

    print("\nResults exported successfully.")