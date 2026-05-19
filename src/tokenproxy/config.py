"""
Configuration management for TokenProxy.
"""

import os
import json
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# Default configuration
DEFAULTS = {
    "target_base_url": "https://api.openai.com",
    "listen_host": "127.0.0.1",
    "listen_port": 8080,
    "optimization_enabled": True,
    "cache_enabled": True,
    "cache_max_size": 1000,
    "cache_ttl": 300,
    "compression_enabled": True,
    "max_history_messages": 20,
    "request_timeout": 120,
    "log_level": "INFO",
    "config_file": None,
}


class Config:
    """
    TokenProxy configuration manager.

    Supports configuration via:
    1. Environment variables (TOKENPROXY_ prefix)
    2. Configuration file (JSON)
    3. Constructor arguments
    4. Default values

    Priority: Constructor > Environment > Config File > Defaults
    """

    def __init__(self, **kwargs):
        """Initialize configuration with optional overrides."""
        self._data = DEFAULTS.copy()

        # Load from config file if specified
        config_file = kwargs.pop("config_file", os.environ.get("TOKENPROXY_CONFIG_FILE"))
        if config_file and os.path.exists(config_file):
            self._load_from_file(config_file)

        # Apply environment variables
        self._load_from_env()

        # Apply constructor overrides
        self._data.update(kwargs)

    def _load_from_file(self, path: str):
        """Load configuration from a JSON file."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                file_config = json.load(f)
            self._data.update(file_config)
            logger.info(f"Loaded configuration from: {path}")
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"Failed to load config file {path}: {e}")

    def _load_from_env(self):
        """Load configuration from environment variables."""
        env_mapping = {
            "TOKENPROXY_TARGET_URL": "target_base_url",
            "TOKENPROXY_HOST": "listen_host",
            "TOKENPROXY_PORT": "listen_port",
            "TOKENPROXY_OPTIMIZATION": "optimization_enabled",
            "TOKENPROXY_CACHE_ENABLED": "cache_enabled",
            "TOKENPROXY_CACHE_MAX_SIZE": "cache_max_size",
            "TOKENPROXY_CACHE_TTL": "cache_ttl",
            "TOKENPROXY_COMPRESSION": "compression_enabled",
            "TOKENPROXY_MAX_HISTORY": "max_history_messages",
            "TOKENPROXY_TIMEOUT": "request_timeout",
            "TOKENPROXY_LOG_LEVEL": "log_level",
        }

        for env_var, config_key in env_mapping.items():
            value = os.environ.get(env_var)
            if value is not None:
                # Type conversion
                if config_key in ("optimization_enabled", "cache_enabled", "compression_enabled"):
                    self._data[config_key] = value.lower() in ("true", "1", "yes")
                elif config_key in ("cache_max_size", "cache_ttl", "max_history_messages",
                                     "request_timeout", "listen_port"):
                    self._data[config_key] = int(value)
                else:
                    self._data[config_key] = value

    def __getattr__(self, name: str) -> Any:
        """Get configuration value as attribute."""
        if name.startswith("_"):
            raise AttributeError(name)
        return self._data.get(name)

    def __setattr__(self, name: str, value: Any):
        """Set configuration value as attribute."""
        if name.startswith("_"):
            super().__setattr__(name, value)
        else:
            self._data[name] = value

    def to_dict(self) -> Dict[str, Any]:
        """Export configuration as dictionary."""
        return dict(self._data)

    def save(self, path: str):
        """Save current configuration to a JSON file."""
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(self._data, f, indent=2, ensure_ascii=False)
        logger.info(f"Configuration saved to: {path}")
