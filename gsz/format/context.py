from __future__ import annotations

import enum
import typing

import typing_extensions

if typing.TYPE_CHECKING:
    import collections.abc

ParamValue: typing.TypeAlias = "float | str | tuple[float | str, ...]"
"""`Formatter.format` 的参数，元组会格式化为 `/` 分隔的多个值，如不同等级的数值"""


class GenderOrder(enum.Enum):
    """`{F#...}{M#...}` 两段文本的输出顺序"""

    Preserve = 0
    Male = 1
    Female = 2


class GameContext(typing.Protocol):
    """解析部分变量和标签时需要的游戏数据"""

    def extra_effect_names(self) -> collections.abc.Set[str]:
        """星穹铁道效果说明的名称"""
        ...

    def text_join(self, text_join_id: int) -> tuple[int, collections.abc.Sequence[str]] | None:
        """星穹铁道 `{TEXTJOIN#id}` 的默认项下标和所有文本"""
        ...


class NullContext(GameContext):
    @typing_extensions.override
    def extra_effect_names(self) -> collections.abc.Set[str]:
        return frozenset()

    @typing_extensions.override
    def text_join(self, text_join_id: int) -> tuple[int, collections.abc.Sequence[str]] | None:
        return None
