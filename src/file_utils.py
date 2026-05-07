import json
import os
from pathlib import Path
from typing import Any, Dict, List


def name_to_file_safe(name: str) -> str:
    for char in [",", "'", '"', "\\", "/", ":", "*", "?", "!", "<", ">", "|", "."]:
        name = name.replace(char, "")
    name = name.replace(" ", "_").lower()
    return name


def read_json(path: Path) -> Dict[str, Any] | List[Any]:
    if not path.exists():
        raise FileNotFoundError(f"JSON file not found: {path}")
    try:
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        raise ValueError(f"Error decoding JSON from {path}: {e}")


def write_json(
    path: Path, data: Dict|List, pretty: bool = False, ensure_directory: bool = True
) -> None:
    parent = path.parent
    if ensure_directory:
        os.makedirs(parent, exist_ok=True)

    with path.open("w", encoding="utf-8") as f:
        if pretty:
            json.dump(data, f, ensure_ascii=False, indent=4, sort_keys=True)
        else:
            json.dump(data, f, ensure_ascii=False)