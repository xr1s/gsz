"""
语法分析：把记号流构造成语法树

标签和成对花括号变量（`{LINK#...}...{/LINK}`、`{RUBY_B#...}...{RUBY_E#}`）用栈匹配，规则类似 HTML5 的建树算法：

* 结束标签与栈中最近的同名开始标签配对，中间未闭合的标签被隐式闭合
* 找不到配对开始标签的结束标签当作普通文本
* 隐式闭合时，`PAIRED_TAGS` 中的标签包裹到闭合处为止的内容；其他标签视为不闭合的独立标签（如 `<icon ...>`），
  其后的内容提升到父节点

花括号内容的文法::

    brace-content = digit+                           位置参数 {0}
                  | "/" ident                        成对变量的结束 {/LINK}
                  | ident [ "#" { any } ]            变量 {NICKNAME} {F#她}
                  | ident WS* ( "(" | ":" | "[" ) …  运行时表达式 {scenevar(HP)} {CAL:1,2} {REALNAME[ID(1)]}

不符合文法的花括号原样当作文本，内部仍按富文本解析。
"""

from __future__ import annotations

import dataclasses
import typing

from . import ast
from .lexer import (
    BraceToken,
    DollarToken,
    HashExpressionToken,
    HashParamToken,
    Lexer,
    NewlineToken,
    Scanner,
    TagCloseToken,
    TagOpenToken,
    TextToken,
    is_digit,
)

if typing.TYPE_CHECKING:
    from .dialect import Dialect

PAIRED_TAGS = frozenset({"align", "b", "color", "i", "rt", "ruby", "s", "size", "u", "unbreak"})
"""包裹内容的标签（小写），未闭合时延伸到父节点结束"""


@dataclasses.dataclass(frozen=True, slots=True)
class _PositionalParam:
    index: int


@dataclasses.dataclass(frozen=True, slots=True)
class _ClosingVariable:
    name: str


@dataclasses.dataclass(frozen=True, slots=True)
class _VariableHead:
    name: str
    arg: str | None


@dataclasses.dataclass(frozen=True, slots=True)
class _ExpressionHead:
    name: str


_BraceContent: typing.TypeAlias = "_PositionalParam | _ClosingVariable | _VariableHead | _ExpressionHead"


def _analyze_brace(content: str) -> _BraceContent | None:
    if content != "" and all(is_digit(char) for char in content):
        return _PositionalParam(int(content))
    scanner = Scanner(content)
    if scanner.accept("/"):
        name = scanner.ident()
        return _ClosingVariable("/" + name) if name is not None and scanner.at_end() else None
    name = scanner.ident()
    if name is None:
        return None
    if scanner.at_end():
        return _VariableHead(name, None)
    if scanner.accept("#"):
        return _VariableHead(name, content[scanner.pos :])
    _ = scanner.skip_spaces()
    if scanner.peek() in ("(", ":", "["):
        return _ExpressionHead(name)
    return None


@dataclasses.dataclass(eq=False)
class _Frame:
    name: str
    open_source: str
    children: list[ast.Node] = dataclasses.field(default_factory=list[ast.Node])

    def append(self, node: ast.Node) -> None:
        if isinstance(node, ast.Text):
            if node.value == "":
                return
            if len(self.children) != 0 and isinstance(last := self.children[-1], ast.Text):
                self.children[-1] = ast.Text(last.value + node.value)
                return
        self.children.append(node)

    def extend(self, nodes: list[ast.Node]) -> None:
        for node in nodes:
            self.append(node)


@dataclasses.dataclass(eq=False)
class _TagFrame(_Frame):
    value: str | None = None
    attrs: tuple[tuple[str, str], ...] = ()


@dataclasses.dataclass(eq=False)
class _VariableFrame(_Frame):
    close_name: str = ""
    arg: str | None = None
    arg_nodes: tuple[ast.Node, ...] = ()


class Parser:
    def __init__(self, dialect: Dialect, *, percent_as_plain: bool = False):
        self.__dialect: Dialect = dialect
        self.__lexer: Lexer = Lexer(dialect, percent_as_plain=percent_as_plain)

    def parse(self, text: str) -> tuple[ast.Node, ...]:
        variables_enabled = True
        if self.__dialect.hash_prefix:
            variables_enabled = text.startswith("#")
            text = text.removeprefix("#")
        while suffix := next((s for s in self.__dialect.removed_suffixes if text.endswith(s)), None):
            text = text.removesuffix(suffix)
        return self.__parse(text, variables_enabled)

    def __parse(self, text: str, variables_enabled: bool) -> tuple[ast.Node, ...]:
        stack: list[_Frame] = [_Frame(name="", open_source="")]
        for token in self.__lexer.tokenize(text):
            match token:
                case TextToken():
                    stack[-1].append(ast.Text(token.value))
                case NewlineToken():
                    stack[-1].append(ast.Newline(token.source))
                case TagOpenToken():
                    if token.self_closing:
                        stack[-1].append(ast.Element(token.name, token.value, token.attrs, (), token.source, ""))
                    else:
                        frame = _TagFrame(token.name, token.source, value=token.value, attrs=token.attrs)
                        stack.append(frame)
                case TagCloseToken():
                    depth = self.__find_tag(stack, token.name)
                    if depth is None:
                        stack[-1].append(ast.Text(token.source))
                    else:
                        self.__close(stack, depth, token.source)
                case BraceToken():
                    self.__brace(token, stack, variables_enabled)
                case HashParamToken():
                    stack[-1].append(ast.Param(token.number - 1, token.specifier, token.percent, token.source))
                case HashExpressionToken() | DollarToken():
                    stack[-1].append(ast.Expression(token.expr, token.source))
        while len(stack) > 1:
            self.__close_implicitly(stack)
        return tuple(stack[0].children)

    def __brace(self, token: BraceToken, stack: list[_Frame], variables_enabled: bool) -> None:
        content = _analyze_brace(token.content)
        match content:
            case _PositionalParam():
                stack[-1].append(ast.Param(content.index, "", False, token.source))
                return
            case _VariableHead() | _ExpressionHead() if (
                not variables_enabled and content.name in self.__dialect.hash_prefix_variables
            ):
                stack[-1].append(ast.Text(token.source))
                return
            case _ClosingVariable() | _VariableHead():
                depth = self.__find_variable(stack, content.name)
                if depth is not None:
                    self.__close(stack, depth, token.source)
                    return
            case _:
                pass
        match content:
            case _VariableHead():
                arg_nodes = self.__parse(content.arg, variables_enabled) if content.arg else ()
                close_name = self.__dialect.paired_variables.get(content.name)
                if close_name is not None:
                    frame = _VariableFrame(
                        content.name, token.source, close_name=close_name, arg=content.arg, arg_nodes=arg_nodes
                    )
                    stack.append(frame)
                else:
                    stack[-1].append(ast.Variable(content.name, content.arg, arg_nodes, (), token.source, ""))
            case _ExpressionHead():
                stack[-1].append(ast.Expression(token.content, token.source))
            case _ClosingVariable() | None:
                # 不是合法的花括号结构，内容仍可能包含标签，所以只把左花括号当作文本，其余部分重新解析
                stack[-1].append(ast.Text("{"))
                for node in self.__parse(token.source[1:], variables_enabled):
                    stack[-1].append(node)

    @staticmethod
    def __find_tag(stack: list[_Frame], name: str) -> int | None:
        """栈中最近的同名开始标签的深度"""
        return next(
            (
                depth
                for depth in range(len(stack) - 1, 0, -1)
                if isinstance(frame := stack[depth], _TagFrame) and frame.name == name
            ),
            None,
        )

    @staticmethod
    def __find_variable(stack: list[_Frame], close_name: str) -> int | None:
        """栈中最近的、以 close_name 结束的成对变量的深度"""
        return next(
            (
                depth
                for depth in range(len(stack) - 1, 0, -1)
                if isinstance(frame := stack[depth], _VariableFrame) and frame.close_name == close_name
            ),
            None,
        )

    @staticmethod
    def __close(stack: list[_Frame], depth: int, close_source: str) -> None:
        while len(stack) - 1 > depth:
            Parser.__close_implicitly(stack)
        frame = stack.pop()
        children = tuple(frame.children)
        match frame:
            case _TagFrame():
                node = ast.Element(frame.name, frame.value, frame.attrs, children, frame.open_source, close_source)
            case _VariableFrame():
                node = ast.Variable(frame.name, frame.arg, frame.arg_nodes, children, frame.open_source, close_source)
            case _:
                raise AssertionError("cannot close the root frame")
        stack[-1].append(node)

    @staticmethod
    def __close_implicitly(stack: list[_Frame]) -> None:
        frame = stack.pop()
        parent = stack[-1]
        match frame:
            case _TagFrame() if frame.name.lower() in PAIRED_TAGS:
                children = tuple(frame.children)
                parent.append(ast.Element(frame.name, frame.value, frame.attrs, children, frame.open_source, ""))
            case _TagFrame():
                parent.append(ast.Element(frame.name, frame.value, frame.attrs, (), frame.open_source, ""))
                parent.extend(frame.children)
            case _VariableFrame():
                parent.append(ast.Variable(frame.name, frame.arg, frame.arg_nodes, (), frame.open_source, ""))
                parent.extend(frame.children)
            case _:
                raise AssertionError("cannot close the root frame")
