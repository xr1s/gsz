import dataclasses
import itertools

from ..context import Context


@dataclasses.dataclass
class Miracle:
    """模拟宇宙 / 差分宇宙 奇物"""

    def run(self, ctx: Context):
        game = ctx.sr()
        dedup_miracle_names = set[str]()
        miracles = [
            dedup_miracle_names.add(miracle.name) or miracle
            for miracle in itertools.chain(
                game.rogue_handbook_miracle.all(),
                game.rogue_tourn_handbook_miracle.all(),
            )
            if miracle.name != "" and miracle.name not in dedup_miracle_names
        ]
        for miracle in miracles:
            print(miracle.wiki(), end="\n\n")


@dataclasses.dataclass
class RogueEvent:
    """模拟宇宙事件"""

    title: str | None = None
    """事件名，精确匹配"""
    debug: bool = False

    def run(self, ctx: Context):
        game = ctx.sr()
        if self.title is not None:
            for event in game.rogue_hand_book_event_by_name.get(self.title):
                types = list(event.types())
                for index, dialogue in enumerate(event.dialogues()):
                    if index < len(types):
                        print(types[index].title)
                    print(dialogue.dialogue_path)
                    print(dialogue.option_path)
                    print(dialogue.wiki(debug=self.debug), end="\n\n")
            return
        for event in game.rogue_hand_book_event.all():
            print(event.name, end="")
            for dialogue in event.dialogues():
                print(dialogue.wiki(debug=self.debug), end="\n\n")


@dataclasses.dataclass
class RogueTournEvent:
    """差分宇宙事件"""

    title: str | None = None
    """事件名，精确匹配"""
    debug: bool = False

    def run(self, ctx: Context):
        game = ctx.sr()
        if self.title is not None:
            wikis: list[str] = []
            for event in game.rogue_tourn_hand_book_event_by_name.get(self.title):
                for dialogue in event.dialogues():
                    print(dialogue.dialogue_path)
                    print(dialogue.option_path)
                    wikis.append(dialogue.wiki(debug=self.debug))
            if len(wikis) == 2:
                if wikis[0] == wikis[1]:
                    print("差分宇宙", wikis[0], end="\n\n")
                else:
                    print("人间喜剧:", wikis[0], end="\n\n")
                    print("千面英雄:", wikis[1], end="\n\n")
            else:
                for wiki in wikis:
                    print(wiki, end="\n\n")
            return
        for event in game.rogue_tourn_hand_book_event.all():
            print(event.name, end="")
            for dialogue in event.dialogues():
                print(dialogue.wiki(debug=self.debug), end="\n\n")


@dataclasses.dataclass
class RogueNpc:
    """模拟宇宙 / 差分宇宙 NPC 对话"""

    def run(self, ctx: Context):
        game = ctx.sr()
        for npc in itertools.chain(game.rogue_npc.all(), game.rogue_tourn_npc.all(), game.rogue_magic_npc.all()):
            for dialogue in npc.dialogue_list():
                print(npc.name, dialogue.dialogue_path, end=" ")
                print(dialogue.wiki(debug=True), end="\n\n")


@dataclasses.dataclass
class RogueBuff:
    """模拟宇宙 / 差分宇宙 祝福"""

    def run(self, ctx: Context):
        game = ctx.sr()
        dedup_buff_names = set[str]()
        buffs = [
            dedup_buff_names.add(buff.name) or buff
            for buff in itertools.chain(game.rogue_buff.all(), game.rogue_tourn_buff.all())
            if buff.name != "" and buff.name not in dedup_buff_names
        ]
        for buff in buffs:
            print(buff.wiki(), end="\n\n")


@dataclasses.dataclass
class Formula:
    """差分宇宙方程"""

    def run(self, ctx: Context):
        for formula in ctx.sr().rogue_tourn_formula.all():
            print(formula.wiki(), end="\n\n")


@dataclasses.dataclass
class Extrapolation:
    """差分宇宙周期演算"""

    def run(self, ctx: Context):
        for challenge in ctx.sr().rogue_tourn_weekly_challenge.all():
            print(challenge.wiki(), end="\n\n")
