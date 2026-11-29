from __future__ import annotations

import dataclasses
import typing

import pytest
import typing_extensions

from gsz.core.table import BoundChain, BoundIndex, BoundTable, Chain, Index, Table, TableLoadError, tables_of

if typing.TYPE_CHECKING:
    import collections.abc


@dataclasses.dataclass(frozen=True)
class Achievement:
    id: int
    series_id: int

    @property
    def key(self) -> int:
        return self.id


@dataclasses.dataclass(frozen=True)
class Tag:
    id: str

    @property
    def key(self) -> str:
        return self.id


@dataclasses.dataclass(frozen=True)
class Skill:
    avatar_id: int
    level: int

    @property
    def key(self) -> tuple[int, int]:
        return (self.avatar_id, self.level)


E = typing.TypeVar("E")


class View(typing.Generic[E]):
    def __init__(self, game: FakeGameData, excel: E):
        self._game: FakeGameData = game
        self._excel: E = excel


class AchievementView(View[Achievement]):
    Excel: typing.Final = Achievement

    @property
    def series_id(self) -> int:
        return self._excel.series_id


class TagView(View[Tag]):
    Excel: typing.Final = Tag


class SkillView(View[Skill]):
    Excel: typing.Final = Skill


ROWS: dict[str, list[object]] = {
    "AchievementData": [Achievement(1, 10), Achievement(2, 10), Achievement(3, 20)],
    "AchievementDataExtra": [Achievement(4, 20)],
    "Tag": [Tag("a"), Tag("b")],
    "SkillConfig": [Skill(1, 1), Skill(1, 2), Skill(2, 1)],
}


@typing.final
class FakeGameData:
    def __init__(self) -> None:
        self.loaded: list[str] = []

    def load_table(self, model: type[typing.Any], file_name: str) -> collections.abc.Sequence[typing.Any]:
        self.loaded.append(file_name)
        if file_name == "Broken":
            raise ValueError(file_name)
        return [row for row in ROWS.get(file_name, []) if isinstance(row, model)]

    def table_file_name(self, attr_name: str) -> str:
        return "".join(word.capitalize() for word in attr_name.split("_"))

    achievement_data = Table(AchievementView)
    """成就"""
    achievement_data_extra = Table(AchievementView, "AchievementDataExtra")
    tag = Table(TagView)
    skill_config = Table(SkillView)
    missing = Table(AchievementView)
    broken = Table(AchievementView, "Broken")
    achievement_by_ids = Index(achievement_data, keys=lambda a: (a.series_id, a.series_id + 1))
    achievement_all = Chain(achievement_data, achievement_data_extra)
    achievement_all_by_series = Index(achievement_all, key=lambda a: a.series_id)
    achievement_by_series = Index(achievement_data, achievement_data_extra, key=lambda a: a.series_id)
    achievement_odd = Index(achievement_data, key=lambda a: a.series_id if a._excel.id % 2 else None)  # pyright: ignore[reportPrivateUsage]


def test_types() -> None:
    game = FakeGameData()
    _ = typing_extensions.assert_type(game.achievement_data, BoundTable[int, AchievementView])
    _ = typing_extensions.assert_type(game.tag, BoundTable[str, TagView])
    _ = typing_extensions.assert_type(game.skill_config, BoundTable[tuple[int, int], SkillView])
    _ = typing_extensions.assert_type(game.achievement_by_series, BoundIndex[int, AchievementView])
    _ = typing_extensions.assert_type(FakeGameData.achievement_data, Table[int, AchievementView])


def test_get() -> None:
    game = FakeGameData()
    achievement = game.achievement_data.get(2)
    assert achievement is not None
    assert achievement.series_id == 10
    assert game.achievement_data.get(99) is None
    assert game.achievement_data[3].series_id == 20
    with pytest.raises(KeyError):
        _ = game.achievement_data[99]
    assert 1 in game.achievement_data
    assert len(game.achievement_data) == 3
    assert [a._excel.id for a in game.achievement_data.all()] == [1, 2, 3]  # pyright: ignore[reportPrivateUsage]
    assert [a._excel.id for a in game.achievement_data.get_many([3, 1])] == [3, 1]  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(KeyError):
        _ = game.achievement_data.get_many([1, 99])
    tag = game.tag.get("a")
    assert tag is not None
    assert tag._excel == Tag("a")  # pyright: ignore[reportPrivateUsage]


def test_file_name_and_lazy_load() -> None:
    game = FakeGameData()
    assert game.loaded == []
    _ = game.achievement_data.get(1)
    _ = game.achievement_data.get(2)
    _ = game.achievement_data_extra.get(4)
    assert game.loaded == ["AchievementData", "AchievementDataExtra"]
    assert list(game.missing.all()) == []


def test_instances_are_isolated() -> None:
    first, second = FakeGameData(), FakeGameData()
    _ = first.achievement_data.get(1)
    assert second.loaded == []
    assert first.achievement_data is not second.achievement_data


def test_group() -> None:
    game = FakeGameData()
    assert [s._excel.level for s in game.skill_config.group(1)] == [1, 2]  # pyright: ignore[reportPrivateUsage]
    assert game.skill_config.group(99) == []
    skill = game.skill_config.get((2, 1))
    assert skill is not None


def test_index() -> None:
    game = FakeGameData()
    ids = [a._excel.id for a in game.achievement_by_series.get(20)]  # pyright: ignore[reportPrivateUsage]
    assert ids == [3, 4]
    assert game.achievement_by_series.get(99) == []
    first = game.achievement_by_series.first(10)
    assert first is not None
    assert first._excel.id == 1  # pyright: ignore[reportPrivateUsage]
    assert [a._excel.id for a in game.achievement_odd.get(10)] == [1]  # pyright: ignore[reportPrivateUsage]
    assert [a._excel.id for a in game.achievement_odd.get(20)] == [3]  # pyright: ignore[reportPrivateUsage]
    assert game.loaded.count("AchievementData") == 1


def test_registry() -> None:
    assert list(tables_of(FakeGameData)) == [
        "achievement_data",
        "achievement_data_extra",
        "tag",
        "skill_config",
        "missing",
        "broken",
    ]


def test_chain() -> None:
    game = FakeGameData()
    _ = typing_extensions.assert_type(game.achievement_all, BoundChain[int, AchievementView])
    assert [a._excel.id for a in game.achievement_all.all()] == [1, 2, 3, 4]  # pyright: ignore[reportPrivateUsage]
    assert game.achievement_all[4].series_id == 20
    assert game.achievement_all.get(99) is None
    assert 4 in game.achievement_all
    with pytest.raises(KeyError):
        _ = game.achievement_all[99]
    assert len(game.achievement_all_by_series.get(20)) == 2


def test_load_error_is_cached() -> None:
    game = FakeGameData()
    with pytest.raises(ValueError, match="Broken"):
        _ = game.broken.get(1)
    with pytest.raises(TableLoadError) as info:
        _ = game.broken.get(1)
    assert isinstance(info.value.__cause__, ValueError)
    assert game.loaded.count("Broken") == 1


def test_index_keys() -> None:
    game = FakeGameData()
    _ = typing_extensions.assert_type(game.achievement_by_ids, BoundIndex[int, AchievementView])
    assert [a.series_id for a in game.achievement_by_ids.get(11)] == [10, 10]
    assert [a.series_id for a in game.achievement_by_ids.get(21)] == [20]
