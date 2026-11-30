import dataclasses

import tyro

import gsz.sr
import gsz.sr.excel
import gsz.zzz

from .context import Context


@dataclasses.dataclass
class Text:
    """按哈希查询 TextMap"""

    hashes: tyro.conf.Positional[tuple[str, ...]]
    """星穹铁道为整数哈希，绝区零为字符串键"""

    def run(self, ctx: Context):
        match ctx.game:
            case gsz.sr.GameData():
                if not all(hash.isdecimal() for hash in self.hashes):
                    raise SystemExit("星穹铁道 TextMap 只接受整数哈希")
                texts = (ctx.game.text(gsz.sr.excel.base.TextHash(hash=int(hash))) for hash in self.hashes)
                print("\n".join(texts))
            case gsz.zzz.GameData():
                print("\n".join(ctx.game.text(hash) for hash in self.hashes))
            case _:
                raise SystemExit("需要 `--base <TurnBasedGameData | ZenlessData>`")
