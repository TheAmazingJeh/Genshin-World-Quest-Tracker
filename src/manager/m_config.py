from pathlib import Path
from typing import Optional, Dict, Any

from src.manager.m_base import Manager

class ConfigManager(Manager):
    """JSON-only data manager for quest files stored in a directory."""

    FILENAME_CONFIG = "config.json"

    def __init__(self, config_dir: Optional[Path] = None):
        """Initialize with a path to the data directory.

        Args:
            data_dir: Path to directory containing quest JSON files and completion file.
            config_dir: Path to directory containing configuration files.

        The path is stored as a pathlib.Path.
        """
        self.config_dir = Path.cwd() if config_dir is None else Path(config_dir)
        self.file_path = self.config_dir / self.FILENAME_CONFIG
        
        self.default_config = {"colourTheme": "dark"}
        self.config: Dict[str, Any] = {}
        self.load_config()

    def load_config(self) -> None:
        """Reload the configuration from the config JSON file."""
        self.config = self.load_json_dict(
            self.file_path,
            default=self.default_config,
        )

    def save_config(self) -> None:
        """Save the current configuration back to the config JSON file."""
        self.save_json(self.file_path, self.config)

    def get_config_value(self, key: str, default: Any = None) -> Any:
        """Get a configuration value from memory, falling back to defaults."""
        return self.config.get(key, self.default_config.get(key, default))

    def set_config_value(self, key: str, value: Any) -> None:
        """Set a configuration value in memory and save it to the config file."""
        if key not in self.config and key not in self.default_config:
            raise KeyError(f"Config key '{key}' does not exist.")

        expected_type = type(self.default_config[key]) if key in self.default_config else type(self.config[key])

        if not isinstance(value, expected_type):
            raise ValueError(
                f"Config value for key '{key}' must be of type {expected_type.__name__}."
            )

        self.config[key] = value
        self.save_config()
