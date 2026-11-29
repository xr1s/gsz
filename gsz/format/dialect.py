from __future__ import annotations

import dataclasses
import typing

if typing.TYPE_CHECKING:
    import collections.abc


@dataclasses.dataclass(frozen=True, kw_only=True)
class Dialect:
    """某个游戏 TextMap 的语法和约定"""

    name: str
    nickname: str
    """`{NICKNAME}` 的替换文本"""
    hash_params: bool = False
    """`#1` `#2[i]` `#3[f1]%` 是否表示格式化参数"""
    backslash_newline: bool = False
    """两个字符的 `\\n` 是否表示换行"""
    dollar_references: bool = False
    """`$[K3]` `${[GCG_TOKEN_COUNTER]}` 是否表示运行时引用"""
    hash_prefix: bool = False
    """
    开头的 `#` 是否表示文本中含有 `hash_prefix_variables` 中的变量

    开头的 `#` 本身会被去掉。没有该前缀时，`hash_prefix_variables` 中的变量原样保留。
    """
    hash_prefix_variables: frozenset[str] = frozenset()
    removed_suffixes: tuple[str, ...] = ()
    """附加在文本末尾、不会显示的标记"""
    paired_variables: collections.abc.Mapping[str, str] = dataclasses.field(default_factory=dict[str, str])
    """成对花括号变量，开始变量名到结束变量名的映射"""


STAR_RAIL = Dialect(
    name="sr",
    nickname="开拓者",
    hash_params=True,
    backslash_newline=True,
    paired_variables={"RUBY_B": "RUBY_E"},
)

GENSHIN_IMPACT = Dialect(
    name="gi",
    nickname="旅行者",
    backslash_newline=True,
    dollar_references=True,
    hash_prefix=True,
    hash_prefix_variables=frozenset(
        {
            "ABYSSWAR",
            "F",
            "FIREWORK_REFORM",
            "M",
            "MATEAVATAR",
            "NICKNAME",
            "NON_BREAK_SPACE",
            "PLATFORM",
            "PLAYERAVATAR",
            "REALNAME",
            "REGEX",
            "SPACE",
            "TMPVALUE",
            "WORLDLEVEL",
        }
    ),
    # 未上线的内部文本标记，如「(test)C级别开车用$UNRELEASED$HIDDEN」
    removed_suffixes=("$HIDDEN", "$UNRELEASED"),
    paired_variables={"LINK": "/LINK"},
)

ZENLESS_ZONE_ZERO = Dialect(
    name="zzz",
    nickname="绳匠",
)
