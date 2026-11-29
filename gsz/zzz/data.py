from __future__ import annotations

import enum
import functools
import pathlib
import typing

import pydantic

from ..core import Index, Table
from ..format import ZENLESS_ZONE_ZERO, Formatter, MediaWikiRenderer
from . import filecfg, view

ABBR_WORDS = {"npc", "cg"}


def file_name_generator(attr_name: str) -> str:
    return "".join(word.upper() if word in ABBR_WORDS else word.capitalize() for word in attr_name.split("_"))


class Language(enum.Enum):
    CHT = "_CHT"
    DE = "_DE"
    EN = "_EN"
    ES = "_ES"
    FR = "_FR"
    ID = "_ID"
    JA = "_JA"
    KO = "_KO"
    PT = "_PT"
    RU = "_RU"
    TH = "_TH"
    VI = "_VI"


@typing.final
class GameData:
    def __init__(self, base: str | pathlib.Path, *, language: Language | None = None):
        self.base: pathlib.Path = pathlib.Path(base)
        lang = language.value if language is not None else ""
        text_map_path = self.base / "TextMap" / f"TextMap{lang}TemplateTb.json"
        text_map = text_map_path.read_bytes()
        self.__text_map = pydantic.TypeAdapter(dict[str, str]).validate_json(text_map)

    def table_file_name(self, attr_name: str) -> str:
        return file_name_generator(attr_name)

    def load_table(self, model: type[typing.Any], file_name: str) -> list[typing.Any]:
        """
        读取 FileCfg 下的一个数据文件

        具体的结构是一个单字段的 Object，内有一个巨大的 JSON Array
        字段名是混淆过的，见 filecfg.aliases.EXP_FILE_CONFIG

        ```json
        {
            "__exp_FileCfg": [
                {"ID": 1001, "Attr": ""},
                {"ID": 1002, "Attr": ""}
            ]
        }
        ```
        """
        path = self.base / "FileCfg" / f"{file_name}TemplateTb.json"
        if not path.exists():
            return []
        return filecfg.ExpFileCfg[model].model_validate_json(path.read_bytes()).exp_filecfg

    def text(self, text: str) -> str:
        return self.__text_map.get(text, "")

    @functools.cached_property
    def _mw_formatter(self) -> Formatter:
        return Formatter(MediaWikiRenderer(), dialect=ZENLESS_ZONE_ZERO)

    ######## message ########
    directory_config = Table(view.DirectoryConfig)
    """knock knock 联系人介绍"""
    message_config = Table(view.MessageConfig)
    """knock knock 聊天内容"""
    message_group_config = Table(view.MessageGroupConfig)
    """一次 knock knock 聊天"""
    message_config_by_group = Index(message_config, key=lambda message: message.group_id)
    """按聊天分组的聊天内容"""
    message_npc = Table(view.MessageNPC)
    """knock knock 中的非自机角色联系人"""
    message_group_config_by_contact = Index(message_group_config, key=lambda group: group.contact_id)
    """按 NPC 分组的聊天"""

    ######## partner ########
    partner_config = Table(view.PartnerConfig)
    """可能包含 NPC 的联系人"""

    ######## post ########
    inter_knot_config = Table(view.InterKnotConfig)
    """绳网帖子"""
    post_comment_config = Table(view.PostCommentConfig)
    """绳网帖子回复"""
    post_comment_config_by_group = Index(post_comment_config, key=lambda comment: comment.group_id)
    """按帖子分组的回复"""

    ######## quest ########
    quest_config = Table(view.QuestConfig)
    """委托"""
