import collections
import dataclasses

from ..context import Context


@dataclasses.dataclass
class Book:
    """书籍"""

    title: str | None = None
    """书名，精确匹配"""
    world: int | str | None = None
    """世界编号或名字"""
    pretty: bool = False
    """输出终端可读的正文，而不是 wikitext"""
    cure: bool = False
    """输出疗伤道具的描述"""

    def run(self, ctx: Context):
        game = ctx.sr()
        if self.cure:
            for item in game.item_cure_info_data.all():
                if self.title is not None and item.title != self.title:
                    continue
                if self.pretty:
                    print(ctx.formatter.format(item.desc), end="\n\n")
                else:
                    print(item.wiki(), end="\n\n")
            return
        if self.title is not None:
            for series in game.book_series_config_by_name.get(self.title):
                if self.pretty:
                    for book in series.books():
                        print(ctx.formatter.format(book.content))
                else:
                    print(series.wiki(), end="\n\n")
            return
        counter = collections.Counter[int]()
        for series in game.book_series_config.all():
            series_world = series.world()
            sort_in_world = None
            if series.is_show_in_bookshelf:
                counter[series_world.id] += 1
                sort_in_world = series_world.id * 1000 + counter[series_world.id]
            match self.world:
                case int():
                    if self.world != series_world.id:
                        continue
                case str():
                    if self.world != series_world.name:
                        continue
                case None:
                    pass
            if self.pretty:
                for book in series.books():
                    print(ctx.formatter.format(book.content), end="\n\n")
                continue
            print(series.wiki(sort_in_world=sort_in_world), end="\n\n")
