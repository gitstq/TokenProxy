"""Tests for the configuration module."""
import os
import json
import tempfile
import pytest
from tokenproxy.config import Config


class TestConfig:
    """Test suite for Config."""

    def test_default_values(self):
        """Test default configuration values."""
        config = Config()
        assert config.target_base_url == "https://api.openai.com"
        assert config.listen_host == "127.0.0.1"
        assert config.listen_port == 8080
        assert config.optimization_enabled is True
        assert config.cache_enabled is True
        assert config.cache_max_size == 1000
        assert config.cache_ttl == 300
        assert config.compression_enabled is True
        assert config.max_history_messages == 20
        assert config.request_timeout == 120

    def test_constructor_overrides(self):
        """Test configuration via constructor arguments."""
        config = Config(listen_port=9090, target_base_url="https://custom.api.com")
        assert config.listen_port == 9090
        assert config.target_base_url == "https://custom.api.com"

    def test_environment_variables(self):
        """Test configuration via environment variables."""
        os.environ["TOKENPROXY_PORT"] = "7777"
        os.environ["TOKENPROXY_TARGET_URL"] = "https://env.api.com"
        os.environ["TOKENPROXY_NO_OPTIMIZATION"] = "true"
        try:
            config = Config()
            assert config.listen_port == 7777
            assert config.target_base_url == "https://env.api.com"
        finally:
            os.environ.pop("TOKENPROXY_PORT", None)
            os.environ.pop("TOKENPROXY_TARGET_URL", None)
            os.environ.pop("TOKENPROXY_NO_OPTIMIZATION", None)

    def test_config_file(self):
        """Test loading configuration from JSON file."""
        config_data = {
            "listen_port": 3333,
            "cache_max_size": 500,
            "compression_enabled": False,
        }
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            f.flush()
            config = Config(config_file=f.name)
            assert config.listen_port == 3333
            assert config.cache_max_size == 500
            assert config.compression_enabled is False
            os.unlink(f.name)

    def test_to_dict(self):
        """Test exporting configuration as dictionary."""
        config = Config(listen_port=9999)
        d = config.to_dict()
        assert isinstance(d, dict)
        assert d["listen_port"] == 9999

    def test_save_config(self):
        """Test saving configuration to file."""
        with tempfile.NamedTemporaryFile(suffix='.json', delete=False) as f:
            path = f.name
        try:
            config = Config(listen_port=1234)
            config.save(path)
            with open(path, 'r') as f:
                saved = json.load(f)
            assert saved["listen_port"] == 1234
        finally:
            os.unlink(path)

    def test_setattr(self):
        """Test setting configuration via attribute."""
        config = Config()
        config.listen_port = 5555
        assert config.listen_port == 5555

    def test_unknown_attr(self):
        """Test accessing unknown attribute raises error for private attrs."""
        config = Config()
        # Public unknown attrs return None via _data dict
        assert config.nonexistent_key is None

    def test_boolean_env_vars(self):
        """Test boolean environment variable parsing."""
        for val in ["true", "1", "yes", "True", "YES"]:
            os.environ["TOKENPROXY_CACHE_ENABLED"] = val
            config = Config()
            assert config.cache_enabled is True
            os.environ.pop("TOKENPROXY_CACHE_ENABLED", None)

        os.environ["TOKENPROXY_CACHE_ENABLED"] = "false"
        config = Config()
        assert config.cache_enabled is False
        os.environ.pop("TOKENPROXY_CACHE_ENABLED", None)
