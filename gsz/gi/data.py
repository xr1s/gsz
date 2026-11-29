from __future__ import annotations

import enum
import functools
import pathlib
import typing

import jinja2
import pydantic

from ..core import Table, load_rows
from ..format import GENSHIN_IMPACT, Formatter, MediaWikiRenderer, PlainRenderer
from . import view

if typing.TYPE_CHECKING:
    from .excel import Text


ABBR_WORDS = {"cg"}


def file_name_generator(attr_name: str) -> str:
    return "".join(word.upper() if word in ABBR_WORDS else word.capitalize() for word in attr_name.split("_"))


class Language(enum.Enum):
    CHS = "CHS"
    """简体中文"""
    CHT = "CHT"
    """繁体中文"""
    DE = "DE"
    """德文"""
    EN = "EN"
    """英文"""
    ES = "ES"
    """西班牙文"""
    FR = "FR"
    """法文"""
    ID = "ID"
    """印尼文"""
    JP = "JP"
    """日文"""
    KR = "KR"
    """韩文"""
    PT = "PT"
    """葡萄牙文"""
    RU = "RU"
    """俄文"""
    TH = "TH"
    """泰文"""
    VI = "VI"
    """越文"""

    def candidates(self) -> list[str]:
        if self == self.CHS:
            return ["CN", "CHS"]
        return [self.value]


@typing.final
class GameData:
    def __init__(self, base: str | pathlib.Path, *, language: Language = Language.CHS):
        self.base: pathlib.Path = pathlib.Path(base)
        self.__default_language: Language = language
        self.__text_map: dict[Language, dict[int, str]] = {}

    def table_file_name(self, attr_name: str) -> str:
        return file_name_generator(attr_name)

    def load_table(self, model: type[typing.Any], file_name: str) -> list[typing.Any]:
        path = self.base / "ExcelBinOutput" / f"{file_name}ExcelConfigData.json"
        if not path.exists():
            return []
        return load_rows(model, path)

    def __load_text_map(self, language: Language) -> dict[int, str]:
        candidates = iter(language.candidates())
        text_map_path = self.base / "TextMap" / f"TextMap{next(candidates)}.json"
        while not text_map_path.exists():
            text_map_path: pathlib.Path = self.base / "TextMap" / f"TextMap{next(candidates)}.json"
        text_map = text_map_path.read_bytes()
        return pydantic.TypeAdapter(dict[int, str]).validate_json(text_map)

    def text(self, key: Text, *, language: Language | None = None) -> str:
        language = language or Language.CHS
        if language not in self.__text_map:
            text_map = self.__load_text_map(language)
            self.__text_map[language] = text_map
        else:
            text_map = self.__text_map[language]
        return text_map.get(key, "")

    @functools.cached_property
    def _plain_formatter(self) -> Formatter:
        return Formatter(PlainRenderer(), dialect=GENSHIN_IMPACT)

    @functools.cached_property
    def _mw_formatter(self) -> Formatter:
        return Formatter(MediaWikiRenderer(), dialect=GENSHIN_IMPACT)

    @functools.cached_property
    def _mw_pretty_formatter(self) -> Formatter:
        return Formatter(MediaWikiRenderer(pretty=True), dialect=GENSHIN_IMPACT)

    @functools.cached_property
    def _template_environment(self) -> jinja2.Environment:
        self_path = pathlib.Path(__file__)
        templates_path = self_path.parent / "templates"
        env = jinja2.Environment(
            block_start_string="<%",
            block_end_string="%>",
            variable_start_string="${",
            variable_end_string="}",
            comment_start_string="%",
            comment_end_string="\n",
            loader=jinja2.FileSystemLoader(templates_path),
        )
        env.filters.update(
            gszformat=self._mw_formatter.format,
            gszformat_pretty=self._mw_pretty_formatter.format,
            zip=zip,  # pyright: ignore[reportArgumentType]
        )
        return env

    ######## avatar ########
    avatar = Table(view.Avatar)
    """角色"""
    avatar_skill = Table(view.AvatarSkill)
    """角色技能"""
    avatar_skill_depot = Table(view.AvatarSkillDepot)
    """角色技能组"""

    ######## npc ########
    npc = Table(view.Npc)
    """NPC"""
