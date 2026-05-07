from typing import Literal, TypedDict

QuestType = Literal["region", "series", "single"]


class QuestRecord(TypedDict):
    parent: str | None
    name: str
    type: QuestType
    order_index: int


class QuestDisplayRecord(QuestRecord, total=False):
    completed_state: object
