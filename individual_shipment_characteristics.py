import pandas as pd
import numpy as np
import gurobipy as gp
from gurobipy import GRB
from sklearn.model_selection import train_test_split
df = pd.read_csv("c2k_data_clean.csv")

steps = ["rcs", "dep", "rcf", "dlv"]
def get_leg_times(df, leg, suffix):

    durations = []

    for step in steps:

        cols = df.filter(
            regex=rf"^{leg}_{step}(_[123])?_{suffix}$"
        )

        total = cols.sum(axis=1)

        durations.append(total)

    return np.column_stack(durations)
def build_paths(df, suffix):

    outbound = get_leg_times(df, "o", suffix)

    paths = []

    for leg in ["i1", "i2", "i3"]:

        inbound = get_leg_times(df, leg, suffix)

        path = inbound + outbound

        paths.append(path)

    return np.stack(paths, axis=1) / 60
P = build_paths(df, "p")

actual_paths = build_paths(df, "e")

X = actual_paths.sum(axis=2).max(axis=1)

L = df["legs"].to_numpy(dtype=int)
print(P.shape)
train_idx, test_idx = train_test_split(
    np.arange(len(df)),
    test_size=0.30,
    random_state=42
)

P_train = P[train_idx]
P_test = P[test_idx]

X_train = X[train_idx]
X_test = X[test_idx]

L_train = L[train_idx]
L_test = L[test_idx]
def solve_model3(P, X, L, alpha):

    model = gp.Model("Step_Level_Optimization")

    N = len(X)

    model.Params.TimeLimit = 120

    # Four activity multipliers
    m = model.addVars(
        4,
        lb=0,
        vtype=GRB.CONTINUOUS,
        name="multiplier"
    )

    # Individual shipment promises
    t = model.addVars(
        N,
        lb=0,
        vtype=GRB.CONTINUOUS,
        name="promise"
    )

    # Only include existing inbound paths
    paths = [
        (i, l)
        for i in range(N)
        for l in range(L[i])
    ]

    # Binary coverage variables
    z = model.addVars(
        paths,
        vtype=GRB.BINARY,
        name="coverage"
    )

    # Objective
    model.setObjective(
        gp.quicksum(t[i] for i in range(N)) / N,
        GRB.MINIMIZE
    )

    # Critical path and coverage constraints
    for i in range(N):

        for l in range(L[i]):

            duration = gp.quicksum(
                float(P[i, l, s]) * m[s]
                for s in range(4)
            )

            # Constraint 1
            model.addConstr(
                t[i] >= duration
            )

            # Constraint 2
            model.addConstr(
                duration >= float(X[i]) * z[i, l]
            )

        # Constraint 3
        model.addConstr(
            gp.quicksum(
                z[i, l] for l in range(L[i])
            ) <= 1
        )

    # Constraint 4
    model.addConstr(
        gp.quicksum(z[i, l] for i, l in paths)
        >= int(np.ceil(alpha * N))
    )

    model.optimize()

    if model.SolCount > 0:

        multipliers = np.array([
            m[s].X for s in range(4)
        ])

        return {
            "multipliers": multipliers,
            "objective": model.ObjVal,
            "gap": model.MIPGap,
            "optimal": model.Status == GRB.OPTIMAL
        }

    return None
result = solve_model3(
    P_train,
    X_train,
    L_train,
    alpha=0.90
)

if result is not None:

    for step, value in zip(
        steps, result["multipliers"]
    ):
        print(f"{step}: {value:.4f}")

    print("Average promise:", result["objective"])
    print("Optimality gap:", result["gap"])
    print("Optimal:", result["optimal"])


def evaluate_model3(P, X, multipliers):

    adjusted_paths = P @ multipliers

    promises = adjusted_paths.max(axis=1)

    reliability = np.mean(
        X <= promises + 1e-6
    )

    average_promise = promises.mean()

    return average_promise, reliability


if result is not None:

    avg_time, reliability = evaluate_model3(
        P_test,
        X_test,
        result["multipliers"]
    )

    print(f"Average promise: {avg_time:.2f} hours")

    print(f"Test reliability: {reliability:.2%}")

targets = [0.70, 0.75, 0.80, 0.85,
           0.90, 0.95, 0.99]

results = []

for alpha in targets:

    solution = solve_model3(
        P_train,
        X_train,
        L_train,
        alpha
    )

    if solution is None:
        continue

    m = solution["multipliers"]

    train_time, train_rate = evaluate_model3(
        P_train, X_train, m
    )

    test_time, test_rate = evaluate_model3(
        P_test, X_test, m
    )

    results.append({
        "Target": alpha,
        "Check-in": m[0],
        "Departure": m[1],
        "Arrival": m[2],
        "Delivery": m[3],
        "Train Hours": train_time,
        "Train Reliability": train_rate,
        "Test Hours": test_time,
        "Test Reliability": test_rate,
        "MIP Gap": solution["gap"],
        "Optimal": solution["optimal"]
    })

results_df = pd.DataFrame(results)

print(results_df.round(4).to_string(index=False))
