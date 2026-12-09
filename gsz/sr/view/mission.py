from __future__ import annotations

import functools
import json
import pathlib
import typing

import pydantic

from .. import excel
from .base import View

if typing.TYPE_CHECKING:
    import collections.abc

    from .. import act
    from ..excel import mission
    from .performance import Performance


class ChronicleConclusion(View[excel.ChronicleConclusion]):
    Excel: typing.Final = excel.ChronicleConclusion

    @functools.cached_property
    def __mission(self) -> MainMission:
        mission = self._game.main_mission.get(self._excel.mission_id)
        assert mission is not None
        return mission

    def mission(self) -> MainMission:
        return MainMission(self._game, self.__mission._excel)

    @functools.cached_property
    def conclusion(self) -> str:
        return self._game.text(self._excel.mission_conclusion)


class MainMission(View[excel.MainMission]):
    Excel: typing.Final = excel.MainMission

    @functools.cached_property
    def name(self) -> str:
        return "" if self._excel.name is None else self._game.text(self._excel.name)

    @property
    def type(self) -> mission.MainType:
        return self._excel.type

    __MISSION_INFO_PATH = "Config/Level/Mission/{main_mission_id}/MissionInfo_{main_mission_id}.json"
    # 新版本把子任务清单从 MissionInfo 更改到了编辑器版 .partial.json 里
    __MISSION_INFO_PARTIAL_PATH = "Config/Level/Mission/{main_mission_id}/MissionInfo_{main_mission_id}.partial.json"

    def __mission_info_path(self, template: str) -> pathlib.Path:
        return self._game.base.joinpath(template.format(main_mission_id=self._excel.main_mission_id))

    @functools.cached_property
    def __sub_mission_ids(self) -> list[int]:
        # 只为了取 SubMission，避免引入 act，因为引入 act 非常耗时，Task 太复杂了
        class ActSubMission(pydantic.BaseModel):
            id: typing.Annotated[int, pydantic.Field(alias="ID")]

        class ActMissionInfo(pydantic.BaseModel):
            sub_mission_list: typing.Annotated[
                list[ActSubMission] | None, pydantic.Field(alias="SubMissionList")
            ] = None

        for template in (MainMission.__MISSION_INFO_PATH, MainMission.__MISSION_INFO_PARTIAL_PATH):
            path = self.__mission_info_path(template)
            if not path.exists():
                continue
            try:
                info = ActMissionInfo.model_validate_json(path.read_bytes())
            except pydantic.ValidationError:
                continue
            ids = [sub.id for sub in info.sub_mission_list or []]
            if ids:
                return ids
        return self.__fallback_sub_mission_ids

    @functools.cached_property
    def __fallback_sub_mission_ids(self) -> list[int]:
        """SubMissionList 完全缺失时的退路：起始子任务在前，其余按表内顺序补齐。"""
        class StartInfo(pydantic.BaseModel):
            start_sub_mission_list: typing.Annotated[list[int], pydantic.Field(alias="StartSubMissionList")] = []

        main_mission_id = self._excel.main_mission_id
        ids: list[int] = []
        path = self.__mission_info_path(MainMission.__MISSION_INFO_PATH)
        if path.exists():
            try:
                info = StartInfo.model_validate_json(path.read_bytes())
            except pydantic.ValidationError:
                info = None
            if info is not None:
                ids.extend(info.start_sub_mission_list)
        seen = set(ids)
        for sub_mission_id in self._game.sub_mission.keys():
            if sub_mission_id // 100 != main_mission_id or sub_mission_id in seen:
                continue
            seen.add(sub_mission_id)
            ids.append(sub_mission_id)
        return ids

    @functools.cached_property
    def __sub_missions(self) -> list[SubMission]:
        return list(filter(None, (self._game.sub_mission.get(sub_id) for sub_id in self.__sub_mission_ids)))

    def sub_missions(self) -> collections.abc.Iterable[SubMission]:
        return (SubMission(self._game, sub._excel) for sub in self.__sub_missions)

    @functools.cached_property
    def __info(self) -> act.model.MissionInfo:
        from .. import act

        main_mission_id = self._excel.main_mission_id
        path = self.__mission_info_path(MainMission.__MISSION_INFO_PATH)
        partial = self.__mission_info_path(MainMission.__MISSION_INFO_PARTIAL_PATH)

        def partial_sub_missions() -> list[act.model.mission.SubMission] | None:
            if not partial.exists():
                return None
            raw = json.loads(partial.read_bytes())
            parsed = []
            for entry in raw.get("SubMissionList") or []:
                try:
                    parsed.append(act.model.mission.SubMission.model_validate(entry))
                except pydantic.ValidationError:
                    # 个别条目带有尚未建模的 4.x 字段时跳过，不影响其余子任务
                    continue
            return parsed

        if not path.exists():
            # 少数任务只有编辑器版配置：用 partial 的子任务清单兜底，别抛 FileNotFoundError
            return act.model.MissionInfo.model_construct(
                main_mission_id=main_mission_id,
                start_sub_mission_list=[],
                finish_sub_mission_list=[],
                sub_mission_list=partial_sub_missions(),
            )
        try:
            info = act.model.MissionInfo.model_validate_json(path.read_bytes())
        except pydantic.ValidationError:
            # 数据里还有没建模的 4.x 字段时，至少把主线 ID / 起止子任务 / 子任务清单取出来
            raw = json.loads(path.read_bytes())
            return act.model.MissionInfo.model_construct(
                main_mission_id=main_mission_id,
                start_sub_mission_list=raw.get("StartSubMissionList") or [],
                finish_sub_mission_list=raw.get("FinishSubMissionList") or [],
                sub_mission_list=partial_sub_missions(),
            )
        if info.sub_mission_list is not None:
            return info
        sub_mission_list = partial_sub_missions()
        if sub_mission_list is None:
            return info
        return info.model_copy(update={"sub_mission_list": sub_mission_list})

    def info(self) -> act.MissionInfo:
        from .. import act

        return act.MissionInfo(self._game, self.__info)


class SubMission(View[excel.SubMission]):
    Excel: typing.Final = excel.SubMission

    @property
    def id(self) -> int:
        return self._excel.id

    @functools.cached_property
    def description(self) -> str | None:
        return None if self._excel.descrption_text is None else self._game.text(self._excel.descrption_text)

    @functools.cached_property
    def target(self) -> str | None:
        return None if self._excel.target_text is None else self._game.text(self._excel.target_text)

    @functools.cached_property
    def __performance(self) -> Performance | None:
        return self._game.performance_e.get(self._excel.sub_mission_id)

    def performance(self) -> Performance | None:
        from .performance import Performance

        return None if self.__performance is None else Performance(self._game, self.__performance._excel)
