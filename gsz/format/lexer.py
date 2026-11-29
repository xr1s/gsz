"""
词法分析：把 TextMap 字符串切分为记号（token）流

文法（EBNF，WS 为空白字符，包括 \\xa0）::

    token        = newline | tag-open | tag-close | brace | hash-param | dollar-ref | text
    newline      = "\\r\\n" | "\\n" | "\\r" | "\\\\n"                (最后一种是两个字符的转义序列，仅部分方言)
    tag-open     = "<" ident [ ("=" | ":") value ] { WS+ attr-name "=" value } WS* [ "/" ] ">"
    tag-close    = "</" ident WS* ">"
    value        = '"' { 非 '"' } '"' | "'" { 非 "'" } "'" | { 非 WS、"<"、">"、"/>" }
    brace        = "{" { 平衡的花括号内容 } "}"
    hash-param   = "#" digit+ [ specifier ] [ "%" ]                (仅星穹铁道)
                 | "#" brace [ specifier ] [ "%" ]
    specifier    = "[" { 非 "[" "]" } "]"
    dollar-ref   = "$[" { 非 "[" "]" } "]" | "${[" { 非 "[" "]" "{" "}" } "]}"   (仅原神)

每种记号都按最长匹配尝试识别，失败时回溯，只把当前字符当作普通文本，所以词法分析不会报错。
花括号内部的含义（变量、参数、表达式）由语法分析器进一步区分。
"""

from __future__ import annotations

import dataclasses
import typing

if typing.TYPE_CHECKING:
    from .dialect import Dialect


@dataclasses.dataclass(frozen=True, slots=True)
class TextToken:
    value: str


@dataclasses.dataclass(frozen=True, slots=True)
class NewlineToken:
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class TagOpenToken:
    name: str
    value: str | None
    attrs: tuple[tuple[str, str], ...]
    self_closing: bool
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class TagCloseToken:
    name: str
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class BraceToken:
    """`{...}`，content 不含最外层花括号"""

    content: str
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class HashParamToken:
    """`#1[i]%`，number 为井号后的原始数字（从 1 开始）"""

    number: int
    specifier: str
    percent: bool
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class HashExpressionToken:
    """`#{blackboard:Count}[i]%`"""

    expr: str
    source: str


@dataclasses.dataclass(frozen=True, slots=True)
class DollarToken:
    """`$[K3]` `${[GCG_TOKEN_COUNTER]}`"""

    expr: str
    source: str


Token: typing.TypeAlias = (
    TextToken
    | NewlineToken
    | TagOpenToken
    | TagCloseToken
    | BraceToken
    | HashParamToken
    | HashExpressionToken
    | DollarToken
)


def is_ident_start(char: str) -> bool:
    return char.isascii() and (char.isalpha() or char == "_")


def is_ident_char(char: str) -> bool:
    return char.isascii() and (char.isalnum() or char == "_")


def is_digit(char: str) -> bool:
    return "0" <= char <= "9"


class Scanner:
    """字符串上的游标，提供词法分析和花括号内容分析共用的基本操作"""

    def __init__(self, text: str, pos: int = 0):
        self.text: str = text
        self.pos: int = pos

    def at_end(self) -> bool:
        return self.pos >= len(self.text)

    def peek(self, offset: int = 0) -> str:
        """越界时返回空字符串"""
        index = self.pos + offset
        return self.text[index] if index < len(self.text) else ""

    def startswith(self, prefix: str) -> bool:
        return self.text.startswith(prefix, self.pos)

    def accept(self, prefix: str) -> bool:
        if self.startswith(prefix):
            self.pos += len(prefix)
            return True
        return False

    def take_while(self, predicate: typing.Callable[[str], bool]) -> str:
        start = self.pos
        while not self.at_end() and predicate(self.text[self.pos]):
            self.pos += 1
        return self.text[start : self.pos]

    def skip_spaces(self) -> int:
        return len(self.take_while(str.isspace))

    def ident(self, *, allow_hyphen: bool = False) -> str | None:
        if not is_ident_start(self.peek()):
            return None
        return self.take_while(lambda c: is_ident_char(c) or (allow_hyphen and c == "-"))

    def balanced_brace(self) -> str | None:
        """当前位置为 `{` 时，读取到与之配对的 `}`，返回不含最外层花括号的内容；不配对时不移动游标"""
        depth = 0
        for index in range(self.pos, len(self.text)):
            char = self.text[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    content = self.text[self.pos + 1 : index]
                    self.pos = index + 1
                    return content
        return None

    def bracketed(self, open_: str, close: str, forbidden: str) -> str | None:
        """读取 open_ 内容 close，内容不能含 forbidden 中的字符；失败时不移动游标"""
        if not self.startswith(open_):
            return None
        start = self.pos + len(open_)
        index = start
        while index < len(self.text) and self.text[index] not in forbidden:
            if self.text.startswith(close, index):
                self.pos = index + len(close)
                return self.text[start:index]
            index += 1
        return None


class Lexer:
    def __init__(self, dialect: Dialect, *, percent_as_plain: bool = False):
        self.__dialect: Dialect = dialect
        self.__percent_as_plain: bool = percent_as_plain
        specials = "<{\n\r"
        if dialect.backslash_newline:
            specials += "\\"
        if dialect.hash_params:
            specials += "#"
        if dialect.dollar_references:
            specials += "$"
        self.__specials: frozenset[str] = frozenset(specials)

    def tokenize(self, text: str) -> list[Token]:
        tokens: list[Token] = []
        scanner = Scanner(text)
        while not scanner.at_end():
            plain = scanner.take_while(lambda c: c not in self.__specials)
            if plain != "":
                self.__append_text(tokens, plain)
                continue
            start = scanner.pos
            token = self.__special(scanner)
            if token is None:
                scanner.pos = start + 1
                self.__append_text(tokens, text[start])
            else:
                tokens.append(token)
        return tokens

    @staticmethod
    def __append_text(tokens: list[Token], value: str) -> None:
        if len(tokens) != 0 and isinstance(last := tokens[-1], TextToken):
            tokens[-1] = TextToken(last.value + value)
        else:
            tokens.append(TextToken(value))

    def __special(self, scanner: Scanner) -> Token | None:
        """识别当前位置的特殊记号，失败时返回 None，由调用方回溯"""
        start = scanner.pos
        match scanner.peek():
            case "\r" | "\n":
                if not scanner.accept("\r\n"):
                    scanner.pos += 1
                return NewlineToken(scanner.text[start : scanner.pos])
            case "\\":
                return NewlineToken("\\n") if scanner.accept("\\n") else None
            case "<":
                token = self.__tag_close(scanner)
                if token is None:
                    scanner.pos = start
                    return self.__tag_open(scanner)
                return token
            case "{":
                content = scanner.balanced_brace()
                return None if content is None else BraceToken(content, scanner.text[start : scanner.pos])
            case "#":
                return self.__hash(scanner)
            case "$":
                return self.__dollar(scanner)
            case _:
                return None

    @staticmethod
    def __tag_close(scanner: Scanner) -> TagCloseToken | None:
        start = scanner.pos
        if not scanner.accept("</"):
            return None
        name = scanner.ident()
        if name is None:
            return None
        _ = scanner.skip_spaces()
        if not scanner.accept(">"):
            return None
        return TagCloseToken(name, scanner.text[start : scanner.pos])

    @staticmethod
    def __tag_value(scanner: Scanner) -> str:
        quote = scanner.peek()
        if quote in ('"', "'"):
            end = scanner.text.find(quote, scanner.pos + 1)
            if end != -1:
                value = scanner.text[scanner.pos + 1 : end]
                scanner.pos = end + 1
                return value
        start = scanner.pos
        while not scanner.at_end():
            char = scanner.peek()
            if char.isspace() or char in "<>" or (char == "/" and scanner.peek(1) == ">"):
                break
            scanner.pos += 1
        return scanner.text[start : scanner.pos]

    def __tag_open(self, scanner: Scanner) -> TagOpenToken | None:
        start = scanner.pos
        if not scanner.accept("<"):
            return None
        name = scanner.ident()
        if name is None:
            return None
        value = None
        if scanner.peek() in ("=", ":"):
            scanner.pos += 1
            value = self.__tag_value(scanner)
        attrs: list[tuple[str, str]] = []
        while True:
            before = scanner.pos
            if scanner.skip_spaces() == 0:
                break
            attr = scanner.ident(allow_hyphen=True)
            if attr is None or not scanner.accept("="):
                scanner.pos = before
                break
            attrs.append((attr, self.__tag_value(scanner)))
        _ = scanner.skip_spaces()
        self_closing = scanner.accept("/")
        if not scanner.accept(">"):
            return None
        return TagOpenToken(name, value, tuple(attrs), self_closing, scanner.text[start : scanner.pos])

    def __specifier_and_percent(self, scanner: Scanner) -> tuple[str, bool]:
        specifier = scanner.bracketed("[", "]", "[")
        percent = not self.__percent_as_plain and scanner.accept("%")
        return specifier if specifier is not None else "", percent

    def __hash(self, scanner: Scanner) -> Token | None:
        start = scanner.pos
        scanner.pos += 1
        if is_digit(scanner.peek()):
            number = int(scanner.take_while(is_digit))
            specifier, percent = self.__specifier_and_percent(scanner)
            return HashParamToken(number, specifier, percent, scanner.text[start : scanner.pos])
        if scanner.peek() == "{" and (expr := scanner.balanced_brace()) is not None:
            _ = self.__specifier_and_percent(scanner)
            return HashExpressionToken(expr, scanner.text[start : scanner.pos])
        return None

    @staticmethod
    def __dollar(scanner: Scanner) -> DollarToken | None:
        start = scanner.pos
        scanner.pos += 1
        expr = scanner.bracketed("{[", "]}", "[]{}")
        if expr is None:
            expr = scanner.bracketed("[", "]", "[")
        if expr is None:
            return None
        return DollarToken(expr, scanner.text[start : scanner.pos])
