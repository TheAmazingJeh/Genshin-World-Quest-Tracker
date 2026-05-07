from pathlib import Path
from typing import Optional, Dict, Any, List

from src.file_utils import read_json, write_json


class Manager:
    # region JSON Loading with Type Checking and Defaults

    def load_json(
        self, path: Path, default: Optional[Dict[str, Any] | List[Any]] = None
    ) -> Any:
        """Load a JSON file and ensure it is a dict."""

        if not path.exists():
            if default is None:
                raise FileNotFoundError(
                    f"JSON file {path} does not exist and no default was provided."
                )
            write_json(path, default)

        return read_json(path)

    def load_json_dict(
        self, path: Path, default: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Load a JSON file and ensure it is a dict."""
        data = self.load_json(path, default=default)

        if not isinstance(data, dict):
            raise ValueError(
                f"Expected JSON file {path} to contain a dict, but got {type(data).__name__}"
            )

        if default is not None:
            return {
                **default,
                **data,
            }  # Merge data with defaults, to ensure all expected keys are present

        return data

    def load_json_list(self, path: Path) -> List[Any]:
        """Load a JSON file and ensure it is a list."""
        data = self.load_json(path, default=[])

        if not isinstance(data, list):
            raise ValueError(
                f"Expected JSON file {path} to contain a list, but got {type(data).__name__}"
            )

        return data

    # endregion JSON Loading with Type Checking and Defaults

    # region JSON Saving

    def save_json(self, path: Path, data: Dict[str, Any] | List[Any]) -> None:
        """Save data to a JSON file."""

        if not isinstance(data, (dict, list)):
            raise ValueError(
                f"Data to save must be a dict or list, but got {type(data).__name__}"
            )

        write_json(path, data)

    # endregion JSON Saving
