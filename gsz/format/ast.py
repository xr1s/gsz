"""
TextMap 字符串的语法树

语法分析产生语法节点（`Text` `Newline` `Param` `Element` `Variable` `Expression`），
语义解析再把其中含义已知的部分替换为语义节点（`Gender` `Ruby` `TextJoin` `Image` `Icon` `Link` `Variants`），
渲染器只需把节点映射到各自的输出格式。

非纯文本节点都保留原文，渲染器不支持某种节点时可以原样输出。
"""

from __future__ import annotations

import dataclasses
import typing


@dataclasses.dataclass(frozen=True, slots=True)
class Text:
    value: str


@dataclasses.dataclass(frozen=True, slots=True)
class Newline:
    """换行，可能是真正的换行符，也可能是两个字符的转义序列 `\\n`"""

    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Param:
    """
    引用 `Formatter.format` 的参数

    * `#1` `#2[i]` `#3[f1]%`：从 1 开始，星穹铁道使用
    * `{0}` `{1}`：从 0 开始，C# `string.Format` 风格
    """

    index: int
    """参数列表中的下标，从 0 开始"""
    specifier: str
    """方括号中的格式，如 `i` `f1` `m`"""
    percent: bool
    """后面是否跟着 `%`，此时数值要乘以 100"""
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Element:
    """
    Unity 富文本标签，如 `<b>...</b>` `<color=#ffffff>...</color>` `<align="right">...</align>`

    不闭合的标签（`<icon SpriteName=X>` `<IconMap:Icon_Normal>` `<quad name=X/>`）没有子节点。
    """

    name: str
    value: str | None
    """`=` 或 `:` 后面的值，已去掉引号，如 `<color=#ffffff>` 中的 `#ffffff`"""
    attrs: tuple[tuple[str, str], ...]
    """空白分隔的属性，如 `<icon SpriteName=X id=0>` 中的 `(("SpriteName", "X"), ("id", "0"))`"""
    children: tuple[Node, ...]
    open_source: str
    close_source: str
    """结束标签原文，自闭合或未闭合时为空"""

    def attr(self, key: str) -> str | None:
        return next((value for name, value in self.attrs if name == key), None)


@dataclasses.dataclass(frozen=True, slots=True)
class Variable:
    """
    花括号变量，如 `{NICKNAME}` `{F#她}` `{TEXTJOIN#87}`

    成对变量如 `{LINK#N211903}冰岚{/LINK}` `{RUBY_B#注音}正文{RUBY_E#}` 把中间的内容放在 `children` 中。
    """

    name: str
    arg: str | None
    """`#` 后面的原文，没有 `#` 时为 None"""
    arg_nodes: tuple[Node, ...]
    """`arg` 按富文本解析的结果，因为有的变量会嵌套标记，如 `{C1#(+<unbreak>#13[i]%</unbreak>)}`"""
    children: tuple[Node, ...]
    source: str
    close_source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Expression:
    """
    游戏客户端运行时才能求值的内容，如 `{scenevar(HP)}` `{CAL:0+100,1,2}` `$[K3]` `#{blackboard:Count}[i]`
    `{REALNAME[ID(1)]}`
    """

    expr: str
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Gender:
    """随主角性别变化的文本，由相邻的 `{M#...}` `{F#...}` 组成，其中一个可能缺失"""

    male: tuple[Node, ...] | None
    female: tuple[Node, ...] | None
    female_first: bool
    """原文中 `{F#...}` 是否在前"""
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Ruby:
    """
    注音

    * 星穹铁道 `{RUBY_B#注音}正文{RUBY_E#}`
    * 绝区零 `<ruby><rt>注音</rt>正文</ruby>`
    * 原神 `{RUBY#[D]注音}`，被注音的正文没有界定，`base` 为 None
    """

    base: tuple[Node, ...] | None
    annotation: tuple[Node, ...]
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class TextJoin:
    """星穹铁道 `{TEXTJOIN#87}`，运行时从若干文本中选择一个"""

    default: int
    """默认显示的文本下标"""
    items: tuple[tuple[Node, ...], ...]
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Image:
    """星穹铁道书籍中的 `{Img#1}`，引用 `Formatter.format` 传入的图片路径"""

    path: str
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Icon:
    """行内图标"""

    kind: str
    """
    * `sprite`：星穹铁道 `<icon SpriteName=X>`，原神 `{SPRITE#[S1.8]ART/UI/X}`
    * `sprite_preset`：原神 `{SPRITE_PRESET#3505}`
    * `icon_map`：绝区零 `<IconMap:Icon_Normal>`
    * `quad`：绝区零 `<quad name=UI/Sprite/X.png/>`
    * `action`：绝区零 `<Action:UISubmit>`，输入动作绑定的按键
    """
    name: str
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Link:
    """原神 `{LINK#N211903}冰岚{/LINK}`，术语链接"""

    target: str
    children: tuple[Node, ...]
    source: str
    close_source: str


@dataclasses.dataclass(frozen=True, slots=True)
class Variants:
    """游戏只显示其中一个的若干候选文本，如 `{LAYOUT_KEYBOARD#...}{LAYOUT_MOBILE#...}`"""

    kind: str
    options: tuple[tuple[str, tuple[Node, ...]], ...]
    """候选名（如 `KEYBOARD`）和内容"""
    source: str


Node: typing.TypeAlias = "Text | Newline | Param | Element | Variable | Expression | Gender | Ruby | TextJoin | Image | Icon | Link | Variants"
