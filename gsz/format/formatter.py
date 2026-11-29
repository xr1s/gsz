from __future__ import annotations

import typing

from .context import GameContext, GenderOrder, NullContext, ParamValue
from .renderer import RenderContext, Renderer
from .resolver import Resolver

if typing.TYPE_CHECKING:
    import collections.abc

    from .dialect import Dialect


class Formatter:
    """
    把 TextMap 文本格式化为指定输出格式

    处理分三步：语法分析得到语法树，语义解析替换参数与变量，最后交给渲染器输出。

    >>> from gsz.format import STAR_RAIL, Formatter, PlainRenderer
    >>> Formatter(PlainRenderer(), dialect=STAR_RAIL).format("造成#1[i]%基础伤害", [18])
    '造成1,800%基础伤害'
    """

    def __init__(
        self,
        renderer: Renderer,
        *,
        dialect: Dialect,
        context: GameContext | None = None,
        gender_order: GenderOrder = GenderOrder.Preserve,
        percent_as_plain: bool = False,
    ):
        """
        :param context: 游戏数据，用于效果说明、TEXTJOIN 等
        :param gender_order: `{F#...}{M#...}` 的输出顺序
        :param percent_as_plain: `#1%` 中的 `%` 是否当作普通文本（不乘以 100）
        """
        self.__renderer: Renderer = renderer
        self.__context: GameContext = context if context is not None else NullContext()
        self.__resolver: Resolver = Resolver(dialect, self.__context, percent_as_plain=percent_as_plain)
        self.__dialect: Dialect = dialect
        self.__gender_order: GenderOrder = gender_order

    @property
    def renderer(self) -> Renderer:
        return self.__renderer

    def format(
        self,
        text: str,
        params: collections.abc.Sequence[ParamValue] = (),
        *,
        images: collections.abc.Sequence[str] | None = None,
    ) -> str:
        """
        :param params: 格式化参数，`#1` 对应 `params[0]`，`{0}` 也对应 `params[0]`
        :param images: 书籍中 `{Img#1}` 对应的图片路径，`{Img#1}` 对应 `images[0]`
        """
        nodes = self.__resolver.resolve(self.__resolver.parse(text), params, images if images is not None else ())
        ctx = RenderContext(self.__dialect, self.__context, self.__gender_order)
        return self.__renderer.render(nodes, ctx)
