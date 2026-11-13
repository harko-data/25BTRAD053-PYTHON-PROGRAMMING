# RouteIQ Setup & Installation Guide

This guide walks through configuring your local environment, installing dependencies, setting up Google Cloud API keys, running the application, and running the automated test suite.

---

## 1. Prerequisites

- **Python**: Version 3.10, 3.11, 3.12, or 3.13 (64-bit recommended).
- **Operating System**: Windows 10/11 (fully supported with Edge WebView2), macOS, or Linux.
- **Terminal**: Windows PowerShell or standard Bash terminal.

---

## 2. Environment Setup

### Step 1: Open Terminal in Project Directory
```powershell
cd "E:\semester 3\python programming\PythonProject1\PythonProject"
```

### Step 2: Create and Activate a Python Virtual Environment
Creating an isolated virtual environment prevents dependency conflicts with system packages.

**Windows PowerShell:**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

*Note: If PowerShell displays an execution policy error, run:*
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

**macOS / Linux:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

---

## 3. Dependency Installation

### Production Dependencies
Install core runtime libraries (`requests`, `python-dotenv`, `matplotlib`, `pywebview`):
```powershell
python -m pip install -r requirements.txt
```

### Development Dependencies (Optional)
If you plan to run automated tests or perform code linting and formatting:
```powershell
python -m pip install -r requirements-dev.txt
```

---

## 4. Google Maps API Configuration

RouteIQ operates **100% offline out-of-the-box** in **Offline / Demo Mode**. To enable **Live Google Maps Mode** with real-time traffic ETAs:

1. Visit the **[Google Cloud Console](https://console.cloud.google.com/)** and create a project.
2. In **APIs & Services** $\rightarrow$ **Library**, enable:
   - **Routes API** (Required for driving routes and traffic ETAs)
   - **Geocoding API** (Required for street address lookups)
   - **Maps JavaScript API** (Required for interactive web maps)
3. In **APIs & Services** $\rightarrow$ **Credentials**, create API keys.
4. Duplicate the `.env.example` template to `.env`:
   ```powershell
   Copy-Item .env.example .env
   ```
5. Open `.env` and configure your keys:
   ```ini
   # Server-side API key (used only in Python requests)
   GOOGLE_ROUTES_API_KEY=AIzaSyYourRoutesKeyHere
   GOOGLE_GEOCODING_API_KEY=AIzaSyYourGeocodingKeyHere

   # Client-side API key (used in desktop WebView2 map; restrict by HTTP referrer)
   GOOGLE_MAPS_JS_API_KEY=AIzaSyYourMapsJSKeyHere
   ```
   *(Alternatively, set `GOOGLE_MAPS_API_KEY=AIzaSy...` for a single unified key).*

---

## 5. Running the Application

Launch RouteIQ using the main application entry point:
```powershell
python main.py
```

The desktop application window will open. If no API key is configured in `.env`, the status indicator will display `[🟠 Offline / Demo Mode]`, allowing full multi-hop Dijkstra route calculation between campus and city transit hubs.

---

## 6. Running Automated Tests

Execute the complete PyTest test suite:
```powershell
python -m pytest tests/ -v
```

To run with coverage reporting:
```powershell
python -m pytest tests/ --cov=src.routeiq -v
```
*(All 30 automated unit and integration tests run offline in ~3 seconds using mocked network calls).*
