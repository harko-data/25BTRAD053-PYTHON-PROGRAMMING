# RouteIQ Architecture & System Design Documentation

## 1. System Overview

**RouteIQ** is an algorithm-driven multi-modal commute optimization desktop application. It integrates real-time traffic routing via **Google Maps Routes API v2**, multi-hop pathfinding across local transit networks via **Dijkstra's Algorithm**, multi-objective Pareto optimization, embedded **Matplotlib** analytics visualizations, and thread-safe **SQLite** persistence with automatic legacy CSV migration.

```mermaid
graph TD
    UI[Tkinter Desktop UI / TravelApp] --> RouterBridge[RouteOptimizer / Provider Bridge]
    RouterBridge --> LiveProv[LiveRouteProvider]
    RouterBridge --> OffProv[OfflineRouteProvider]
    
    LiveProv --> GRoutes[Google Routes API v2 Client]
    LiveProv --> Geocoder[Geocoding Service]
    
    OffProv --> Dijkstra[Offline Dijkstra Router]
    Dijkstra --> GraphDB[(Topographical Matrix)]
    
    RouterBridge --> MultiCrit[Multi-Criteria Optimizer]
    MultiCrit --> Recommender[Recommendation Engine]
    
    UI --> MapView[Interactive Map View / Edge WebView2]
    UI --> TripService[Trip Service]
    TripService --> SQLite[(SQLite Database)]
    TripService --> CSV[(CSV Repository)]
    TripService --> Analytics[Analytics Service]
    Analytics --> Visualizer[Matplotlib Chart Visualizer]
```

---

## 2. Package & Module Responsibilities

The application is organized under a modular package structure in `src/routeiq/`:

### A. Core (`src/routeiq/core/`)
- **`models.py`**: Typed domain data models (`RouteSegment`, `RouteOption`, `ComparisonResult`, `TripRecord`) utilizing `@dataclass` and timezone-aware timestamps.
- **`constants.py`**: System enumerations (`TransportMode`, `OptimizationPriority`, `RouteProviderType`, `CongestionLevel`) and immutable default matrices (speeds, emission factors, base fares).
- **`exceptions.py`**: Hierarchical custom exception architecture (`RouteIQError`, `APIAuthenticationError`, `APIQuotaExceededError`, `GeocodingError`, `RouteNotFoundError`, `StorageError`, `ValidationError`).

### B. Routing Layer (`src/routeiq/routing/`)
- **`offline_router.py`**: Implements multi-hop graph pathfinding and Dijkstra's algorithm with priority queues (`heapq`). Accurately calculates congestion adjustments without integer truncation.
- **`google_routes.py`**: Interacts with Google Maps Routes API v2 (`computeRoutes`). Parses distance, duration, static duration, traffic delay, alternative routes, and encoded polylines.
- **`geocoding.py`**: Resolves text addresses to geographic coordinates `(lat, lng)` with local hub coordinate caching and Nominatim fallback.
- **`route_provider.py`**: Unified provider abstraction (`BaseRouteProvider`, `LiveRouteProvider`, `OfflineRouteProvider`).
- **`route_optimizer.py`**: Bridge interface maintaining backward compatibility.

### C. Optimization Layer (`src/routeiq/optimization/`)
- **`multi_criteria.py`**: Evaluates routes across four distinct optimization priorities:
  - **Fastest**: Minimizes duration.
  - **Cheapest**: Minimizes fare cost.
  - **Greenest**: Minimizes $CO_2$ carbon footprint.
  - **Balanced**: Min-Max normalized multi-objective scoring function:
    $$\text{Score} = 0.45 \cdot \hat{T}_{\text{norm}} + 0.35 \cdot \hat{C}_{\text{norm}} + 0.20 \cdot \hat{E}_{\text{norm}}$$
- **`recommendation.py`**: Plain-language trade-off explanation and rush-hour bottleneck analyzer.

### D. Analytics & Visualization (`src/routeiq/analytics/`)
- **`commute_analytics.py`**: Calculates high-level commute KPIs (Total Commutes, Expenditure, Average Duration, Top Transport Mode, Carbon Footprint, and Corridor Time Saved).
- **`visualization.py`**: Generates dual-plot Matplotlib figures (Mode Distribution Donut Chart + Monthly Expenditure Bar Chart) configured for embedded desktop rendering via `FigureCanvasTkAgg`.

### E. Persistence Layer (`src/routeiq/database/` & `services/`)
- **`database.py`**: Thread-safe SQLite database manager (`commute_history.db`) utilizing WAL mode, connection pooling, and parameterized queries.
- **`repository.py`**: File-based CSV repository managing `commute_history.csv` with UTF-8 encoding and malformed row tolerance.
- **`migration.py`**: Safe, idempotent migration utility that transfers legacy CSV records into SQLite without duplication or data fabrication.
- **`trip_service.py`**: High-level application service orchestrating trip validation, storage synchronization, and analytics querying.

### F. User Interface (`src/routeiq/ui/` & `maps/`)
- **`app.py`**: Main window controller managing top banner status badges, tab navigation, and asynchronous worker thread communication via `queue.Queue`.
- **`route_tab.py`**: Tab 1 — Find Best Route (controls, mode toggle, comparison treeview, rationale card).
- **`trip_tab.py`**: Tab 2 — Log a Trip (validated manual logging form).
- **`analytics_tab.py`**: Tab 3 — Analytics Dashboard (KPI summary cards, embedded charts, history ledger).
- **`map_view.py`**: Interactive route visualization renderer utilizing Microsoft Edge WebView2 (`pywebview`) and fallback browser support.

### G. Utilities (`src/routeiq/utils/`)
- **`logging_config.py`**: Centralized logging engine equipped with automatic secret-masking filters preventing API keys from ever leaking into console output or log files.
- **`validators.py`**: Validation guards ensuring non-empty origin/destinations, valid departure hours (0–23), non-negative numeric inputs, and valid transport modes.

---

## 3. Asynchronous Threading Model

To ensure a smooth user experience, all network requests (Google Routes API, Geocoding) and multi-hop graph pathfinding calculations execute inside background daemon threads (`threading.Thread`).

Results and exceptions are posted to a thread-safe `queue.Queue`. The Tkinter main loop checks the queue periodically using `self.after(50, self.process_queue)` and updates UI components strictly on the main thread, eliminating UI freezes and race conditions.
