from enum import Enum
from typing import Optional, List, cast
from src.manager.m_quest_data import DataManager
from src.quest_types import QuestDisplayRecord


class QuestCompletionState(Enum):
    COMPLETED = "Completed"
    IN_PROGRESS = "In-Progress"
    INCOMPLETE = "Incomplete"


FILTER_MAP = {
    QuestCompletionState.COMPLETED: {QuestCompletionState.COMPLETED},
    QuestCompletionState.IN_PROGRESS: {QuestCompletionState.IN_PROGRESS},
    QuestCompletionState.INCOMPLETE: {
        QuestCompletionState.INCOMPLETE,
        QuestCompletionState.IN_PROGRESS,
    },
}


class WorldQuestCompletion:
    """Service for computing and updating world quest completion state."""

    def __init__(self, data_manager: DataManager):
        """Initialize the completion service with a data manager."""
        self.data_manager = data_manager

    # region Quest Completion Management

    def get_completion_state(self, quest_name: str) -> QuestCompletionState:
        """Get the completion state of a quest.

        For single quests, this is simply whether the quest is marked completed or not.

        For series quests, this is determined by the completion states of its subquests:
            - If all subquests are completed, the series is `Completed`
            - If some (but not all) subquests are completed, the series is `In-Progress`
            - If no subquests are completed, the series is `Incomplete`
        """
        if self.data_manager.is_completed(quest_name):
            return QuestCompletionState.COMPLETED

        # Series completion depends on the full descendant tree, not just direct children.
        subquests = self.data_manager.get_all_series_subquest_names(
            quest_name, recursive=True
        )

        if subquests:
            completed_count = sum(
                1 for subquest in subquests if self.data_manager.is_completed(subquest)
            )
            if completed_count == len(subquests):
                return QuestCompletionState.COMPLETED
            if completed_count > 0:
                return QuestCompletionState.IN_PROGRESS

        return QuestCompletionState.INCOMPLETE

    def set_completion_state(
        self,
        quest_name: str,
        set_completed: bool,
        series_mark_confirm: bool = True,
    ) -> None:
        """Set the completion state of a quest, adding or removing it from the completion data as needed."""

        def _set_completed(quest_name: str, set_completed: bool) -> None:
            """Helper to set a single quest's completion state."""
            is_currently_completed = self.data_manager.is_completed(quest_name)
            
            if set_completed and not is_currently_completed:
                self.data_manager.set_completed(quest_name, True)
            elif not set_completed and is_currently_completed:
                self.data_manager.set_completed(quest_name, False)

        # Check that quest_name is valid and get the quest entry and region entry
        quest_entry = self.data_manager.get_quest_data(quest_name)
        if not quest_entry:
            raise ValueError(f"Quest '{quest_name}' not found in world quest data.")

        quest_type = str(quest_entry.get("type", "")).lower()

        if quest_type == "region":
            raise ValueError(f"Cannot set completion state for region '{quest_name}'.")

        if quest_type == "single":
            _set_completed(quest_name, set_completed)
            self.data_manager.save_data()
            return

        if quest_type == "series":
            # Get all subquests in the series, including nested ones
            subquests = self.data_manager.get_all_series_subquest_names(
                quest_name, recursive=True
            )
            subquest_count = len(subquests)

            confirmed = (
                series_mark_confirm
                if isinstance(series_mark_confirm, bool)
                else series_mark_confirm(
                    subquest_count
                )  # Pass the number of subquests to the confirmation callback if it's a callable
            )

            if confirmed:
                for subquest in subquests:
                    _set_completed(subquest, set_completed)

        self.data_manager.save_data()

    # endregion
    # region Listbox Data Retrieval
    def get_filtered_series_subquest_data(
        self,
        parent_name: str,
        completion_filter: Optional[QuestCompletionState] = None,
    ) -> List[QuestDisplayRecord]:
        """Return data for a series' child quests, applying the selected completion filter."""
        children = self.data_manager.get_series_subquest_data(
            parent_name, recursive=False, ordered=True
        )

        allowed_states = FILTER_MAP.get(completion_filter)  # pyright: ignore[reportArgumentType]
        rows: List[QuestDisplayRecord] = []
        for quest in children:
            name = quest.get("name")
            if not name:
                continue

            state = self.get_completion_state(name)

            if allowed_states is not None and state not in allowed_states:
                continue

            row = cast(QuestDisplayRecord, dict(quest))
            row["completed_state"] = state
            rows.append(row)

        return rows

    # endregion
