from __future__ import annotations

import pydantic
import pytest

from gsz.sr import act


def test_mission_info_without_sub_mission_list() -> None:
    """新数据的 MissionInfo 已不带 SubMissionList，解析不应失败。"""
    info = act.model.MissionInfo.model_validate(
        {
            "MainMissionID": 5000423,
            "StartSubMissionList": [500042301],
            "FinishSubMissionList": [500042308],
        }
    )
    assert info.sub_mission_list is None
    assert info.start_sub_mission_list == [500042301]
    assert info.finish_sub_mission_list == [500042308]


def test_mission_info_with_sub_mission_list() -> None:
    """老数据仍然走 SubMissionList，并接受 4.x 新增字段。"""
    info = act.model.MissionInfo.model_validate(
        {
            "MainMissionID": 1000101,
            "StartSubMissionList": [100010101],
            "FinishSubMissionList": [100010102],
            "SubMissionRelationList": [
                {"MonitorSubMissionID": 100010101, "MonitoredSubMissionIDList": [100010102]}
            ],
            "SubMissionList": [
                {
                    "ID": 100010101,
                    "MainMissionID": 1000101,
                    "Progress": 1,
                    "MissionJsonPath": "Config/Level/Mission/1000101/Mission_100010101.json",
                    "TakeParamStrList": ["x"],
                    "TakePriority": 2,
                    "FixTransferRotation": True,
                    "CustomValueList": ["OldValue_0", 1],
                }
            ],
        }
    )
    assert info.sub_mission_list is not None
    assert [sub.id for sub in info.sub_mission_list] == [100010101]
    assert info.sub_mission_relation_list is not None
    assert info.sub_mission_relation_list[0].monitored_sub_mission_id_list == [100010102]
    sub = info.sub_mission_list[0]
    assert sub.take_param_str_list == ["x"]
    assert sub.take_priority == 2
    assert sub.fix_transfer_rotation is True
    assert sub.custom_value_list == ["OldValue_0", 1]


def test_mission_info_ignores_unknown_keys() -> None:
    """4.x 持续新增键时不应整份配置解析失败。"""
    info = act.model.MissionInfo.model_validate(
        {
            "MainMissionID": 1040116,
            "StartSubMissionList": [],
            "FinishSubMissionList": [],
            "MissionCustomValueGroupConfigPack": {},
            "SomeFutureField": [1, 2, 3],
        }
    )
    assert info.main_mission_id == 1040116


def test_mission_info_requires_main_mission_id() -> None:
    """缺 SubMissionList 不再报错，但缺 MainMissionID 仍应报错。"""
    with pytest.raises(pydantic.ValidationError):
        act.model.MissionInfo.model_validate({"StartSubMissionList": [], "FinishSubMissionList": []})
