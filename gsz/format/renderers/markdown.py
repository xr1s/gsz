from __future__ import annotations

import typing

import typing_extensions

from ..renderer import RenderContext, Renderer

if typing.TYPE_CHECKING:
    from .. import ast

_ESCAPED = frozenset("\\`*_[]<>~|")
"""行内有特殊含义的字符，输出时加反斜杠转义"""

_HARD_BREAK = "\\\n"


class MarkdownRenderer(Renderer):
    """GitHub Flavored Markdown，Markdown 没有对应语法的样式（颜色、字号、对齐）只保留内容"""

    @typing_extensions.override
    def finish(self, output: str) -> str:
        while output.endswith((_HARD_BREAK, "\n")):
            output = output.removesuffix(_HARD_BREAK).removesuffix("\n")
        return output.lstrip("\n")

    @typing_extensions.override
    def text(self, value: str, ctx: RenderContext) -> str:
        return "".join("\\" + char if char in _ESCAPED else char for char in value)

    @typing_extensions.override
    def newline(self, node: ast.Newline, ctx: RenderContext) -> str:
        return _HARD_BREAK

    @typing_extensions.override
    def newline_after_block(self, ctx: RenderContext) -> str:
        return "\n"

    @typing_extensions.override
    def separator_after_block(self, ctx: RenderContext) -> str:
        return "\n\n"

    @typing_extensions.override
    def element(self, node: ast.Element, ctx: RenderContext) -> str:
        name = node.name.lower()
        if name not in ("align", "b", "color", "i", "s", "size", "u", "unbreak"):
            return super().element(node, ctx)
        inner = self.render_nodes(node.children, ctx)
        if inner == "":
            return ""
        match name:
            case "b":
                return f"**{inner}**"
            case "i":
                return f"*{inner}*"
            case "s":
                return f"~~{inner}~~"
            case "u":
                return f"<u>{inner}</u>"
            case "align" if node.value in ("center", "right"):
                ctx.after_block = True
                return f"\n\n{inner}\n"
            case _:
                return inner

    @typing_extensions.override
    def ruby(self, node: ast.Ruby, ctx: RenderContext) -> str:
        if node.base is None:
            return super().ruby(node, ctx)
        base = self.render_nodes(node.base, ctx)
        annotation = self.render_nodes(node.annotation, ctx)
        return f"<ruby>{base}<rt>{annotation}</rt></ruby>"

    @typing_extensions.override
    def image(self, node: ast.Image, ctx: RenderContext) -> str:
        return f"![]({node.path})"
