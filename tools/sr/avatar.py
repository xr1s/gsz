import dataclasses
import itertools

from ..context import Context


@dataclasses.dataclass
class Avatar:
    """角色"""

    name: str | None = None
    """角色名，精确匹配"""

    def run(self, ctx: Context):
        game = ctx.sr()
        for avatar in itertools.chain(game.avatar_config.all(), game.avatar_config_ld.all()):
            if self.name is not None and ctx.formatter.format(avatar.name) != self.name:
                continue
            print(avatar.wiki(), end="\n\n")
