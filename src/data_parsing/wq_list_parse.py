from bs4 import BeautifulSoup

from src.quest_types import QuestRecord

REMOVE_QUEST_SUBSTRINGS = ("Chapter I", "Tea Party Re-Invitation")


class ParseError(Exception):
    """Used if there is an error parsing data"""


def _remove_duplicates(entries: list[QuestRecord]) -> list[QuestRecord]:
    return list({frozenset(entry.items()): entry for entry in entries}.values())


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


def _get_regions(html: BeautifulSoup) -> dict[str, list[str]]:
    regions: dict[str, list[str]] = {}

    # #toc > ul
    # document.querySelector("#toc > ul")

    table_of_contents = html.find(id="toc")

    if not table_of_contents:
        raise ParseError("Region TOC not found")

    region_list = table_of_contents.select_one("ul")

    if not region_list:
        raise ParseError("Region list not found")

    if region_list:
        for region in region_list.find_all("li", recursive=False):
            sub_regions = region.select("li")

            region_name = region.select_one("span.toctext")

            if not region_name:
                raise ParseError("Region Name not found in contents")

            region_name = region_name.text
            regions[region_name] = [region_name]

            for sub_region in sub_regions:
                sub_region_name = sub_region.select_one("span.toctext")

                if not sub_region_name:
                    raise ParseError("Subregion Name not found in contents")

                sub_region_name = sub_region_name.text
                regions[sub_region_name] = [region_name, sub_region_name]

    if "Adventure Rank Ascension" in regions:
        regions.pop("Adventure Rank Ascension")

    return regions


def find_world_quests_for_region(
    region_name: str, region_path: list[str], html: BeautifulSoup
) -> list[QuestRecord]:

    region_quest_list: list[QuestRecord] = []

    region_table = html.find(id=f"tpt-{region_name}")

    if not region_table:
        raise ParseError(f"Region table for {region_name} not found")

    region_table_body = region_table.select_one("tbody")

    if not region_table_body:
        raise ParseError(f"Region table body for {region_name} not found")

    parent_quest_path = [region_path[0]]
    prev_indent_amount = 0
    prev_quest_name = ""
    # #tpt-Mondstadt > tbody

    sort_index = 0

    for table_row in region_table_body.select("tr"):
        link = table_row.find("a")
        if not link:
            # Ignore as its not a quest entry
            continue

        # Get quest name
        quest_name = link.get("title")
        if not isinstance(quest_name, str) or not quest_name:
            raise ParseError("Quest name not found in link")

        # Check if current entry has a checkbox (if so its markable) :TODO: actually do this
        has_checkbox = bool(table_row.select_one("input"))

        # Count internal td elements used for indentation
        indent_amount = 0
        for td in table_row.find_all("td"):
            if not td.attrs and not td.get_text(strip=True) and not td.contents:
                indent_amount += 1

        if indent_amount == 0:
            parent_quest_path = [region_path[0]]
            # if quest_type == "series":
            #     parent_quest_path.append(quest_name)
        else:
            # If the current indent is less than the previous indent, it means we are exiting a nested quest.
            if indent_amount > prev_indent_amount:
                parent_quest_path.append(prev_quest_name)
                region_quest_list[-1]["type"] = "series"  # This is bad

            elif indent_amount < prev_indent_amount:
                for _ in range(prev_indent_amount - indent_amount):
                    parent_quest_path.pop()

            # If the next
            # if quest_type == "series":
            #     parent_quest_path.append(quest_name)

        parent_name = parent_quest_path[-1]
        prev_indent_amount = indent_amount
        prev_quest_name = quest_name

        current: QuestRecord = {
            "name": quest_name,
            "type": "single",
            "parent": region_path[0] if indent_amount == 0 else parent_name,
            "order_index": sort_index,
        }

        region_quest_list.append(current)
        sort_index += 1

    return _normalize_world_quests(region_quest_list)


def parse_world_quest_list(raw_html: str) -> list[QuestRecord]:
    result: list[QuestRecord] = []

    html = BeautifulSoup(raw_html, "lxml")
    regions = _get_regions(html)

    for index, (region, region_path) in enumerate(regions.items()):
        if len(region_path) == 1:
            result.append(
                QuestRecord(
                    {
                        "parent": None,
                        "name": region,
                        "type": "region",
                        "order_index": index,
                    }
                )
            )

        world_quests = find_world_quests_for_region(region, region_path, html)
        result.extend(world_quests)

    return _remove_duplicates(result)
