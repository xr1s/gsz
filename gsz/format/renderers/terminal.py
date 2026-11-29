from __future__ import annotations

import shutil
import typing

import typing_extensions

from ..width import ROMAN_NUMERALS, text_width
from .plain import PlainRenderer

if typing.TYPE_CHECKING:
    from .. import ast
    from ..renderer import RenderContext

_ANSI_STYLES = {
    "b": ("\033[1m", "\033[22m"),
    "i": ("\033[3m", "\033[23m"),
    "s": ("\033[9m", "\033[29m"),
    "u": ("\033[4m", "\033[24m"),
}


def _parse_hex_color(value: str | None) -> tuple[int, int, int] | None:
    if value is None or not value.startswith("#") or len(value) not in (7, 9):
        return None
    try:
        return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)
    except ValueError:
        return None


class TerminalRenderer(PlainRenderer):
    """简陋的终端高亮，用来调试时美观地输出"""

    @typing_extensions.override
    def text(self, value: str, ctx: RenderContext) -> str:
        return "".join(char + " " if char in ROMAN_NUMERALS else char for char in value)

    @typing_extensions.override
    def element(self, node: ast.Element, ctx: RenderContext) -> str:
        name = node.name.lower()
        inner = self.render_nodes(node.children, ctx)
        if inner == "":
            return ""
        if name in _ANSI_STYLES:
            begin, end = _ANSI_STYLES[name]
            return begin + inner + end
        if name == "color":
            rgb = _parse_hex_color(node.value)
            return inner if rgb is None else f"\033[38;2;{rgb[0]};{rgb[1]};{rgb[2]}m{inner}\033[39m"
        if name == "align":
            ctx.after_block = True
            return self.__align(node.value, inner)
        return super().element(node, ctx)

    @staticmethod
    def __align(value: str | None, inner: str) -> str:
        columns = shutil.get_terminal_size().columns
        lines: list[str] = []
        for line in inner.splitlines():
            width = text_width(line)
            match value:
                case "center" if width < columns:
                    lines.append(" " * ((columns - width) // 2) + line)
                case "right" if width < columns:
                    lines.append(" " * (columns - width) + line)
                case _:
                    lines.append(line)
        return "".join(line + "\n" for line in lines)
