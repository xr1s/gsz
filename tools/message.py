import dataclasses

import gsz.sr
import gsz.zzz

from .context import Context


@dataclasses.dataclass
class Message:
    """短信"""

    contacts_name: str | None = None
    """联系人名，精确匹配"""
    section_id: int | None = None
    """只输出指定的短信段落（仅星穹铁道）"""

    def run(self, ctx: Context):
        match ctx.game:
            case gsz.sr.GameData():
                self.run_sr(ctx, ctx.game)
            case gsz.zzz.GameData():
                self.run_zzz(ctx, ctx.game)
            case _:
                raise SystemExit("需要 `--base <TurnBasedGameData | ZenlessData>`")

    def run_sr(self, ctx: Context, game: gsz.sr.GameData):
        if self.section_id is not None:
            section = game.message_section_config.get(self.section_id)
            if section is not None:
                print(section.wiki())
            return
        for contacts in game.message_contacts_config.all():
            if self.contacts_name is not None and ctx.formatter.format(contacts.name) != self.contacts_name:
                continue
            print(contacts.wiki(), end="\n\n")

    def run_zzz(self, ctx: Context, game: gsz.zzz.GameData):
        for npc in game.message_npc.all():
            if self.contacts_name is not None and ctx.formatter.format(npc.name) != self.contacts_name:
                continue
            print(npc.wiki(), end="\n\n")
