# RouteIQ

Geospatial delivery planning and ETA analytics with capacity constrained route optimization, clustering and an interactive geographic dashboard.

> Research and portfolio demonstration. Synthetic Mississauga area coordinates and simulated travel durations are not real deliveries, drivable routes or live traffic.

## Problem

Assign every order exactly once to a vehicle while respecting capacity, reduce total depot to depot distance, and estimate duration under normal and rush hour scenarios.

## Architecture

```mermaid
flowchart LR
  A[Delivery orders] --> B[Geographic coordinates]
  B --> C[Local projection and KMeans]
  B --> D[Capacity constrained nearest neighbor]
  D --> E[2 opt refinement]
  B --> F[Sequential order baseline]
  F --> E
  E --> G[Best feasible plan]
  H[Simulated trip observations] --> I[ETA regression]
  I --> G
  G --> J[FastAPI and map dashboard]
```

![Actual generated evaluation visualization](docs/routes.svg)

## Verified local results

| Default scenario: 60 orders, 50 units per vehicle | Baseline | Optimized |
|---|---:|---:|
| Total geographic distance | 392.51 km | 146.30 km |
| Vehicles | 8 | 7 |

Distance reduction: **62.73%** compared to the deliberately simple ID ordered baseline. Every order is served once and capacity constraints are verified for both plans across multiple capacities. This is not a claim of road distance savings.

ETA prediction: 1,600 synthetic trips, first 80% for fitting and final 20% for testing.

| Model | Held out MAE | Held out RMSE |
|---|---:|---:|
| Fixed speed and stop time | 18.97 min | 22.16 min |
| Linear regression with rush interaction | 6.50 min | 8.21 min |

Results are stored in docs/evaluation.json. The simulated data generation contains the same broad relationships that regression is designed to learn. Real deployments need external validation.

## Run

```bash
python -m pip install -r requirements.txt
python generate.py
python -m unittest discover -s tests -v
uvicorn api:app --port 8000
```

Open http://localhost:8000 to change vehicle capacity, rush hour scenario and distance cost. View route geometry, delivery coverage and per vehicle manifest. Interactive REST docs are at http://localhost:8000/docs.

```bash
curl "http://localhost:8000/plan?capacity=50&rush=true&cost_per_km=0.70"
```

| Endpoint | Purpose |
|---|---|
| GET /health | Liveness |
| GET /metrics | ETA holdout metrics |
| GET /plan | Feasible routes, demand clusters, manifest and estimated costs |

## Explore the dashboard

Change the capacity, cost per kilometer or traffic scenario, then choose Optimize routes. The distance and cost charts compare the proposed plan with the sequential baseline. Select a vehicle to see numbered delivery stops, the depot, load, estimated duration and distance cost without overlapping every route. The manifest lists all routes and the ETA chart compares mean absolute errors. Distances remain geographic estimates rather than road directions.

## How it works

The Haversine formula estimates great circle distances. A deterministic greedy nearest neighbor procedure assigns orders to a vehicle until no remaining order fits. A 2 opt local search reverses subsequences to reduce route distance. The solver also improves the sequential baseline and keeps whichever feasible solution is shorter. KMeans uses locally projected east and north coordinates and produces geographic demand clusters in the API. The dashboard renders routes using a local geographic projection, not a street map. ETA uses distance, stops, traffic indicator and the interaction of distance and traffic.

## Data

generate.py creates data/orders.csv (60 fictional orders, seed 42) and data/trips.csv (1,600 simulated travel durations, seed 91). Units are fictional package counts and costs are distance only. No personal addresses or external datasets. Results generated using Python 3.12, pandas 2.2.3, NumPy 2.3.5 and scikit-learn 1.8.0.

## Limitations

- The optimization is a heuristic, not an exact solver or a proof of optimality.
- No street network, traffic feed, delivery windows, fixed fleet limits, driver shifts or vehicle fixed costs.
- The simple baseline is intentionally weak; compare against stronger vehicle routing heuristics before claiming broader improvements.
- Geographic clustering is descriptive and does not force route assignment.
- Deploy with authentication, real road distance matrices, privacy controls and monitoring before any operational use.

## Docker

```bash
docker build -t routeiq .
docker run --rm -p 8000:8000 routeiq
```

Eight local tests passed, including distance, route capacity and coverage, reproducibility, clustering, ETA and HTTP API validation. GitHub Actions reruns them automatically.

Developed as an AI assisted portfolio project. Review and understand the implementation before relying on it.
