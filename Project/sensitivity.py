from model import *

# Store baseline parameters
baseline_demand = d.copy()
baseline_capacity = C.copy()
baseline_service = alpha

# Store baseline results
baseline_cost = model.ObjVal

print("\n--- BASELINE SCENARIO ---")
print(f"Baseline cost: ${baseline_cost:,.2f}")

# Demand sensitivity analysis
demand_results = []

for factor in [0.80, 1.00, 1.10, 1.20]:

    print(f"\n--- DEMAND SCENARIO: {factor:.0%} ---")

    # Adjust customer demand
    scenario_demand = {
        key: round(value * factor)
        for key, value in baseline_demand.items()
    }

    # Update demand balance constraints
    for j in J:
        for k in K:
            for t in T:
                constr = model.getConstrByName(
                    f"DemandBalance[{j},{k},{t}]"
                )
                constr.RHS = scenario_demand[j, k, t]

    # Update minimum service level constraints
    for j in J:
        for k in K:
            constr = model.getConstrByName(
                f"ServiceLevel[{j},{k}]"
            )
            constr.RHS = alpha * sum(
                scenario_demand[j, k, t] for t in T
            )

    # Solve modified model
    model.optimize()

    if model.status == GRB.OPTIMAL:

        demand_total = sum(scenario_demand.values())
        sales_total = sum(v.X for v in s.values())
        waste_total = sum(v.X for v in W.values())
        shortage_total = sum(v.X for v in U.values())
        deliveries = sum(v.X for v in y.values())
        service = 100 * sales_total / demand_total

        demand_results.append([
            factor,
            demand_total,
            model.ObjVal,
            waste_total,
            shortage_total,
            deliveries,
            service
        ])

        print(f"Total cost: ${model.ObjVal:,.2f}")
        print(f"Total demand: {demand_total}")
        print(f"Waste: {waste_total:.2f}")
        print(f"Shortage: {shortage_total:.2f}")
        print(f"Deliveries: {deliveries:.0f}")
        print(f"Service level: {service:.2f}%")

    else:
        print("No optimal solution found.")
        demand_results.append([
            factor, sum(scenario_demand.values()),
            None, None, None, None, None
        ])

# Export demand sensitivity results
with (ROOT / "results" / "demand_sensitivity.csv").open(
    "w", newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "demand_factor", "total_demand", "total_cost",
        "waste", "shortage", "deliveries", "service_level"
    ])

    writer.writerows(demand_results)

# Restore original demand constraints
for j in J:
    for k in K:
        for t in T:
            model.getConstrByName(
                f"DemandBalance[{j},{k},{t}]"
            ).RHS = baseline_demand[j, k, t]

        model.getConstrByName(
            f"ServiceLevel[{j},{k}]"
        ).RHS = alpha * sum(
            baseline_demand[j, k, t] for t in T
        )

model.update()

# Storage capacity sensitivity analysis
storage_results = []

for capacity in [500, 600, 700, 800]:

    print(f"\n--- STORAGE CAPACITY: {capacity} ---")

    # Update store storage capacity constraints
    for j in J:
        for t in T:
            constr = model.getConstrByName(
                f"StorageCapacity[{j},{t}]"
            )
            constr.RHS = capacity

    # Solve modified model
    model.optimize()

    if model.status == GRB.OPTIMAL:

        sales_total = sum(v.X for v in s.values())
        waste_total = sum(v.X for v in W.values())
        shortage_total = sum(v.X for v in U.values())
        deliveries = sum(v.X for v in y.values())
        service = 100 * sales_total / sum(baseline_demand.values())

        storage_results.append([
            capacity,
            model.ObjVal,
            waste_total,
            shortage_total,
            deliveries,
            service
        ])

        print(f"Total cost: ${model.ObjVal:,.2f}")
        print(f"Waste: {waste_total:.2f}")
        print(f"Shortage: {shortage_total:.2f}")
        print(f"Deliveries: {deliveries:.0f}")
        print(f"Service level: {service:.2f}%")

    else:
        print("No optimal solution found.")

        storage_results.append([
            capacity, None, None, None, None, None
        ])

# Export storage sensitivity results
with (ROOT / "results" / "storage_sensitivity.csv").open(
    "w", newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "storage_capacity", "total_cost", "waste",
        "shortage", "deliveries", "service_level"
    ])

    writer.writerows(storage_results)

# Restore original storage capacities
for j in J:
    for t in T:
        model.getConstrByName(
            f"StorageCapacity[{j},{t}]"
        ).RHS = baseline_capacity[j]

model.update()

# Service level sensitivity analysis
service_results = []

for level in [0.90, 0.95, 0.98, 1.00]:

    print(f"\n--- MINIMUM SERVICE LEVEL: {level:.0%} ---")

    # Update minimum service level constraints
    for j in J:
        for k in K:
            constr = model.getConstrByName(
                f"ServiceLevel[{j},{k}]"
            )

            constr.RHS = level * sum(
                baseline_demand[j, k, t] for t in T
            )

    # Solve modified model
    model.optimize()

    if model.status == GRB.OPTIMAL:

        sales_total = sum(v.X for v in s.values())
        waste_total = sum(v.X for v in W.values())
        shortage_total = sum(v.X for v in U.values())
        deliveries = sum(v.X for v in y.values())

        service = (
            100 * sales_total / sum(baseline_demand.values())
        )

        service_results.append([
            level,
            model.ObjVal,
            waste_total,
            shortage_total,
            deliveries,
            service
        ])

        print(f"Total cost: ${model.ObjVal:,.2f}")
        print(f"Waste: {waste_total:.2f}")
        print(f"Shortage: {shortage_total:.2f}")
        print(f"Deliveries: {deliveries:.0f}")
        print(f"Actual service level: {service:.2f}%")

    else:
        print("No optimal solution found.")

        service_results.append([
            level, None, None, None, None, None
        ])

# Export service level sensitivity results
with (ROOT / "results" / "service_sensitivity.csv").open(
    "w", newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "minimum_service_level", "total_cost", "waste",
        "shortage", "deliveries", "actual_service_level"
    ])

    writer.writerows(service_results)

# Restore original service level
for j in J:
    for k in K:
        model.getConstrByName(
            f"ServiceLevel[{j},{k}]"
        ).RHS = baseline_service * sum(
            baseline_demand[j, k, t] for t in T
        )

model.update()

# Shelf-life sensitivity analysis
import subprocess
import sys
import ast

shelf_results = []

# Shelf life scenarios
shelf_scenarios = {
    "Baseline": {
        "Strawberries": 3,
        "Chicken": 2,
        "Apples": 7
    },
    "Shorter Shelf Life": {
        "Strawberries": 2,
        "Chicken": 1,
        "Apples": 5
    },
    "Longer Shelf Life": {
        "Strawberries": 4,
        "Chicken": 3,
        "Apples": 8
    }
}

# Read original model code
original_code = (ROOT / "model.py").read_text(
    encoding="utf-8"
)

for scenario, shelf_life in shelf_scenarios.items():

    print(f"\n--- SHELF LIFE: {scenario} ---")

    # Locate original shelf-life dictionary
    tree = ast.parse(original_code)

    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(
                isinstance(target, ast.Name)
                and target.id == "L"
                for target in node.targets
            ):
                shelf_node = node
                break

    # Replace shelf-life parameters
    lines = original_code.splitlines(keepends=True)

    lines[
        shelf_node.lineno - 1:shelf_node.end_lineno
    ] = [f"L = {shelf_life!r}\n"]

    modified_code = "".join(lines)

    # Prevent overwriting baseline results
    modified_code = modified_code.replace(
        'ROOT / "results"',
        'ROOT / "shelf_temp_results"'
    )

    # Create temporary scenario model
    temp_file = ROOT / "temp_shelf_model.py"
    temp_file.write_text(
        modified_code, encoding="utf-8"
    )

    # Run scenario using current Python environment
    subprocess.run(
        [sys.executable, str(temp_file)],
        check=True
    )

    # Read scenario results
    temp_results = ROOT / "shelf_temp_results"

    with (temp_results / "cost_breakdown.csv").open() as file:
        costs = {
            row["cost_category"]: float(row["cost"])
            for row in csv.DictReader(file)
        }

    with (temp_results / "inventory_results.csv").open() as file:
        records = list(csv.DictReader(file))

    total_waste = sum(
        float(row["waste"]) for row in records
    )

    total_shortage = sum(
        float(row["shortage"]) for row in records
    )

    total_sales = sum(
        float(row["sales"]) for row in records
    )

    shelf_results.append([
        scenario,
        shelf_life["Strawberries"],
        shelf_life["Chicken"],
        shelf_life["Apples"],
        costs["Total"],
        total_waste,
        total_shortage,
        100 * total_sales / sum(baseline_demand.values())
    ])

    temp_file.unlink()

# Export shelf-life sensitivity results
with (ROOT / "results" / "shelf_sensitivity.csv").open(
    "w", newline=""
) as file:

    writer = csv.writer(file)

    writer.writerow([
        "scenario", "strawberry_shelf_life",
        "chicken_shelf_life", "apple_shelf_life",
        "total_cost", "waste", "shortage",
        "service_level"
    ])

    writer.writerows(shelf_results)

print("\nShelf-life sensitivity analysis completed.")