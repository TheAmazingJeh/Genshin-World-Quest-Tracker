from pathlib import Path
from typing import Optional, List, cast

from src.manager.m_base import Manager
from src.quest_types import QuestRecord


class DataManager(Manager):
    """JSON-only data manager for quest files stored in a directory."""

    # region Constants

    FILENAME_COMPLETION = "world_quests_complete.json"
    FILENAME_WORLD_QUESTS = "world_quests.json"
    REQUIRED_DATA_SUBDIRS = ("raw",)

    # endregion Constants
    # region Initialization

    def __init__(
        self,
        data_dir: Optional[Path] = None,
        allow_missing_world_quest_data: bool = False,
    ):
        """Initialize the data manager.

        Args:
            data_dir: Path to the directory containing quest JSON files.
            allow_missing_world_quest_data: Whether to allow startup when world quest data is missing.

        The path is stored as a pathlib.Path.
        """
        self.data_dir = Path.cwd() if data_dir is None else Path(data_dir)

        self.WORLD_QUEST_PATH = self.data_dir / self.FILENAME_WORLD_QUESTS
        self.COMPLETION_PATH = self.data_dir / self.FILENAME_COMPLETION

        self.completion_data: List[str] = []
        self.world_quests: List[QuestRecord] = []

        self._ensure_runtime_layout()

        if not self.is_world_quest_data_valid() and not allow_missing_world_quest_data:
            raise ValueError(
                "World quest data is invalid or missing. Please download the world quest data before launching the application."
            )
        if not self.is_completion_data_valid():
            if self.COMPLETION_PATH.exists():
                raise ValueError(
                    "Completion data is invalid. Please repair the completion data or delete the completion file to reset it."
                )
            self.save_json(self.COMPLETION_PATH, [])

        if self.is_world_quest_data_valid():
            self.world_quests = cast(List[QuestRecord], self.load_json_list(self.WORLD_QUEST_PATH))
        else:
            self.world_quests = []

        self.completion_data = self.load_json_list(self.COMPLETION_PATH)

    # endregion Initialization
    # region Data Validation, Loading, and Saving

    def _ensure_runtime_layout(self) -> None:
        """Ensure required runtime folders exist for first setup and later launches."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        for dirname in self.REQUIRED_DATA_SUBDIRS:
            (self.data_dir / dirname).mkdir(parents=True, exist_ok=True)

    def is_world_quest_data_valid(self) -> bool:
        REQUIRED_FIELDS = {
            "name": str,
            "type": str,
            "order_index": int,
        }

        OPTIONAL_FIELDS = {
            "parent": str,
        }

        VALID_TYPES = {"region", "series", "single"}

        def is_valid_entry(entry):
            """Validate a single quest entry against required fields, optional fields, and valid types."""
            if not isinstance(entry, dict):
                return False

            for field, typ in REQUIRED_FIELDS.items():
                if not isinstance(entry.get(field), typ):
                    return False

            if entry["type"] not in VALID_TYPES:
                return False

            for field, typ in OPTIONAL_FIELDS.items():
                val = entry.get(field)
                if val is not None and not isinstance(val, typ):
                    return False

            return True

        if not self.WORLD_QUEST_PATH.exists():
            return False

        try:
            data = self.load_json_list(self.WORLD_QUEST_PATH)
            for entry in data:
                if not is_valid_entry(entry):
                    return False

        except ValueError:
            return False

        return True

    def is_completion_data_valid(self) -> bool:
        """Validate completion data by ensuring it's a list of non-empty strings that match quest names in the world quest data."""
        if not self.COMPLETION_PATH.exists():
            return False

        try:
            data = self.load_json_list(self.COMPLETION_PATH)
            if not isinstance(data, list):
                return False

            for item in data:
                if not isinstance(item, str) or not item.strip():
                    return False

        except ValueError:
            return False

        return True

    def reload_data(self) -> None:
        """Reload the world quest data and completion data from their respective JSON files."""
        self.world_quests = cast(List[QuestRecord], self.load_json_list(self.WORLD_QUEST_PATH))
        self.completion_data = self.load_json_list(self.COMPLETION_PATH)

    def save_data(self) -> None:
        """Save all data back to their respective JSON files."""
        self.save_json(self.COMPLETION_PATH, self.completion_data)

    # endregion Data Validation, Loading, and Saving
    # region Completion Data Management
    
    def is_completed(self, quest_name: str) -> bool:
        """Check if a quest is marked completed in the completion data.

        Note that only individual quests are tracked in the completion data, and status
        of series and regions is determined by their subquests.
        """
        return quest_name in self.completion_data
    
    def set_completed(self, quest_name: str, completed: bool) -> None:
        """Set a quest as completed or not completed in the completion data."""
        is_currently_completed = self.is_completed(quest_name)

        if completed and not is_currently_completed:
            self.completion_data.append(quest_name)
        elif not completed and is_currently_completed:
            self.completion_data.remove(quest_name)

    # endregion Completion Data Management
    # region Quest Data Management

    def _find_quest(self, quest_name: str) -> Optional[QuestRecord]:
        """Return the first quest entry matching the provided quest name."""
        for quest in self.world_quests:
            if quest.get("name") == quest_name:
                return quest
        return None

    def _get_order_index(self, quest: QuestRecord) -> int:
        """Helper to get the order index of a quest."""
        order_index = quest.get("order_index")
        if isinstance(order_index, int):
            return order_index
        return 0

    def get_all_quest_names(self) -> List[str]:
        """Get a list of all quest names present in the world quest data."""
        return [
            str(quest.get("name", ""))
            for quest in self.world_quests
            if str(quest.get("type", "")).lower() != "region" and quest.get("name")
        ]

    def get_quest_data(self, quest_name: str) -> QuestRecord:
        """Return the quest entry matching the provided quest name, or raise an error if not found."""
        quest = self._find_quest(quest_name)
        if not quest:
            raise ValueError(f"Quest '{quest_name}' not found in world quest data.")
        return quest

    def get_regions(self) -> List[str]:
        """Get a list of all region names present in the world quests data."""
        region_entries = [
            entry for entry in self.world_quests if entry.get("type") == "region"
        ]

        region_entries.sort(
            key=lambda entry: (
                self._get_order_index(entry),
                str(entry.get("name", "")).lower(),
            )
        )

        return [
            str(entry.get("name", "")) for entry in region_entries if entry.get("name")
        ]

    def _dedupe_names(self, names: List[str]) -> List[str]:
        """Deduplicate quest names while preserving order."""
        seen: set[str] = set()
        deduped: List[str] = []
        for name in names:
            if name not in seen:
                seen.add(name)
                deduped.append(name)
        return deduped

    def _dedupe_quest_records(self, records: List[QuestRecord]) -> List[QuestRecord]:
        """Deduplicate quest records by name while preserving order."""
        seen: set[str] = set()
        deduped: List[QuestRecord] = []
        for record in records:
            name = str(record.get("name", ""))
            if name and name not in seen:
                seen.add(name)
                deduped.append(record)
        return deduped

    def get_all_series_subquest_names(
        self, series_name: str, recursive: bool = False, ordered: bool = False
    ) -> List[str]:
        """Get a list of all subquests belonging to a series."""
        subquests = []
        for quest in self.world_quests:
            if quest.get("type") == "single" and quest.get("parent") == series_name:
                subquests.append(quest["name"])
            elif (
                recursive
                and quest.get("type") == "series"
                and quest.get("parent") == series_name
            ):
                # Keep walking nested series so completion changes can cascade through the whole chain.
                subquests.extend(
                    self.get_all_series_subquest_names(quest["name"], recursive=True)
                )

        subquests = self._dedupe_names(subquests)

        if ordered:
            # Missing order_index values fall back to 0, and name keeps the order stable for ties.
            subquests.sort(
                key=lambda name: (
                    self._get_order_index(quest)
                    if (quest := self._find_quest(name))
                    else 0,
                    str(name).lower(),
                )
            )

        return subquests

    def get_series_subquest_data(
        self, parent_name: str, recursive: bool = False, ordered: bool = False
    ) -> List[QuestRecord]:
        """Return quest entries (dicts) for all subquests belonging to a series.

        Uses direct parent links so series rows and single quests can be ordered together.
        """
        children: List[QuestRecord] = []
        for quest in self.world_quests:
            if quest.get("parent") != parent_name:
                continue

            quest_type = str(quest.get("type", "")).lower()
            if quest_type == "region":
                continue

            children.append(quest)

            if recursive and quest_type == "series":
                children.extend(
                    self.get_series_subquest_data(
                        quest["name"], recursive=True, ordered=False
                    )
                )

        children = self._dedupe_quest_records(children)

        if ordered:
            children.sort(
                key=lambda quest: (
                    0 if str(quest.get("type", "")).lower() == "series" else 1,
                    self._get_order_index(quest),
                    str(quest.get("name", "")).lower(),
                )
            )

        return children

    # endregion
