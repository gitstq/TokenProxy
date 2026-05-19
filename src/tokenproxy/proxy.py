"""
Core proxy server that intercepts LLM API requests and applies optimizations.
"""

import json
import time
import hashlib
import logging
from typing import Optional, Dict, Any, Tuple
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, urljoin
import threading

from .cache import SemanticCache
from .compressor import PromptCompressor
from .stats import StatsTracker
from .config import Config

logger = logging.getLogger(__name__)


class ProxyHandler(BaseHTTPRequestHandler):
    """HTTP request handler that proxies and optimizes LLM API calls."""

    # Shared state across handler instances
    cache: Optional[SemanticCache] = None
    compressor: Optional[PromptCompressor] = None
    stats: Optional[StatsTracker] = None
    config: Optional[Config] = None
    _session = None

    def log_message(self, format, *args):
        """Override to use our logger instead of stderr."""
        logger.debug(f"Proxy: {format % args}")

    def _get_session(self):
        """Lazy-initialize HTTP session."""
        if ProxyHandler._session is None:
            try:
                import httpx
                ProxyHandler._session = httpx.Client(
                    timeout=self.config.request_timeout,
                    follow_redirects=True,
                )
            except ImportError:
                import urllib.request
                ProxyHandler._session = "urllib"
        return ProxyHandler._session

    def _forward_request(self, method: str, path: str, headers: dict,
                         body: bytes) -> Tuple[int, dict, bytes]:
        """Forward request to the target LLM API."""
        target_url = urljoin(self.config.target_base_url, path)

        # Remove hop-by-hop headers
        for h in ['host', 'connection', 'keep-alive', 'transfer-encoding',
                   'proxy-authorization', 'proxy-connection', 'te', 'trailer',
                   'upgrade']:
            headers.pop(h, None)
            headers.pop(h.title(), None)
            headers.pop(h.upper(), None)

        session = self._get_session()
        if session == "urllib":
            import urllib.request
            req = urllib.request.Request(target_url, data=body if method != "GET" else None,
                                         headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=self.config.request_timeout) as resp:
                    resp_body = resp.read()
                    resp_headers = dict(resp.headers)
                    return resp.status, resp_headers, resp_body
            except urllib.error.HTTPError as e:
                resp_body = e.read()
                resp_headers = dict(e.headers)
                return e.code, resp_headers, resp_body
        else:
            resp = session.request(method, target_url, headers=headers,
                                   content=body if method != "GET" else None)
            return resp.status_code, dict(resp.headers), resp.content

    def _parse_chat_request(self, body: bytes) -> Optional[Dict[str, Any]]:
        """Parse a chat completion request body."""
        try:
            data = json.loads(body)
            if "messages" in data:
                return data
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass
        return None

    def _generate_cache_key(self, chat_data: Dict[str, Any]) -> str:
        """Generate a cache key from chat request data."""
        # Include model, messages, temperature, and tools for cache key
        cache_data = {
            "model": chat_data.get("model", ""),
            "messages": chat_data.get("messages", []),
            "temperature": chat_data.get("temperature", 1.0),
            "tools": chat_data.get("tools", []),
            "stream": chat_data.get("stream", False),
        }
        raw = json.dumps(cache_data, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode()).hexdigest()

    def _handle_streaming_response(self, status: int, headers: dict,
                                    body: bytes, original_body: bytes):
        """Handle streaming response passthrough."""
        # For streaming, just forward directly (caching handled at chunk level)
        self.send_response(status)
        for key, value in headers.items():
            if key.lower() not in ('transfer-encoding', 'content-encoding'):
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)
        self.wfile.flush()

    def _handle_chat_completion(self, body: bytes, path: str,
                                 headers: dict) -> Tuple[int, dict, bytes]:
        """Process a chat completion request with optimization pipeline."""
        chat_data = self._parse_chat_request(body)
        if chat_data is None:
            return self._forward_request("POST", path, headers, body)

        original_token_count = self._estimate_tokens(body)

        # Step 1: Check semantic cache
        cache_key = self._generate_cache_key(chat_data)
        cached = self.cache.get(cache_key)
        if cached is not None:
            saved_tokens = original_token_count
            self.stats.record_cache_hit(saved_tokens)
            logger.info(f"Cache HIT: saved ~{saved_tokens} tokens")
            return 200, {"content-type": "application/json"}, cached

        self.stats.record_cache_miss()

        # Step 2: Apply prompt compression
        compressed_data, compression_ratio = self.compressor.compress(chat_data)
        compressed_body = json.dumps(compressed_data).encode()

        if compression_ratio > 0:
            compressed_tokens = self._estimate_tokens(compressed_body)
            self.stats.record_compression(original_token_count, compressed_tokens)
            logger.info(f"Compressed: {original_token_count} -> {compressed_tokens} tokens "
                        f"({compression_ratio:.0%} reduction)")
            body = compressed_body

        # Step 3: Forward to target API
        status, resp_headers, resp_body = self._forward_request("POST", path, headers, body)

        # Step 4: Cache successful responses
        if status == 200:
            self.cache.set(cache_key, resp_body)

        return status, resp_headers, resp_body

    def _estimate_tokens(self, text: bytes) -> int:
        """Rough token estimation (chars / 4 for English, chars / 2 for CJK)."""
        try:
            decoded = text.decode('utf-8')
        except UnicodeDecodeError:
            decoded = text.decode('latin-1')

        cjk_count = sum(1 for c in decoded if '\u4e00' <= c <= '\u9fff')
        other_count = len(decoded) - cjk_count
        return int(cjk_count / 1.5 + other_count / 4)

    def do_GET(self):
        """Handle GET requests - pass through to stats endpoint or forward."""
        parsed = urlparse(self.path)

        # Stats dashboard endpoint
        if parsed.path == "/__tokenproxy_stats":
            self._serve_stats()
            return

        # Health check endpoint
        if parsed.path == "/__tokenproxy_health":
            self._serve_health()
            return

        # Forward all other GET requests
        headers = dict(self.headers)
        status, resp_headers, resp_body = self._forward_request(
            "GET", self.path, headers, b""
        )
        self._send_response(status, resp_headers, resp_body)

    def do_POST(self):
        """Handle POST requests with optimization pipeline."""
        headers = dict(self.headers)
        body = self._read_body()

        parsed = urlparse(self.path)
        path = parsed.path

        # Apply optimization for chat completion endpoints
        is_chat_endpoint = any(ep in path for ep in [
            "/chat/completions", "/v1/chat/completions",
            "/messages", "/v1/messages"
        ])

        if is_chat_endpoint and self.config.optimization_enabled:
            status, resp_headers, resp_body = self._handle_chat_completion(
                body, path, headers
            )
        else:
            status, resp_headers, resp_body = self._forward_request(
                "POST", path, headers, body
            )

        # Check if streaming response
        is_streaming = False
        try:
            resp_data = json.loads(body)
            if resp_data.get("stream", False):
                is_streaming = True
        except (json.JSONDecodeError, UnicodeDecodeError):
            pass

        if is_streaming:
            self._handle_streaming_response(status, resp_headers, resp_body, body)
        else:
            self._send_response(status, resp_headers, resp_body)

    def do_PUT(self):
        """Handle PUT requests - forward as-is."""
        headers = dict(self.headers)
        body = self._read_body()
        status, resp_headers, resp_body = self._forward_request(
            "PUT", self.path, headers, body
        )
        self._send_response(status, resp_headers, resp_body)

    def do_DELETE(self):
        """Handle DELETE requests - forward as-is."""
        headers = dict(self.headers)
        status, resp_headers, resp_body = self._forward_request(
            "DELETE", self.path, headers, b""
        )
        self._send_response(status, resp_headers, resp_body)

    def do_PATCH(self):
        """Handle PATCH requests - forward as-is."""
        headers = dict(self.headers)
        body = self._read_body()
        status, resp_headers, resp_body = self._forward_request(
            "PATCH", self.path, headers, body
        )
        self._send_response(status, resp_headers, resp_body)

    def _read_body(self) -> bytes:
        """Read request body."""
        content_length = int(self.headers.get('Content-Length', 0))
        if content_length > 0:
            return self.rfile.read(content_length)
        return b""

    def _send_response(self, status: int, headers: dict, body: bytes):
        """Send HTTP response."""
        self.send_response(status)
        for key, value in headers.items():
            if key.lower() not in ('transfer-encoding',):
                self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body)

    def _serve_stats(self):
        """Serve statistics dashboard."""
        stats_data = self.stats.get_summary()
        body = json.dumps(stats_data, indent=2, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def _serve_health(self):
        """Serve health check endpoint."""
        health = {"status": "ok", "version": "1.0.0", "uptime": time.time() - self.stats.start_time}
        body = json.dumps(health).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)


class TokenProxy:
    """
    Main TokenProxy server class.

    Intercepts LLM API requests and applies optimization pipeline:
    1. Semantic caching - avoid redundant API calls
    2. Prompt compression - reduce token count
    3. Cost analytics - track savings in real-time
    """

    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.cache = SemanticCache(
            max_size=self.config.cache_max_size,
            ttl=self.config.cache_ttl,
        )
        self.compressor = PromptCompressor(
            enabled=self.config.compression_enabled,
            max_history_messages=self.config.max_history_messages,
        )
        self.stats = StatsTracker()
        self._server: Optional[HTTPServer] = None
        self._thread: Optional[threading.Thread] = None

    def start(self, host: str = "127.0.0.1", port: int = 8080, blocking: bool = False):
        """
        Start the proxy server.

        Args:
            host: Bind address (default: 127.0.0.1)
            port: Bind port (default: 8080)
            blocking: If True, block the current thread. If False, run in background.
        """
        # Inject shared state into handler
        ProxyHandler.cache = self.cache
        ProxyHandler.compressor = self.compressor
        ProxyHandler.stats = self.stats
        ProxyHandler.config = self.config

        self._server = HTTPServer((host, port), ProxyHandler)
        logger.info(f"TokenProxy started on http://{host}:{port}")
        logger.info(f"Target: {self.config.target_base_url}")
        logger.info(f"Optimization: {'enabled' if self.config.optimization_enabled else 'disabled'}")
        logger.info(f"Cache: max_size={self.config.cache_max_size}, ttl={self.config.cache_ttl}s")
        logger.info(f"Compression: {'enabled' if self.config.compression_enabled else 'disabled'}")
        logger.info(f"Stats dashboard: http://{host}:{port}/__tokenproxy_stats")

        if blocking:
            try:
                self._server.serve_forever()
            except KeyboardInterrupt:
                self.stop()
        else:
            self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
            self._thread.start()

    def stop(self):
        """Stop the proxy server."""
        if self._server:
            self._server.shutdown()
            logger.info("TokenProxy stopped")

    def get_stats(self) -> Dict[str, Any]:
        """Get current statistics."""
        return self.stats.get_summary()

    def clear_cache(self):
        """Clear the semantic cache."""
        self.cache.clear()
        logger.info("Cache cleared")

    @property
    def is_running(self) -> bool:
        """Check if the proxy server is running."""
        return self._server is not None and self._thread is not None and self._thread.is_alive()
