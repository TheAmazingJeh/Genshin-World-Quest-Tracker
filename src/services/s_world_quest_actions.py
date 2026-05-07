from urllib.parse import quote

from src.manager.m_quest_data import DataManager
from src.services.s_world_quest_completion import WorldQuestCompletion


class WorldQuestActions:
    def __init__(self, data_manager: DataManager, completion_service: WorldQuestCompletion):
        self.data_manager = data_manager
        self.completion_service = completion_service

    def get_series_subquest_count(self, quest_name: str) -> int:
        return len(self.data_manager.get_all_series_subquest_names(quest_name, recursive=True))

    def toggle_completion(
        self,
        quest_name: str,
        set_completed: bool,
        series_mark_confirm: bool = True,
    ) -> None:
        self.completion_service.set_completion_state(
            quest_name,
            set_completed=set_completed,
            series_mark_confirm=series_mark_confirm,
        )

    def build_wiki_url(self, quest_name: str) -> str:
        return "https://genshin-impact.fandom.com/wiki/" + quote(quest_name, safe="")
