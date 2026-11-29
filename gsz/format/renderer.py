"""
渲染器基类

渲染器把语法树映射到某种输出格式。每种节点对应一个方法，子类覆盖相应方法即可支持该节点；
未覆盖的节点默认原样输出原文（经过 `text` 转义）。
"""

from __future__ import annotations

import dataclasses
import typing

from . import ast
from .context import GameContext, GenderOrder

if typing.TYPE_CHECKING:
    import collections.abc

    from .dialect import Dialect

LAYOUT_PREFERENCE = ("KEYBOARD", "FALLBACK", "MOBILE")
"""`{LAYOUT_xxx#...}` 候选文本的默认优先级，都不存在时取第一个"""


@dataclasses.dataclass
class RenderContext:
    dialect: Dialect
    game: GameContext
    gender_order: GenderOrder
    after_block: bool = False
    """刚输出了块级元素（如居中段落），用于处理其后的换行"""

    def fork(self) -> RenderContext:
        """用于独立渲染一段内容（如 TEXTJOIN 的每一项），不共享块级状态"""
        return dataclasses.replace(self, after_block=False)


class Renderer:
    def render(self, nodes: collections.abc.Sequence[ast.Node], ctx: RenderContext) -> str:
        return self.finish(self.render_nodes(nodes, ctx))

    def finish(self, output: str) -> str:
        return output.rstrip("\n")

    def render_nodes(self, nodes: collections.abc.Iterable[ast.Node], ctx: RenderContext) -> str:
        return "".join(self.render_node(node, ctx) for node in nodes)

    def render_node(self, node: ast.Node, ctx: RenderContext) -> str:
        if ctx.after_block:
            ctx.after_block = False
            if isinstance(node, ast.Newline):
                return self.newline_after_block(ctx)
            return self.separator_after_block(ctx) + self.render_node(node, ctx)
        match node:
            case ast.Text():
                return self.text(node.value, ctx)
            case ast.Newline():
                return self.newline(node, ctx)
            case ast.Param():
                return self.param(node, ctx)
            case ast.Element():
                return self.element(node, ctx)
            case ast.Variable():
                return self.variable(node, ctx)
            case ast.Expression():
                return self.expression(node, ctx)
            case ast.Gender():
                return self.gender(node, ctx)
            case ast.Ruby():
                return self.ruby(node, ctx)
            case ast.TextJoin():
                return self.text_join(node, ctx)
            case ast.Image():
                return self.image(node, ctx)
            case ast.Icon():
                return self.icon(node, ctx)
            case ast.Link():
                return self.link(node, ctx)
            case ast.Variants():
                return self.variants(node, ctx)

    ######## 各节点的默认实现 ########

    def text(self, value: str, ctx: RenderContext) -> str:  # noqa: ARG002 # pyright: ignore[reportUnusedParameter]
        """输出文本，子类在此转义输出格式的特殊字符"""
        return value

    def newline(self, node: ast.Newline, ctx: RenderContext) -> str:  # noqa: ARG002 # pyright: ignore[reportUnusedParameter]
        return "\n"

    def newline_after_block(self, ctx: RenderContext) -> str:  # noqa: ARG002 # pyright: ignore[reportUnusedParameter]
        """块级元素自带换行，紧随其后的换行默认省略"""
        return ""

    def separator_after_block(self, ctx: RenderContext) -> str:  # noqa: ARG002 # pyright: ignore[reportUnusedParameter]
        """块级元素后紧接着其他内容时插入的分隔"""
        return ""

    def param(self, node: ast.Param, ctx: RenderContext) -> str:
        return self.text(node.source, ctx)

    def element(self, node: ast.Element, ctx: RenderContext) -> str:
        return self.raw_element(node, self.render_nodes(node.children, ctx), ctx)

    def variable(self, node: ast.Variable, ctx: RenderContext) -> str:
        if node.arg is None:
            opening = self.text(node.source, ctx)
        else:
            opening = self.text(f"{{{node.name}#", ctx) + self.render_nodes(node.arg_nodes, ctx) + self.text("}", ctx)
        return opening + self.render_nodes(node.children, ctx) + self.text(node.close_source, ctx)

    def expression(self, node: ast.Expression, ctx: RenderContext) -> str:
        return self.text(node.source, ctx)

    def gender(self, node: ast.Gender, ctx: RenderContext) -> str:
        return self.text("/", ctx).join(self.render_nodes(part, ctx) for part in self.gender_parts(node, ctx))

    def ruby(self, node: ast.Ruby, ctx: RenderContext) -> str:
        """默认只输出正文，没有正文时原样输出"""
        if node.base is None:
            return self.text(node.source, ctx)
        return self.render_nodes(node.base, ctx)

    def text_join(self, node: ast.TextJoin, ctx: RenderContext) -> str:
        return self.text("/", ctx).join(self.render_nodes(item, ctx.fork()) for item in node.items)

    def image(self, node: ast.Image, ctx: RenderContext) -> str:
        return self.text(node.source, ctx)

    def icon(self, node: ast.Icon, ctx: RenderContext) -> str:
        return self.text(node.source, ctx)

    def link(self, node: ast.Link, ctx: RenderContext) -> str:
        return self.render_nodes(node.children, ctx)

    def variants(self, node: ast.Variants, ctx: RenderContext) -> str:
        return self.render_nodes(self.choose_variant(node), ctx)

    ######## 供子类使用的辅助方法 ########

    def raw_element(self, node: ast.Element, inner: str, ctx: RenderContext) -> str:
        """原样输出标签，inner 为已渲染的子节点"""
        return self.text(node.open_source, ctx) + inner + self.text(node.close_source, ctx)

    @staticmethod
    def gender_parts(node: ast.Gender, ctx: RenderContext) -> list[tuple[ast.Node, ...]]:
        match ctx.gender_order:
            case GenderOrder.Preserve:
                female_first = node.female_first
            case GenderOrder.Male:
                female_first = False
            case GenderOrder.Female:
                female_first = True
        parts = (node.female, node.male) if female_first else (node.male, node.female)
        return [part for part in parts if part is not None]

    @staticmethod
    def choose_variant(node: ast.Variants) -> tuple[ast.Node, ...]:
        options = dict(node.options)
        preferred = next((options[name] for name in LAYOUT_PREFERENCE if name in options), None)
        return preferred if preferred is not None else node.options[0][1]
