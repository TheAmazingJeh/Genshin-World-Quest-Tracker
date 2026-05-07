from urllib.parse import unquote, urlparse

from bs4 import BeautifulSoup
from bs4.element import Tag
from src.quest_types import QuestRecord

REMOVE_QUEST_SUBSTRINGS = ("Chapter I",)


def _remove_duplicates(entries: list[QuestRecord]) -> list[QuestRecord]:
    return list({frozenset(entry.items()): entry for entry in entries}.values())


def _get_quest_name(quest_li: Tag) -> str:
    # Prefer the quest name from the link URL so capitalization and spaces are preserved.
    def _name_from_href(href: str) -> str | None:
        if not href:
            return None
        path = urlparse(href).path
        if not path:
            return None
        last_segment = path.rstrip("/").split("/")[-1]
        if not last_segment:
            return None
        return unquote(last_segment).replace("_", " ")

    if quest_link := quest_li.find("a", recursive=False):
        quest_name = _name_from_href(quest_link.get("href", ""))
        return quest_name or quest_link.get_text(strip=True)
    if quest_link := quest_li.find("a"):
        quest_name = _name_from_href(quest_link.get("href", ""))
        return quest_name or quest_link.get_text(strip=True)
    return quest_li.get_text(strip=True)


def _parse_quest_list(
    ul: Tag, parent_name: str, include_order_index: bool
) -> list[QuestRecord]:
    quests: list[QuestRecord] = []

    for index, quest_li in enumerate(ul.find_all("li", recursive=False)):
        nested_quest_list = quest_li.find("ul", recursive=False)
        if nested_quest_list:
            nested_quest_list.extract()

        quest_name = _get_quest_name(quest_li)
        quest_type = "series" if nested_quest_list else "single"

        current: QuestRecord = {
            "name": quest_name,
            "type": quest_type,
            "parent": parent_name,
            "order_index": index if include_order_index else 0,
        }
        quests.append(current)

        if nested_quest_list:
            quests.extend(
                _parse_quest_list(
                    nested_quest_list,
                    parent_name=quest_name,
                    include_order_index=True,
                )
            )

    return quests


def _normalize_world_quests(world_quests: list[QuestRecord]) -> list[QuestRecord]:
    unique_quests = _remove_duplicates(world_quests)

    filtered_quests = [
        quest
        for quest in unique_quests
        if not any(
            remove_str in str(quest.get("name", ""))
            for remove_str in REMOVE_QUEST_SUBSTRINGS
        )
    ]

    filtered_quests.sort(key=lambda quest: str(quest.get("name", "")))
    return filtered_quests


def _get_regions(html: BeautifulSoup) -> list[str]:
    regions: list[str] = []

    region_list = html.find("ul")
    if region_list:
        for region in region_list.find_all("li", recursive=False):
            if "toclevel-2" in region.get("class", []):  # pyright: ignore
                continue

            if toc_number := region.find("span", class_="tocnumber"):
                toc_number.decompose()

            for nested_ul in region.find_all("ul"):
                nested_ul.decompose()

            regions.append(region.get_text(strip=True))

    if "Adventure Rank Ascension" in regions:
        regions.remove("Adventure Rank Ascension")

    return regions


def find_world_quests_for_region(region_name: str, html: BeautifulSoup) -> list[QuestRecord]:
    region_header = html.find(
        lambda tag: tag.name in ["h2", "h3"] and tag.get_text(strip=True) == region_name
    )

    if not region_header:
        print(f"Region '{region_name}' not found in HTML.")
        return []

    # Collect quests from ul siblings until the next h2 header marks a new region.
    world_quests: list[QuestRecord] = []
    for sibling in region_header.find_next_siblings():
        if sibling.name == "h2":
            break  # Stop if we reach the next region header
        if sibling.name != "ul":
            continue

        world_quests.extend(
            _parse_quest_list(
                sibling,
                parent_name=region_name,
                include_order_index=False,
            )
        )

    return _normalize_world_quests(world_quests)


def parse_world_quest_list(raw_html: str) -> list[QuestRecord]:
    result: list[QuestRecord] = []

    html = BeautifulSoup(raw_html, "lxml")
    regions = _get_regions(html)

    for index, region in enumerate(regions):
        result.append(
            {
                "parent": None,
                "name": region,
                "type": "region",
                "order_index": index,
            }
        )
        world_quests = find_world_quests_for_region(region, html)
        result.extend(world_quests)

    return _remove_duplicates(result)
