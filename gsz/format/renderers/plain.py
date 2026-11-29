from __future__ import annotations

import typing

import typing_extensions

from ..renderer import RenderContext, Renderer

if typing.TYPE_CHECKING:
    from .. import ast

STYLE_TAGS = frozenset({"align", "b", "color", "i", "s", "size", "u", "unbreak"})
"""只影响样式的标签（小写），纯文本中只保留其内容"""


class PlainRenderer(Renderer):
    """纯文本，去掉所有样式"""

    @typing_extensions.override
    def element(self, node: ast.Element, ctx: RenderContext) -> str:
        inner = self.render_nodes(node.children, ctx)
        if node.name.lower() in STYLE_TAGS:
            return inner
        return self.raw_element(node, inner, ctx)

    @typing_extensions.override
    def ruby(self, node: ast.Ruby, ctx: RenderContext) -> str:
        """游戏中注音显示在正文上方，纯文本只保留正文；没有界定正文的注音直接去掉"""
        if node.base is None:
            return ""
        return self.render_nodes(node.base, ctx)
