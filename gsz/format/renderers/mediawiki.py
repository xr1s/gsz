from __future__ import annotations

import html
import typing

import typing_extensions

from ..renderer import RenderContext, Renderer
from ..width import text_width
from .plain import PlainRenderer

if typing.TYPE_CHECKING:
    from .. import ast

_SPECIAL_COLORS = {"#f29e38": "描述2", "#f29e38ff": "描述2"}
"""游戏中的常用颜色到 wiki 预设颜色名的映射（键为小写）"""

_HEX_DIGITS = frozenset("0123456789abcdefABCDEF")


def _wiki_color(value: str | None) -> str:
    if value is None:
        return ""
    if value.lower() in _SPECIAL_COLORS:
        return _SPECIAL_COLORS[value.lower()]
    if value.startswith("#") and len(value) in (7, 9) and all(char in _HEX_DIGITS for char in value[1:]):
        color = value[1:]
        return color.removesuffix("ff").removesuffix("FF") if len(color) == 8 else color
    return ""


def _font_size_em(value: str | None) -> str | None:
    """`<size=+4px>` 等相对或绝对字号换算为 em，以 20px 为 1em；无法识别时返回 None"""
    if value is None:
        return None
    number = value.removesuffix("px")
    try:
        px = int(number)
    except ValueError:
        return None
    if number.startswith(("+", "-")):
        px += 20
    return str(round(px / 20, 2)).rstrip("0").removesuffix(".")


class MediaWikiRenderer(Renderer):
    """
    MediaWiki 源码，使用 https://wiki.biligame.com/sr 中的模板

    pretty 为 True 时，在换行和块级元素后额外输出源码换行，便于人工编辑。
    """

    def __init__(self, *, pretty: bool = False):
        self.pretty: bool = pretty

    @typing_extensions.override
    def text(self, value: str, ctx: RenderContext) -> str:
        output: list[str] = []
        index = 0
        while index < len(value):
            char = value[index]
            if char == " ":
                end = index
                while end < len(value) and value[end] == " ":
                    end += 1
                output.append(" " if end - index == 1 else "&nbsp;" * (end - index))
                index = end
                continue
            match char:
                case "\n":
                    output.append(self.__line_break())
                case "=":
                    output.append("{{=}}")
                case "|":
                    output.append("&#x7c;")
                case _:
                    output.append(html.escape(char))
            index += 1
        return "".join(output)

    def __line_break(self) -> str:
        return "<br />\n" if self.pretty else "<br />"

    @typing_extensions.override
    def newline(self, node: ast.Newline, ctx: RenderContext) -> str:
        return self.__line_break()

    @typing_extensions.override
    def newline_after_block(self, ctx: RenderContext) -> str:
        return "\n" if self.pretty else ""

    @typing_extensions.override
    def separator_after_block(self, ctx: RenderContext) -> str:
        return "\n" if self.pretty else ""

    @typing_extensions.override
    def element(self, node: ast.Element, ctx: RenderContext) -> str:
        name = node.name.lower()
        if name not in ("align", "b", "color", "i", "s", "size", "u", "unbreak"):
            return super().element(node, ctx)
        inner = self.render_nodes(node.children, ctx)
        if inner == "":
            return ""
        match name:
            case "align":
                return self.__align(node.value, inner, ctx)
            case "b":
                return f"<b>{inner}</b>" if "<br />" in inner else f"'''{inner}'''"
            case "i":
                return f"<i>{inner}</i>" if "<br />" in inner else f"''{inner}''"
            case "color":
                return f"{{{{颜色|{_wiki_color(node.value)}|{inner}}}}}"
            case "s":
                return f"<s>{inner}</s>"
            case "size":
                em = _font_size_em(node.value)
                return inner if em is None else f'<span style="font-size: {em}em">{inner}</span>'
            case "u":
                return self.__underline(inner, ctx)
            case _:  # unbreak
                return inner

    @staticmethod
    def __align(value: str | None, inner: str, ctx: RenderContext) -> str:
        if value not in ("center", "right"):
            return inner + "<br />"
        ctx.after_block = True
        return f'<p style="text-align: {value}">{inner}</p>'

    @staticmethod
    def __underline(inner: str, ctx: RenderContext) -> str:
        """星穹铁道中带下划线的效果名可以用模板显示说明，效果名两侧的书名号放在模板外"""
        quoted = inner.startswith("【") and inner.endswith("】")
        name = inner.removeprefix("【").removesuffix("】")
        if name not in ctx.game.extra_effect_names():
            return f"<u>{inner}</u>"
        if quoted:
            return f"【{{{{效果说明|{name}}}}}】"
        return f"{{{{效果说明|{name}}}}}"

    @typing_extensions.override
    def gender(self, node: ast.Gender, ctx: RenderContext) -> str:
        if ctx.dialect.name != "zzz" or node.male is None or node.female is None:
            return super().gender(node, ctx)
        male = self.render_nodes(node.male, ctx)
        female = self.render_nodes(node.female, ctx)
        return f"{{{{敲敲主角|哲|{male}}}}}{{{{敲敲主角|铃|{female}}}}}"

    @typing_extensions.override
    def ruby(self, node: ast.Ruby, ctx: RenderContext) -> str:
        if node.base is None:
            return super().ruby(node, ctx)
        base = self.render_nodes(node.base, ctx)
        annotation = self.render_nodes(node.annotation, ctx)
        return f"{{{{注音|{base}|{annotation}}}}}"

    @typing_extensions.override
    def image(self, node: ast.Image, ctx: RenderContext) -> str:
        return f"<!-- {node.path} -->"

    @typing_extensions.override
    def text_join(self, node: ast.TextJoin, ctx: RenderContext) -> str:
        """非默认项用黑幕遮住；pretty 模式下文本较长时改用切换板"""
        items = [self.render_nodes(item, ctx.fork()) for item in node.items]
        if self.pretty and self.__is_long(node, ctx):
            return self.__switch_board(node.default, items)
        default = node.default
        output = ""
        if default != 0:
            output += "{{黑幕|" + "/".join(items[:default]) + "/}}"
        output += items[default]
        if default != len(items) - 1:
            output += "{{黑幕|/" + "/".join(items[default + 1 :]) + "}}"
        return output

    @staticmethod
    def __is_long(node: ast.TextJoin, ctx: RenderContext) -> bool:
        plain = PlainRenderer()
        texts = [plain.render_nodes(item, ctx.fork()) for item in node.items]
        return any(text_width(text) >= 20 for text in texts) or sum(len(text) for text in texts) >= 100

    @staticmethod
    def __switch_board(default: int, items: list[str]) -> str:
        output = "{{切换板|开始}}"
        for index in range(len(items)):
            output += "\n  {{切换板|默认" + ("显示" if index == default else "折叠") + "|<!-- 补充标题 -->}}"
        for index, item in enumerate(items):
            output += (
                "\n  {{切换板|" + ("显示" if index == default else "折叠") + "内容}}" + item + "{{切换板|内容结束}}"
            )
        return output + "\n{{切换板|结束}}"
