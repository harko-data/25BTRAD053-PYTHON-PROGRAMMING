# RouteIQ Security Policy & Audit Report

## 1. Security Architecture & Threat Model

RouteIQ follows a defense-in-depth model for managing external API credentials, personal user data, and system integrity.

### Key Security Tenets:
1. **Zero Hardcoded Secrets**: No API keys, tokens, or credentials are hardcoded in source code or committed to version control.
2. **Environment Variable Loading**: All secrets are retrieved dynamically at runtime from `.env` via `python-dotenv`.
3. **Strict Credential Segregation (Backend vs Client-Side)**:
   - `GOOGLE_ROUTES_API_KEY`: Server-side credential used exclusively in Python backend requests (`requests.post`) to the Google Routes API v2. It is **never** injected into HTML, JavaScript, or WebView DOM elements.
   - `GOOGLE_GEOCODING_API_KEY`: Server-side credential used exclusively in Python for address-to-coordinate geocoding. Supports dedicated credentials or falls back to the backend Routes key.
   - `GOOGLE_MAPS_JS_API_KEY`: Client-side credential loaded **exclusively** from its dedicated environment variable. Code strictly prevents any fallback to backend keys.
4. **No-Key Security Screen**: If `GOOGLE_MAPS_JS_API_KEY` is missing or unconfigured, RouteIQ immediately displays an informative configuration notice rather than leaking server credentials or attempting unauthorized third-party tile requests.
5. **Automated Secret Masking in Logs**: The centralized logger (`src.routeiq.utils.logging_config`) automatically filters all log records through `SecretMaskingFilter`, replacing any pattern matching `AIza[0-9A-Za-z-_]{35}` with `[REDACTED_API_KEY]`.
6. **Strict SSL Validation**: All external network calls enforce strict SSL certificate validation (`verify=True`).

---

## 2. Local Map Server, HTTP Origin & Referrer Restrictions

### Deterministic Local Origin & Port
To resolve the fundamental limitation where desktop WebViews loading `file://` URLs transmit an opaque or `null` HTTP referrer, RouteIQ integrates an embedded, loopback HTTP map server (`src/routeiq/maps/map_server.py`):

- **Local Host**: `127.0.0.1` (configurable via `MAP_SERVER_HOST`)
- **Deterministic Port**: `24860` (configurable via `MAP_SERVER_PORT`)
- **Active Local HTTP Origin**: `http://127.0.0.1:24860` (or `http://localhost:24860`)
- **Served Document URL**: `http://127.0.0.1:24860/route_map.html`
- **Referrer Policy Enforced**: `<meta name="referrer" content="origin">` and HTTP header `Referrer-Policy: origin`

### Appropriate Google Cloud Console HTTP Referrer Restrictions
In the **Google Cloud Console > Credentials > API Key Restrictions**:
1. Select your `GOOGLE_MAPS_JS_API_KEY`.
2. Under **Application restrictions**, select **Websites (HTTP referrers)**.
3. Under **Website restrictions**, add the following exact entries:
   ```
   http://localhost:24860/*
   http://127.0.0.1:24860/*
   ```
4. Under **API restrictions**, restrict the key to **Maps JavaScript API** only.

### ⚠️ Why Wildcard Restrictions or Unrestricted Keys Are Prohibited
- Using unrestricted keys (`None`) or wildcard domain restrictions (`*`) leaves credentials completely vulnerable to extraction, quota abuse, and financial liability if inspected by end-users or extracted from desktop binaries.
- Wildcards bypass all origin verification and must never be used as a permanent solution in software engineering projects.

---

## 3. Desktop WebView Referrer Limitations & Supported Architectures

### Technical Limitation of Desktop WebViews
When desktop applications render HTML from the local filesystem (`file:///path/to/route_map.html`):
1. **Opaque Origin**: The W3C Fetch standard treats `file://` URIs as having an opaque `null` origin.
2. **Missing Referer Header**: WebViews (including Microsoft Edge WebView2, Chromium, and standard browsers) omit the `Referer` header when sending cross-origin requests from `file://` to `https://maps.googleapis.com`.
3. **Google Maps Rejection**: Because Google Cloud Console's website restrictions only support `http://` and `https://` schemes (and explicitly reject `file://`), any API key with website restrictions will fail with an authorization error (`gm_authFailure`).

### Supported Architecture Solutions:

#### Architecture A: Local Loopback HTTP Server (Current RouteIQ Implementation)
- **Mechanism**: RouteIQ spawns a lightweight `ThreadingHTTPServer` on `http://127.0.0.1:24860/` with `Referrer-Policy: origin`.
- **Advantage**: Desktop WebViews and default browsers send legitimate `Referer: http://127.0.0.1:24860/` headers, perfectly matching Google Cloud Console domain restrictions for local development.

#### Architecture B: Authenticated Backend Proxy / API Gateway (Enterprise Recommendation)
- **Mechanism**: In a public distribution or enterprise production environment, no client-side Google API keys are shipped. Instead:
  1. The desktop application communicates exclusively with a self-hosted API Gateway (e.g., FastAPI on Google Cloud Run).
  2. The gateway authenticates client users (via JWT/OAuth).
  3. The gateway requests Google APIs using protected backend service account credentials.
  4. The gateway generates signed vector paths or pre-renders static map tiles, returning clean payloads to the desktop application without exposing any Google Cloud keys.

---

## 4. Personal User Data Protection

Commute histories contain sensitive personally identifiable information (locations visited, daily schedules, travel times).

### Protection Mechanisms:
- **Exclusion from Version Control**: `.gitignore` strictly excludes all local database files (`*.db`, `*.sqlite`), commute ledger CSVs (`commute_history.csv`, `data/*.csv`), and generated HTML map artifacts (`route_map.html`, `*_map.html`).
- **SQL Injection Prevention**: All SQLite queries in `src.routeiq.database.database` use parameterized queries (`?` placeholders). No user inputs are concatenated directly into SQL strings.
- **Deduplicated Data Migration**: The migration engine never fabricates historical data. Missing distances or carbon emissions from legacy CSV records are preserved as `NULL`.

---

## 5. Security Audit & Credential Hygiene

### Audit Actions Taken:
1. `route_map.html` and any static map files are excluded in `.gitignore`.
2. Map generation logic strictly enforces key segregation: server-side Routes API keys are never written to HTML map files.
3. Centralized logging masks all API key patterns across stdout, stderr, and log handlers.
4. `.env` and `.env.example` separate `GOOGLE_ROUTES_API_KEY`, `GOOGLE_GEOCODING_API_KEY`, and `GOOGLE_MAPS_JS_API_KEY`.
