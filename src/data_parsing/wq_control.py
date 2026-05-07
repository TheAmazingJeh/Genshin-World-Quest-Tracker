import json
from pathlib import Path

from src.data_parsing.wq_list_download import download_world_quest_list
from src.data_parsing.wq_list_parse import parse_world_quest_list


def download_and_parse_world_quest_list(
    path: Path = Path("data/world_quests.json"),
    raw_path: Path = Path("data/raw/world_quests.html"),
) -> None:
    # Download the raw HTML and save it if the raw path doesn't exist
    if not raw_path.exists():
        download_world_quest_list(raw_path)
    else:
        print(f"Raw HTML already exists at {raw_path}, skipping download.")

    # Parse the raw HTML and save the structured data as JSON
    if raw_path.exists():
        with open(raw_path, "r", encoding="utf-8") as f:
            raw_html = f.read()

        wq_list = parse_world_quest_list(raw_html)

        with open(path, "w", encoding="utf-8") as f:
            json.dump(wq_list, f, indent=4)
