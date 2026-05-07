import requests
from pathlib import Path
from lxml import html


def _clean_html(raw_html: str) -> str:
    tree = html.fromstring(raw_html)

    remove_classes = ["mw-editsection", "custom-tabs"]
    remove_elements = ["h4"]

    for class_name in remove_classes:
        for element in tree.xpath(f"//*[contains(@class, '{class_name}')]"):
            element.getparent().remove(element)

    for tag in remove_elements:
        for element in tree.xpath(f"//{tag}"):
            element.getparent().remove(element)

    return html.tostring(tree, encoding="unicode")  # pyright: ignore[reportReturnType]


def download_world_quest_list(
    download_path: Path,
    url: str = "https://genshin-impact.fandom.com/api.php",
):
    params = {
        "action": "parse",
        "page": "World_Quest/List",
        "prop": "text",
        "format": "json",
        "formatversion": "2",
        "redirects": "1",
    }
    headers = {
        "User-Agent": "GI WQ Tracker/1.0",
        "Accept": "application/json",
    }

    response = requests.get(url, params=params, headers=headers, timeout=30)

    if response.status_code != 200:
        body_preview = response.text[:200].replace("\n", " ")
        raise Exception(
            f"Failed to download data: {response.status_code}. Response preview: {body_preview}"
        )

    try:
        data = response.json()
    except requests.exceptions.JSONDecodeError as exc:
        raise Exception("Received non-JSON response from API endpoint") from exc

    page_html = (data.get("parse") or {}).get("text")
    if not page_html:
        raise Exception("API response did not contain page HTML")

    page_html = _clean_html(page_html)

    download_path.parent.mkdir(parents=True, exist_ok=True)
    with open(download_path, "w", encoding="utf-8") as f:
        f.write(page_html)
