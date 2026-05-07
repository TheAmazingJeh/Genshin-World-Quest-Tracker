from src.data_parsing.wq_control import download_and_parse_world_quest_list

from src.manager.m_quest_data import DataManager


class WorldQuestUpdater:
    def __init__(self, data_manager: DataManager):
        self.data_manager = data_manager

        self.HTML_PATH = self.data_manager.data_dir / "raw" / "world_quests.html"
        self.JSON_PATH = self.data_manager.WORLD_QUEST_PATH

    def update(self) -> None:
        download_and_parse_world_quest_list(
            path=self.JSON_PATH,
            raw_path=self.HTML_PATH,
        )
        self.data_manager.reload_data()

    def refresh(self) -> None:
        for cache_file in (self.HTML_PATH, self.JSON_PATH):
            if cache_file.exists():
                cache_file.unlink()

        self.update()