from typing import Optional

from src.manager.m_quest_data import DataManager


class WorldQuestNavigation:
    def __init__(self, data_manager: DataManager):
        self.data_manager = data_manager

    def set_region(
        self,
        current_region: Optional[str],
        current_parent: Optional[str],
        region_name: Optional[str],
    ) -> tuple[Optional[str], Optional[str], bool]:
        if region_name == current_region and current_parent == region_name:
            return current_region, current_parent, False

        if region_name is not None and region_name not in self.data_manager.get_regions():
            raise ValueError(f"The region '{region_name}' does not exist.")

        return region_name, region_name, True

    def build_active_path(
        self, current_parent: Optional[str], current_region: Optional[str]
    ) -> list[str]:
        if not current_parent:
            return []

        path_parts: list[str] = []
        node_name: Optional[str] = current_parent
        while node_name:
            path_parts.append(node_name)
            try:
                node = self.data_manager.get_quest_data(node_name)
            except ValueError:
                break

            parent_name = node.get("parent")
            node_name = str(parent_name) if parent_name is not None else None

        path_parts.reverse()
        if current_region and path_parts and path_parts[0] == current_region:
            path_parts = path_parts[1:]

        return path_parts

    def navigate_down(
        self,
        current_region: Optional[str],
        current_parent: Optional[str],
        selected_name: str,
        selected_type: str,
    ) -> tuple[Optional[str], Optional[str], bool]:
        if selected_type == "region":
            return selected_name, selected_name, True

        if selected_type == "series":
            return current_region, selected_name, True

        return current_region, current_parent, False

    def navigate_up(
        self,
        current_region: Optional[str],
        current_parent: Optional[str],
    ) -> tuple[Optional[str], Optional[str], Optional[str], bool]:
        if not current_parent:
            return current_region, current_parent, None, False

        previous_container = current_parent

        try:
            current_entry = self.data_manager.get_quest_data(current_parent)
        except ValueError:
            return None, None, previous_container, True

        parent_name = current_entry.get("parent")

        if parent_name is None:
            return None, None, previous_container, True

        new_parent = str(parent_name)
        new_region = current_region

        try:
            parent_entry = self.data_manager.get_quest_data(new_parent)
            if str(parent_entry.get("type", "")).lower() == "region":
                new_region = new_parent
        except ValueError:
            pass

        return new_region, new_parent, previous_container, False

    def resolve_region_for_parent(self, parent_name: str) -> Optional[str]:
        trace_name: Optional[str] = parent_name
        while trace_name:
            try:
                trace_entry = self.data_manager.get_quest_data(trace_name)
            except ValueError:
                break

            if str(trace_entry.get("type", "")).lower() == "region":
                return trace_name

            next_parent = trace_entry.get("parent")
            trace_name = str(next_parent) if next_parent is not None else None

        return None
