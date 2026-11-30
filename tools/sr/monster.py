import dataclasses

from ..context import Context


@dataclasses.dataclass
class Monster:
    """敌人"""

    name: str | None = None
    """敌人名，精确匹配"""

    def run(self, ctx: Context):
        game = ctx.sr()
        monster_name_dedup = set[str]()
        prototypes = [monster.prototype() for monster in game.monster_config.all()]
        prototypes = [
            monster_name_dedup.add(prototype.name) or prototype
            for prototype in prototypes
            if prototype.name not in monster_name_dedup
        ]
        for monster in prototypes:
            if self.name is not None and monster.name != self.name:
                continue
            print(monster.wiki(), end="\n\n")
