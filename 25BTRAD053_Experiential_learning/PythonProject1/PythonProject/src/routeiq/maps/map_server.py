"""Embedded Local HTTP Map Server for RouteIQ.

Hosts interactive map HTML templates over a deterministic local HTTP origin
(e.g., http://127.0.0.1:24860/) to enable standard W3C HTTP Referrer propagation
for Google Maps JavaScript API domain restrictions.
"""

from __future__ import annotations

import os
import socket
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Optional, Tuple

from config.settings import config
from src.routeiq.utils.logging_config import get_logger

logger = get_logger(__name__)


class RouteIQMapRequestHandler(SimpleHTTPRequestHandler):
    """Restricted HTTP request handler serving exclusively from RouteIQ BASE_DIR."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(config.BASE_DIR), **kwargs)

    def log_message(self, format: str, *args) -> None:
        """Suppress standard access logs to avoid cluttering debug terminal."""
        logger.debug(f"MapServer HTTP: {format % args}")

    def end_headers(self) -> None:
        """Add security headers and referrer policy."""
        self.send_header("Referrer-Policy", "origin")
        self.send_header("Access-Control-Allow-Origin", "*")
        super().end_headers()


class LocalMapServer:
    """Manages lifecycle of local background HTTP server for map rendering."""

    _instance: Optional[LocalMapServer] = None
    _lock = threading.Lock()

    def __init__(self, host: Optional[str] = None, port: Optional[int] = None):
        self.host = host or config.MAP_SERVER_HOST
        self.port = port or config.MAP_SERVER_PORT
        self.server: Optional[ThreadingHTTPServer] = None
        self.thread: Optional[threading.Thread] = None
        self.actual_port: int = self.port

    @classmethod
    def get_instance(cls) -> LocalMapServer:
        """Singleton accessor for local map server."""
        with cls._lock:
            if cls._instance is None:
                cls._instance = LocalMapServer()
            return cls._instance

    def is_running(self) -> bool:
        """Check if server instance is active and listening."""
        return self.server is not None and self.thread is not None and self.thread.is_alive()

    def start(self) -> str:
        """Start the local HTTP server in a daemon thread.

        Returns:
            str: Base URL (e.g. 'http://127.0.0.1:24860').
        """
        with self._lock:
            if self.is_running():
                return f"http://{self.host}:{self.actual_port}"

            # Attempt to bind to configured port; if busy, search for next available port
            port_to_try = self.port
            server_started = False

            for offset in range(10):
                candidate_port = port_to_try + offset
                try:
                    self.server = ThreadingHTTPServer(
                        (self.host, candidate_port),
                        RouteIQMapRequestHandler,
                    )
                    self.actual_port = candidate_port
                    server_started = True
                    break
                except OSError as e:
                    logger.debug(f"Port {candidate_port} unavailable ({e}), trying next port...")

            if not server_started:
                # Let OS pick an ephemeral free port as fallback
                self.server = ThreadingHTTPServer((self.host, 0), RouteIQMapRequestHandler)
                self.actual_port = self.server.server_address[1]

            self.thread = threading.Thread(
                target=self.server.serve_forever,
                name="RouteIQ-MapServer",
                daemon=True,
            )
            self.thread.start()
            logger.info(f"Local Map Server active at http://{self.host}:{self.actual_port}")
            return f"http://{self.host}:{self.actual_port}"

    def get_map_url(self, filename: str = "route_map.html") -> str:
        """Return the fully-qualified local HTTP URL for a map document."""
        base_url = self.start()
        return f"{base_url}/{filename}"

    def get_origin(self) -> str:
        """Return the active HTTP origin (e.g. 'http://127.0.0.1:24860')."""
        self.start()
        return f"http://{self.host}:{self.actual_port}"

    def shutdown(self) -> None:
        """Stop server if running."""
        with self._lock:
            if self.server:
                self.server.shutdown()
                self.server.server_close()
                self.server = None
                self.thread = None
                logger.info("Local Map Server shut down.")
