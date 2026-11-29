"""
语义解析：把参数替换为实际值，把含义已知的变量和标签转换为与输出格式无关的语义节点
"""

from __future__ import annotations

import typing

from . import ast
from .lexer import Scanner
from .parser import Parser

if typing.TYPE_CHECKING:
    import collections.abc

    from .context import GameContext, ParamValue
    from .dialect import Dialect

_TEXT_REPLACEMENTS = str.maketrans({"\xa0": " ", "·": "•"})
_LAYOUT_PREFIX = "LAYOUT_"


def format_param(specifier: str, param: ParamValue, percent: bool = False) -> str:
    """
    按星穹铁道的格式串格式化参数

    * 空：原样输出
    * `f2`：保留 2 位小数
    * `i`：整数，带千位分隔符
    * `m`：整数，应按语言缩写（如 1,000,000 写作「一百万」），仅在罗浮杂俎相关任务和成就中出现，暂未实现

    格式串非法时抛出 ValueError。
    """
    if isinstance(param, tuple):
        values = [format_param(specifier, p, percent) for p in param]
        if len(values) != 0 and all(value == values[0] for value in values):
            return values[0]
        return "/".join(values)
    suffix = "%" if percent else ""
    if isinstance(param, str):
        if specifier == "":
            return param + suffix
        param = float(param)
    if percent:
        param *= 100
    if specifier == "":
        if isinstance(param, int) or param.is_integer():
            return str(int(param)) + suffix
        return str(param).rstrip("0").removesuffix(".") + suffix
    if specifier.startswith("f"):
        precision = int(specifier[1:])
        return f"{param:.{precision}f}" + suffix
    if specifier == "i":
        return f"{round(param):,}" + suffix
    if specifier == "m":
        return str(round(param)) + suffix
    raise ValueError(f"invalid specifier {specifier}")


def strip_bracket_options(arg: str) -> str:
    """去掉开头的方括号选项，如 `[S1.8][P0.2]ART/UI/X` 得到 `ART/UI/X`"""
    scanner = Scanner(arg)
    while scanner.bracketed("[", "]", "[") is not None:
        pass
    return arg[scanner.pos :]


def merge_text(nodes: collections.abc.Iterable[ast.Node]) -> tuple[ast.Node, ...]:
    merged: list[ast.Node] = []
    for node in nodes:
        if isinstance(node, ast.Text):
            if node.value == "":
                continue
            if len(merged) != 0 and isinstance(last := merged[-1], ast.Text):
                merged[-1] = ast.Text(last.value + node.value)
                continue
        merged.append(node)
    return tuple(merged)


def _is_number(text: str) -> bool:
    return text.isascii() and text.isdecimal()


class Resolver:
    def __init__(self, dialect: Dialect, context: GameContext, *, percent_as_plain: bool = False):
        self.__dialect: Dialect = dialect
        self.__context: GameContext = context
        self.__parser: Parser = Parser(dialect, percent_as_plain=percent_as_plain)

    @property
    def dialect(self) -> Dialect:
        return self.__dialect

    @property
    def context(self) -> GameContext:
        return self.__context

    def parse(self, text: str) -> tuple[ast.Node, ...]:
        return self.__parser.parse(text)

    def resolve(
        self,
        nodes: tuple[ast.Node, ...],
        params: collections.abc.Sequence[ParamValue] = (),
        images: collections.abc.Sequence[str] = (),
    ) -> tuple[ast.Node, ...]:
        return _ResolvePass(self, params, images).nodes(nodes)


class _ResolvePass:
    def __init__(
        self,
        resolver: Resolver,
        params: collections.abc.Sequence[ParamValue],
        images: collections.abc.Sequence[str],
    ):
        self.__resolver: Resolver = resolver
        self.__params: collections.abc.Sequence[ParamValue] = params
        self.__images: collections.abc.Sequence[str] = images

    def nodes(self, nodes: tuple[ast.Node, ...]) -> tuple[ast.Node, ...]:
        return merge_text(self.__group_siblings(merge_text(self.__node(node) for node in nodes)))

    def __node(self, node: ast.Node) -> ast.Node:
        match node:
            case ast.Text():
                return ast.Text(node.value.translate(_TEXT_REPLACEMENTS))
            case ast.Param():
                return self.__param(node)
            case ast.Element():
                return self.__element(node)
            case ast.Variable():
                return self.__variable(node)
            case (
                ast.Newline()
                | ast.Expression()
                | ast.Gender()
                | ast.Ruby()
                | ast.TextJoin()
                | ast.Image()
                | ast.Icon()
                | ast.Link()
                | ast.Variants()
            ):
                return node

    def __param(self, node: ast.Param) -> ast.Text:
        if not 0 <= node.index < len(self.__params):
            return ast.Text(node.source)
        param = self.__params[node.index]
        try:
            return ast.Text(format_param(node.specifier, param, node.percent))
        except ValueError:
            return ast.Text(f"{param}[{node.specifier}]" + ("%" if node.percent else ""))

    def __element(self, node: ast.Element) -> ast.Node:
        is_void = len(node.children) == 0 and node.close_source == ""
        match node.name.lower():
            case "icon" if (sprite := node.attr("SpriteName")) is not None:
                return ast.Icon("sprite", sprite, node.open_source)
            case "iconmap" | "lconmap" if node.value is not None and is_void:  # lconMap 是原文中的拼写错误
                return ast.Icon("icon_map", node.value, node.open_source)
            case "quad" if (name := node.attr("name")) is not None:
                return ast.Icon("quad", name, node.open_source)
            case "action" if node.value is not None and is_void:
                return ast.Icon("action", node.value, node.open_source)
            case "ruby":
                annotations = [
                    child for child in node.children if isinstance(child, ast.Element) and child.name == "rt"
                ]
                if len(annotations) == 1:
                    base = tuple(child for child in node.children if child is not annotations[0])
                    return ast.Ruby(self.nodes(base), self.nodes(annotations[0].children), node.open_source)
            case _:
                pass
        children = self.nodes(node.children)
        return ast.Element(node.name, node.value, node.attrs, children, node.open_source, node.close_source)

    def __variable(self, node: ast.Variable) -> ast.Node:
        arg = node.arg if node.arg is not None else ""
        match node.name:
            case "NICKNAME":
                return ast.Text(self.__resolver.dialect.nickname)
            case "BIRTH":
                return ast.Text("生日")
            case "NON_BREAK_SPACE" | "SPACE":
                return ast.Text(" ")
            case "TEXTJOIN" if _is_number(arg):
                return self.__text_join(node, int(arg))
            case "Img" if _is_number(arg) and 1 <= int(arg) <= len(self.__images):
                return ast.Image(self.__images[int(arg) - 1], node.source)
            case "RUBY_B" if node.close_source != "":
                return ast.Ruby(self.nodes(node.children), self.nodes(node.arg_nodes), node.source)
            case "RUBY" if node.arg is not None:
                annotation = self.__resolver.parse(strip_bracket_options(arg))
                return ast.Ruby(None, self.nodes(annotation), node.source)
            case "SPRITE_PRESET" if node.arg is not None:
                return ast.Icon("sprite_preset", arg, node.source)
            case "SPRITE" if node.arg is not None:
                return ast.Icon("sprite", strip_bracket_options(arg), node.source)
            case "LINK" if node.close_source != "":
                return ast.Link(arg, self.nodes(node.children), node.source, node.close_source)
            case _:
                return ast.Variable(
                    node.name,
                    node.arg,
                    self.nodes(node.arg_nodes),
                    self.nodes(node.children),
                    node.source,
                    node.close_source,
                )

    def __text_join(self, node: ast.Variable, text_join_id: int) -> ast.Node:
        config = self.__resolver.context.text_join(text_join_id)
        if config is None:
            return node
        default, items = config
        if len(items) == 0:
            return ast.Text("")
        if len(items) <= default:
            default = 0
        # 每一项都是完整的文本，不与外层共享参数
        resolved = tuple(_ResolvePass(self.__resolver, (), ()).nodes(self.__resolver.parse(item)) for item in items)
        return ast.TextJoin(default, resolved, node.source)

    @staticmethod
    def __group_siblings(nodes: tuple[ast.Node, ...]) -> list[ast.Node]:
        """配对相邻的 `{M#...}{F#...}`，合并相邻的 `{LAYOUT_xxx#...}`"""
        grouped: list[ast.Node] = []
        index = 0
        while index < len(nodes):
            node = nodes[index]
            if isinstance(node, ast.Variable) and node.name in ("M", "F"):
                following = nodes[index + 1] if index + 1 < len(nodes) else None
                pair = None
                if isinstance(following, ast.Variable) and following.name in ("M", "F") and following.name != node.name:
                    pair = following
                male, female = (node, pair) if node.name == "M" else (pair, node)
                grouped.append(
                    ast.Gender(
                        male.arg_nodes if male is not None else None,
                        female.arg_nodes if female is not None else None,
                        node.name == "F",
                        node.source + (pair.source if pair is not None else ""),
                    )
                )
                index += 1 if pair is None else 2
                continue
            if isinstance(node, ast.Variable) and node.name.startswith(_LAYOUT_PREFIX) and node.arg is not None:
                options: list[tuple[str, tuple[ast.Node, ...]]] = []
                sources: list[str] = []
                while (
                    index < len(nodes)
                    and isinstance(option := nodes[index], ast.Variable)
                    and option.name.startswith(_LAYOUT_PREFIX)
                    and option.arg is not None
                ):
                    options.append((option.name.removeprefix(_LAYOUT_PREFIX), option.arg_nodes))
                    sources.append(option.source)
                    index += 1
                grouped.append(ast.Variants("layout", tuple(options), "".join(sources)))
                continue
            grouped.append(node)
            index += 1
        return grouped
