"""
CLI interface for TokenProxy.
"""

import argparse
import sys
import logging
import json
import signal

from . import __version__
from .proxy import TokenProxy
from .config import Config


def setup_logging(level: str = "INFO"):
    """Configure logging with colored output."""
    log_format = "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format=log_format,
        datefmt=date_format,
        handlers=[logging.StreamHandler(sys.stderr)],
    )


def create_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser."""
    parser = argparse.ArgumentParser(
        prog="tokenproxy",
        description="TokenProxy - Lightweight LLM Token Consumption Intelligent Optimization Proxy Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Start proxy with default settings (OpenAI API)
  tokenproxy

  # Start proxy targeting Claude API
  tokenproxy --target https://api.anthropic.com

  # Start proxy on custom port with verbose logging
  tokenproxy --port 9090 --log-level DEBUG

  # Start proxy with compression disabled
  tokenproxy --no-compression

  # Show statistics
  tokenproxy --stats http://127.0.0.1:8080
        """,
    )

    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"TokenProxy v{__version__}",
    )

    # Server settings
    server_group = parser.add_argument_group("Server Settings")
    server_group.add_argument(
        "--host", "-H",
        type=str, default=None,
        help="Listen address (default: 127.0.0.1)",
    )
    server_group.add_argument(
        "--port", "-p",
        type=int, default=None,
        help="Listen port (default: 8080)",
    )
    server_group.add_argument(
        "--target", "-t",
        type=str, default=None,
        help="Target LLM API base URL (default: https://api.openai.com)",
    )
    server_group.add_argument(
        "--timeout",
        type=int, default=None,
        help="Request timeout in seconds (default: 120)",
    )

    # Optimization settings
    opt_group = parser.add_argument_group("Optimization Settings")
    opt_group.add_argument(
        "--no-optimization",
        action="store_true",
        help="Disable all optimizations (passthrough mode)",
    )
    opt_group.add_argument(
        "--no-cache",
        action="store_true",
        help="Disable semantic caching",
    )
    opt_group.add_argument(
        "--no-compression",
        action="store_true",
        help="Disable prompt compression",
    )
    opt_group.add_argument(
        "--cache-size",
        type=int, default=None,
        help="Maximum cache entries (default: 1000)",
    )
    opt_group.add_argument(
        "--cache-ttl",
        type=int, default=None,
        help="Cache TTL in seconds (default: 300)",
    )
    opt_group.add_argument(
        "--max-history",
        type=int, default=None,
        help="Maximum history messages to keep (default: 20)",
    )

    # Utility settings
    util_group = parser.add_argument_group("Utility")
    util_group.add_argument(
        "--log-level", "-l",
        type=str, default=None,
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level (default: INFO)",
    )
    util_group.add_argument(
        "--config", "-c",
        type=str, default=None,
        help="Path to configuration file (JSON)",
    )
    util_group.add_argument(
        "--stats", "-s",
        type=str, default=None,
        help="Show stats from running proxy (e.g., http://127.0.0.1:8080)",
    )
    util_group.add_argument(
        "--save-config",
        type=str, default=None,
        help="Save current configuration to file and exit",
    )

    return parser


def fetch_stats(proxy_url: str) -> None:
    """Fetch and display statistics from a running proxy."""
    try:
        import urllib.request
        stats_url = f"{proxy_url.rstrip('/')}/__tokenproxy_stats"
        req = urllib.request.Request(stats_url)
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode())
            _print_stats(data)
    except Exception as e:
        print(f"Error fetching stats: {e}", file=sys.stderr)
        sys.exit(1)


def _print_stats(data: dict) -> None:
    """Pretty-print statistics."""
    print("\n" + "=" * 60)
    print("  TokenProxy Statistics Dashboard")
    print("=" * 60)

    uptime = data.get("uptime_seconds", 0)
    hours, remainder = divmod(int(uptime), 3600)
    minutes, seconds = divmod(remainder, 60)
    print(f"\n  Uptime: {hours}h {minutes}m {seconds}s")

    req = data.get("requests", {})
    print(f"\n  Requests:")
    print(f"    Total:        {req.get('total', 0)}")
    print(f"    Per Minute:   {req.get('per_minute', 0)}")
    print(f"    Errors:       {req.get('errors', 0)}")
    print(f"    Error Rate:   {req.get('error_rate', 0):.1%}")

    cache = data.get("cache", {})
    print(f"\n  Cache:")
    print(f"    Hits:         {cache.get('hits', 0)}")
    print(f"    Misses:       {cache.get('misses', 0)}")
    print(f"    Hit Rate:     {cache.get('hit_rate', 0):.1%}")

    comp = data.get("compression", {})
    print(f"\n  Compression:")
    print(f"    Compressed:   {comp.get('compressed_requests', 0)}")
    print(f"    Rate:         {comp.get('compression_rate', 0):.1%}")

    tokens = data.get("tokens", {})
    print(f"\n  Tokens:")
    print(f"    Input:        {tokens.get('total_input', 0):,}")
    print(f"    Output:       {tokens.get('total_output', 0):,}")
    print(f"    Saved:        {tokens.get('total_saved', 0):,}")
    print(f"    Savings:      {tokens.get('savings_percentage', 0):.1%}")

    perf = data.get("performance", {})
    print(f"\n  Performance:")
    print(f"    Avg Response: {perf.get('avg_response_time_ms', 0):.1f}ms")

    models = data.get("models", {})
    if models:
        print(f"\n  Models:")
        for model, stats in models.items():
            print(f"    {model}: {stats.get('requests', 0)} requests")

    print("\n" + "=" * 60 + "\n")


def main():
    """Main CLI entry point."""
    parser = create_parser()
    args = parser.parse_args()

    # Handle --stats mode
    if args.stats:
        fetch_stats(args.stats)
        return

    # Build configuration
    config_kwargs = {}
    if args.target:
        config_kwargs["target_base_url"] = args.target
    if args.host:
        config_kwargs["listen_host"] = args.host
    if args.port:
        config_kwargs["listen_port"] = args.port
    if args.timeout:
        config_kwargs["request_timeout"] = args.timeout
    if args.no_optimization:
        config_kwargs["optimization_enabled"] = False
    if args.no_cache:
        config_kwargs["cache_enabled"] = False
    if args.no_compression:
        config_kwargs["compression_enabled"] = False
    if args.cache_size:
        config_kwargs["cache_max_size"] = args.cache_size
    if args.cache_ttl:
        config_kwargs["cache_ttl"] = args.cache_ttl
    if args.max_history:
        config_kwargs["max_history_messages"] = args.max_history
    if args.log_level:
        config_kwargs["log_level"] = args.log_level
    if args.config:
        config_kwargs["config_file"] = args.config

    config = Config(**config_kwargs)

    # Setup logging
    setup_logging(config.log_level)

    # Handle --save-config mode
    if args.save_config:
        config.save(args.save_config)
        print(f"Configuration saved to: {args.save_config}")
        return

    # Create and start proxy
    proxy = TokenProxy(config)

    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        print("\nShutting down TokenProxy...", file=sys.stderr)
        proxy.stop()
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Print startup banner
    print(f"""
╔══════════════════════════════════════════════════════╗
║           TokenProxy v{__version__}                        ║
║   Lightweight LLM Token Optimization Proxy Engine    ║
╠══════════════════════════════════════════════════════╣
║  Target:    {config.target_base_url:<40s}  ║
║  Listen:    http://{config.listen_host}:{config.listen_port:<29s}  ║
║  Cache:     {'ON' if config.cache_enabled else 'OFF'} (max={config.cache_max_size}, ttl={config.cache_ttl}s){' ' * (40 - len(f'ON' if config.cache_enabled else 'OFF') - len(f'max={config.cache_max_size}, ttl={config.cache_ttl}s'))}  ║
║  Compress:  {'ON' if config.compression_enabled else 'OFF'} (max_history={config.max_history_messages}){' ' * (40 - len(f'ON' if config.compression_enabled else 'OFF') - len(f'max_history={config.max_history_messages}'))}  ║
║  Stats:     http://{config.listen_host}:{config.listen_port}/__tokenproxy_stats{' ' * (40 - len(f'{config.listen_host}:{config.listen_port}/__tokenproxy_stats'))}  ║
╚══════════════════════════════════════════════════════╝
""", file=sys.stderr)

    proxy.start(
        host=config.listen_host,
        port=config.listen_port,
        blocking=True,
    )


if __name__ == "__main__":
    main()
