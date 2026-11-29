"""
游戏 TextMap 文本格式化

支持星穹铁道、原神、绝区零的富文本标签、花括号变量、格式化参数等语法，可输出纯文本、终端高亮、MediaWiki、Markdown。
自定义输出格式时继承 `Renderer` 并覆盖需要支持的节点方法，构造实例传给 `Formatter`。
"""

from . import ast
from .context import GameContext, GenderOrder, NullContext, ParamValue
from .dialect import GENSHIN_IMPACT, STAR_RAIL, ZENLESS_ZONE_ZERO, Dialect
from .formatter import Formatter
from .renderer import RenderContext, Renderer
from .renderers import MarkdownRenderer, MediaWikiRenderer, PlainRenderer, TerminalRenderer
from .resolver import format_param
from .width import strip_ansi, text_width

__all__ = [
    "GENSHIN_IMPACT",
    "STAR_RAIL",
    "ZENLESS_ZONE_ZERO",
    "Dialect",
    "Formatter",
    "GameContext",
    "GenderOrder",
    "MarkdownRenderer",
    "MediaWikiRenderer",
    "NullContext",
    "ParamValue",
    "PlainRenderer",
    "RenderContext",
    "Renderer",
    "TerminalRenderer",
    "ast",
    "format_param",
    "strip_ansi",
    "text_width",
]
