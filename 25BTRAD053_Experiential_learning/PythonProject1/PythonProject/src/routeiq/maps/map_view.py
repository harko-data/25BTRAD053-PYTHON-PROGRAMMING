"""Interactive Desktop Map Visualization Engine using Google Maps JavaScript API.

Renders real-world route polylines, origin/destination pins, traffic conditions,
alternative routes, zoom/satellite controls, and full-screen view in a dedicated
Microsoft Edge WebView2 native window (pywebview) with browser fallback.
"""

from __future__ import annotations

import json
import threading
import webbrowser
from pathlib import Path
from typing import List, Optional, Tuple

from config.settings import config
from src.routeiq.core.constants import DEFAULT_HUB_COORDINATES
from src.routeiq.core.models import RouteOption
from src.routeiq.maps.map_server import LocalMapServer
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


class InteractiveMapView:
    """Manages the creation and display of interactive Google Maps."""

    @staticmethod
    def _extract_coordinates(route: RouteOption) -> List[Tuple[float, float]]:
        """Extract or resolve the path coordinates for a route option."""
        if route.raw_geometry and len(route.raw_geometry) >= 2:
            return route.raw_geometry

        # Resolve hub coordinates from default hub directory for offline routes
        norm_orig = route.origin.lower().replace("-", " ").replace("_", " ").strip()
        norm_dest = route.destination.lower().replace("-", " ").replace("_", " ").strip()

        start = DEFAULT_HUB_COORDINATES.get(norm_orig, (28.5450, 77.1925))
        end = DEFAULT_HUB_COORDINATES.get(norm_dest, (28.6304, 77.2177))

        coords = [start]
        for seg in route.segments:
            seg_dest_norm = seg.destination.lower().replace("-", " ").replace("_", " ").strip()
            mid = DEFAULT_HUB_COORDINATES.get(seg_dest_norm, end)
            coords.append(mid)

        if len(coords) < 2:
            coords.append(end)

        return coords

    @classmethod
    def generate_map_html(
        cls,
        selected_route: RouteOption,
        all_routes: Optional[List[RouteOption]] = None,
        output_path: Optional[Path] = None,
    ) -> Path:
        """Create a standalone HTML file visualizing the chosen route and alternatives via Google Maps."""
        if output_path is None:
            output_path = config.BASE_DIR / "route_map.html"

        routes_list = all_routes if all_routes else [selected_route]

        # Load client-side JavaScript API key exclusively from dedicated environment variable
        api_key = config.GOOGLE_MAPS_JS_API_KEY.strip()
        has_api_key = bool(api_key and len(api_key) > 10 and not api_key.startswith("YOUR_"))

        if has_api_key:
            html_content = cls._build_google_maps_html(
                api_key=api_key,
                selected_route=selected_route,
                all_routes=routes_list,
            )
        else:
            html_content = cls._build_key_required_html(selected_route)

        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return output_path

    @classmethod
    def _build_google_maps_html(
        cls,
        api_key: str,
        selected_route: RouteOption,
        all_routes: List[RouteOption],
    ) -> str:
        """Generate interactive Google Maps JavaScript API HTML."""
        # Build structured data payload for all routes
        routes_payload = []
        for idx, r in enumerate(all_routes):
            path_coords = cls._extract_coordinates(r)
            is_active = (r is selected_route) or (idx == 0 and selected_route not in all_routes)
            traffic_text = (
                f"+{r.traffic_delay_minutes} min traffic delay"
                if r.is_traffic_aware and r.traffic_delay_minutes > 0
                else "Normal traffic flow"
            )

            routes_payload.append({
                "id": idx,
                "title": r.summary or f"Route option #{idx + 1}",
                "mode": r.primary_mode,
                "duration": round(r.total_duration_minutes, 1),
                "distance": round(r.total_distance_km, 2),
                "cost": round(r.total_cost_inr, 2),
                "carbon": round(r.total_carbon_kg, 2),
                "traffic_info": traffic_text,
                "is_traffic_aware": r.is_traffic_aware,
                "is_active": is_active,
                "path": [{"lat": lat, "lng": lng} for lat, lng in path_coords],
            })

        # Calculate map center and pin coordinates
        primary_path = cls._extract_coordinates(selected_route)
        start_pt = primary_path[0]
        end_pt = primary_path[-1]
        center_lat = (start_pt[0] + end_pt[0]) / 2.0
        center_lng = (start_pt[1] + end_pt[1]) / 2.0

        routes_json = json.dumps(routes_payload)
        start_json = json.dumps({"lat": start_pt[0], "lng": start_pt[1], "name": selected_route.origin})
        end_json = json.dumps({"lat": end_pt[0], "lng": end_pt[1], "name": selected_route.destination})

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <title>RouteIQ — Google Maps Live Route View</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="referrer" content="origin">
    <style>
        * {{ box-sizing: border-box; }}
        body, html {{
            margin: 0; padding: 0; height: 100%; width: 100%;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
            background: #0f172a; overflow: hidden;
        }}
        #topbar {{
            background: #0f172a; color: #f8fafc; padding: 10px 18px;
            display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center;
            border-bottom: 1px solid #334155; z-index: 10; gap: 8px;
        }}
        .route-title {{
            font-size: 15px; font-weight: 600; display: flex; align-items: center; gap: 8px;
        }}
        .kpi-chips {{
            display: flex; gap: 8px; flex-wrap: wrap; align-items: center;
        }}
        .chip {{
            background: #1e293b; color: #e2e8f0; padding: 4px 10px; border-radius: 6px;
            font-size: 12px; font-weight: 500; border: 1px solid #334155;
        }}
        .chip.primary {{
            background: #2563eb; color: #ffffff; border-color: #3b82f6; font-weight: 600;
        }}
        .chip.traffic {{
            background: #7c2d12; color: #fed7aa; border-color: #c2410c;
        }}
        .chip.clear {{
            background: #14532d; color: #bbf7d0; border-color: #16a34a;
        }}
        #routes-bar {{
            background: #1e293b; padding: 6px 18px; display: flex; gap: 8px;
            border-bottom: 1px solid #334155; overflow-x: auto; align-items: center;
        }}
        .route-btn {{
            background: #0f172a; color: #94a3b8; border: 1px solid #475569;
            padding: 4px 12px; border-radius: 20px; font-size: 12px; cursor: pointer;
            transition: all 0.2s ease; white-space: nowrap;
        }}
        .route-btn:hover {{
            background: #334155; color: #f8fafc;
        }}
        .route-btn.active {{
            background: #2563eb; color: #ffffff; border-color: #3b82f6; font-weight: 600;
        }}
        #map {{
            height: calc(100% - 88px); width: 100%;
        }}
        #auth-error-banner {{
            display: none; position: absolute; top: 100px; left: 50%; transform: translateX(-50%);
            background: #ffffff; color: #0f172a; padding: 24px; border-radius: 12px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.3); max-width: 540px; width: 90%;
            border-left: 6px solid #ef4444; z-index: 999;
        }}
        #auth-error-banner h3 {{ margin: 0 0 10px 0; color: #dc2626; font-size: 16px; }}
        #auth-error-banner p {{ margin: 6px 0; font-size: 13px; line-height: 1.5; color: #334155; }}
        #auth-error-banner code {{ background: #f1f5f9; padding: 2px 6px; border-radius: 4px; font-size: 12px; }}
    </style>
    <script>
        // Catch Google Maps Platform authorization/billing errors gracefully
        window.gm_authFailure = function() {{
            const errBox = document.getElementById("auth-error-banner");
            if (errBox) {{
                errBox.style.display = "block";
            }}
        }};
    </script>
    <script src="https://maps.googleapis.com/maps/api/js?key={api_key}&libraries=geometry"></script>
</head>
<body>
    <div id="topbar">
        <div class="route-title">
            <span>🗺️</span>
            <span id="title-text">{selected_route.origin} &rarr; {selected_route.destination}</span>
        </div>
        <div class="kpi-chips">
            <span class="chip primary" id="kpi-time">⏱️ {selected_route.total_duration_minutes} min</span>
            <span class="chip" id="kpi-dist">📏 {selected_route.total_distance_km} km</span>
            <span class="chip" id="kpi-cost">💰 ₹{selected_route.total_cost_inr}</span>
            <span class="chip" id="kpi-carbon">🌱 {selected_route.total_carbon_kg} kg CO₂</span>
            <span class="chip {'traffic' if selected_route.is_traffic_aware and selected_route.traffic_delay_minutes > 0 else 'clear'}" id="kpi-traffic">
                {"🚦 +" + str(selected_route.traffic_delay_minutes) + "m Traffic Delay" if selected_route.is_traffic_aware and selected_route.traffic_delay_minutes > 0 else "✅ Normal Traffic"}
            </span>
        </div>
    </div>

    <div id="routes-bar">
        <span style="color: #94a3b8; font-size: 12px; font-weight: 600; margin-right: 4px;">Routes:</span>
        <div id="routes-buttons" style="display: flex; gap: 8px;"></div>
    </div>

    <div id="map"></div>

    <div id="auth-error-banner">
        <h3>⚠️ Google Maps Platform Authorization Error</h3>
        <p>Google Maps could not authenticate with your API key. To resolve this:</p>
        <p>1. Open <a href="https://console.cloud.google.com/apis/library/maps-backend.googleapis.com" target="_blank">Google Cloud Console</a>.</p>
        <p>2. Verify that <b>Maps JavaScript API</b> is <b>ENABLED</b> in your project.</p>
        <p>3. If your key has HTTP Referrer restrictions, configure your key to allow local requests or create an unrestricted key for desktop execution.</p>
    </div>

    <script>
        const routesData = {routes_json};
        const originPoint = {start_json};
        const destPoint = {end_json};

        let map;
        let polylines = [];
        let activeRouteIndex = 0;

        function initMap() {{
            const center = {{ lat: {center_lat}, lng: {center_lng} }};
            map = new google.maps.Map(document.getElementById("map"), {{
                zoom: 12,
                center: center,
                mapTypeId: google.maps.MapTypeId.ROADMAP,
                zoomControl: true,
                mapTypeControl: true,
                mapTypeControlOptions: {{
                    position: google.maps.ControlPosition.TOP_RIGHT
                }},
                fullscreenControl: true,
                streetViewControl: true
            }});

            // Enable real-time traffic condition overlay
            const trafficLayer = new google.maps.TrafficLayer();
            trafficLayer.setMap(map);

            // Add Origin Marker (A)
            const originMarker = new google.maps.Marker({{
                position: {{ lat: originPoint.lat, lng: originPoint.lng }},
                map: map,
                title: "Origin: " + originPoint.name,
                label: {{ text: "A", color: "#ffffff", fontWeight: "bold" }},
                icon: {{
                    path: google.maps.SymbolPath.CIRCLE,
                    scale: 14,
                    fillColor: "#16a34a",
                    fillOpacity: 1,
                    strokeColor: "#ffffff",
                    strokeWeight: 2,
                }}
            }});

            const originInfoWindow = new google.maps.InfoWindow({{
                content: "<b>Origin:</b> " + originPoint.name + "<br>Starting point of commute"
            }});
            originMarker.addListener("click", () => originInfoWindow.open(map, originMarker));

            // Add Destination Marker (B)
            const destMarker = new google.maps.Marker({{
                position: {{ lat: destPoint.lat, lng: destPoint.lng }},
                map: map,
                title: "Destination: " + destPoint.name,
                label: {{ text: "B", color: "#ffffff", fontWeight: "bold" }},
                icon: {{
                    path: google.maps.SymbolPath.CIRCLE,
                    scale: 14,
                    fillColor: "#dc2626",
                    fillOpacity: 1,
                    strokeColor: "#ffffff",
                    strokeWeight: 2,
                }}
            }});

            const destInfoWindow = new google.maps.InfoWindow({{
                content: "<b>Destination:</b> " + destPoint.name + "<br>End of commute"
            }});
            destMarker.addListener("click", () => destInfoWindow.open(map, destMarker));

            // Render all routes
            renderRoutePolylines();
            buildRouteSwitcherButtons();
            fitRouteBounds(activeRouteIndex);
        }}

        function renderRoutePolylines() {{
            polylines.forEach(p => p.setMap(null));
            polylines = [];

            routesData.forEach((r, idx) => {{
                const isActive = (idx === activeRouteIndex);
                const poly = new google.maps.Polyline({{
                    path: r.path,
                    geodesic: true,
                    strokeColor: isActive ? "#2563eb" : "#64748b",
                    strokeOpacity: isActive ? 0.95 : 0.65,
                    strokeWeight: isActive ? 6 : 4,
                    zIndex: isActive ? 100 : 10,
                }});

                poly.addListener("click", () => {{
                    setActiveRoute(idx);
                }});

                poly.setMap(map);
                polylines.push(poly);
            }});
        }}

        function buildRouteSwitcherButtons() {{
            const container = document.getElementById("routes-buttons");
            container.innerHTML = "";

            routesData.forEach((r, idx) => {{
                const btn = document.createElement("button");
                btn.className = "route-btn" + (idx === activeRouteIndex ? " active" : "");
                btn.innerHTML = (idx === 0 ? "★ " : "") + r.title + " (" + r.duration + "m, ₹" + r.cost + ")";
                btn.onclick = () => setActiveRoute(idx);
                container.appendChild(btn);
            }});
        }}

        function setActiveRoute(index) {{
            if (index < 0 || index >= routesData.length) return;
            activeRouteIndex = index;
            const r = routesData[index];

            // Update Header KPI Badges
            document.getElementById("title-text").innerText = r.title + " (" + r.mode + ")";
            document.getElementById("kpi-time").innerText = "⏱️ " + r.duration + " min";
            document.getElementById("kpi-dist").innerText = "📏 " + r.distance + " km";
            document.getElementById("kpi-cost").innerText = "💰 ₹" + r.cost;
            document.getElementById("kpi-carbon").innerText = "🌱 " + r.carbon + " kg CO₂";

            const traf = document.getElementById("kpi-traffic");
            if (r.is_traffic_aware && r.traffic_info.includes("+")) {{
                traf.className = "chip traffic";
                traf.innerText = "🚦 " + r.traffic_info;
            }} else {{
                traf.className = "chip clear";
                traf.innerText = "✅ " + r.traffic_info;
            }}

            // Re-render polylines with new active highlight
            polylines.forEach((poly, idx) => {{
                const isActive = (idx === activeRouteIndex);
                poly.setOptions({{
                    strokeColor: isActive ? "#2563eb" : "#64748b",
                    strokeOpacity: isActive ? 0.95 : 0.65,
                    strokeWeight: isActive ? 6 : 4,
                    zIndex: isActive ? 100 : 10,
                }});
            }});

            buildRouteSwitcherButtons();
            fitRouteBounds(activeRouteIndex);
        }}

        function fitRouteBounds(index) {{
            const bounds = new google.maps.LatLngBounds();
            routesData[index].path.forEach(pt => bounds.extend(pt));
            map.fitBounds(bounds, {{ top: 80, right: 30, bottom: 30, left: 30 }});
        }}

        window.onload = initMap;
    </script>
</body>
</html>"""

    @classmethod
    def _build_key_required_html(cls, route: RouteOption) -> str:
        """Render a clean desktop security notice when GOOGLE_MAPS_JS_API_KEY is not configured."""
        origin = LocalMapServer.get_instance().get_origin()
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="utf-8" />
    <title>RouteIQ — Google Maps API Key Configuration Required</title>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <style>
        body {{
            margin: 0; padding: 40px 20px; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0f172a; color: #f8fafc; display: flex; justify-content: center; align-items: center; min-height: 100vh;
        }}
        .card {{
            background: #1e293b; border: 1px solid #334155; border-radius: 12px; padding: 32px; max-width: 640px;
            box-shadow: 0 10px 25px rgba(0,0,0,0.4); text-align: left;
        }}
        h2 {{ margin-top: 0; color: #38bdf8; font-size: 20px; text-align: center; }}
        p {{ color: #cbd5e1; font-size: 14px; line-height: 1.6; margin: 12px 0; }}
        .badge {{ background: #2563eb; color: white; padding: 6px 12px; border-radius: 6px; font-weight: bold; font-size: 13px; display: block; text-align: center; margin: 12px 0; }}
        .security-note {{
            background: #1e1b4b; border-left: 4px solid #6366f1; padding: 12px; border-radius: 6px; margin: 16px 0;
            color: #c7d2fe; font-size: 13px; line-height: 1.5;
        }}
        code {{ background: #0f172a; color: #38bdf8; padding: 3px 8px; border-radius: 4px; font-size: 13px; border: 1px solid #334155; }}
        ol {{ color: #94a3b8; font-size: 13px; line-height: 1.8; padding-left: 20px; }}
        li b {{ color: #e2e8f0; }}
    </style>
</head>
<body>
    <div class="card">
        <h2>🗺️ Maps JavaScript API Key Required</h2>
        <div class="badge">Route: {route.origin} &rarr; {route.destination} ({route.total_duration_minutes} min, ₹{route.total_cost_inr})</div>
        
        <div class="security-note">
            🛡️ <b>Security Key Segregation Enforced:</b><br/>
            RouteIQ isolates backend routing credentials from client-side map rendering. The backend <code>GOOGLE_ROUTES_API_KEY</code> is kept strictly within the Python runtime and is never injected into client HTML or JavaScript.
        </div>

        <p>To render the interactive Google Map with real-time road polylines, markers, and traffic overlays:</p>
        <ol>
            <li>Open the <code>.env</code> file in your RouteIQ root folder.</li>
            <li>Add your dedicated client-side key: <code>GOOGLE_MAPS_JS_API_KEY=AIzaSy...</code></li>
            <li>In Google Cloud Console, ensure <b>Maps JavaScript API</b> is <b>ENABLED</b>.</li>
            <li><b>Recommended Security Restriction:</b> Restrict this key to <b>Websites (HTTP referrers)</b> using:
                <br/><code>{origin}/*</code>
                <br/><code>http://localhost:{config.MAP_SERVER_PORT}/*</code>
            </li>
            <li>Relaunch the interactive map from the RouteIQ desktop application.</li>
        </ol>
    </div>
</body>
</html>"""

    @classmethod
    def display_route_map(
        cls,
        selected_route: RouteOption,
        all_routes: Optional[List[RouteOption]] = None,
    ) -> None:
        """Render the map using WebView2 if available, or launch the browser via local HTTP server."""
        # 1. Generate local HTML file
        cls.generate_map_html(selected_route, all_routes=all_routes)

        # 2. Start local HTTP server and get HTTP URL
        try:
            map_url = LocalMapServer.get_instance().get_map_url("route_map.html")
        except Exception as e:
            logger.warning(f"Could not start LocalMapServer: {e}. Falling back to file URI.")
            map_url = (config.BASE_DIR / "route_map.html").resolve().as_uri()

        def _launch_view():
            try:
                import webview

                window = webview.create_window(
                    title=f"RouteIQ Google Maps View: {selected_route.origin} to {selected_route.destination}",
                    url=map_url,
                    width=1000,
                    height=700,
                    resizable=True,
                )
                webview.start()
            except Exception as e:
                logger.info(f"Opening interactive map via default browser: {map_url} (WebView2 notice: {e})")
                webbrowser.open(map_url)

        threading.Thread(target=_launch_view, daemon=True).start()
