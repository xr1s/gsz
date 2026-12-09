from __future__ import annotations

import pytest

from gsz.sr import excel


def test_reward_data_accepts_rank_above_one() -> None:
    """4.x 的 RewardID 2001919 有 Rank_1 = 5（4 星光锥的叠影数）。

    模型的 rank/level 曾写成 Literal[1]，这行数据会让整张 RewardData 表校验失败，
    game.reward_data 的任何查询都会抛 TableLoadError。
    """
    reward = excel.RewardData.model_validate(
        {"RewardID": 2001919, "ItemID_1": 22009, "Count_1": 1, "Level_1": 1, "Rank_1": 5}
    )
    assert reward.rank == [5]
    assert reward.level == [1]
    assert reward.model_dump()["Rank_1"] == 5


def test_reward_data_keeps_rank_when_serialized() -> None:
    reward = excel.RewardData.model_validate(
        {"RewardID": 1, "Hcoin": 10, "ItemID_1": 2, "Count_1": 5000, "Rank_1": 3}
    )
    dumped = reward.model_dump()
    assert dumped == {"RewardID": 1, "Hcoin": 10, "ItemID_1": 2, "Count_1": 5000, "Rank_1": 3}
