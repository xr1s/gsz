import dataclasses
import pathlib

import gsz.format
import gsz.gi
import gsz.sr
import gsz.zzz

Game = gsz.gi.GameData | gsz.sr.GameData | gsz.zzz.GameData


def load_game(base: pathlib.Path) -> Game:
    if base.joinpath("FileCfg").exists():
        return gsz.zzz.GameData(base)
    if base.joinpath("ExcelOutput").exists():
        return gsz.sr.GameData(base)
    if base.joinpath("ExcelBinOutput").exists():
        return gsz.gi.GameData(base)
    raise SystemExit(f"无法识别的 GameData 目录：{base}")


@dataclasses.dataclass(frozen=True)
class Context:
    game: Game | None
    formatter: gsz.format.Formatter

    @classmethod
    def load(cls, base: pathlib.Path | None) -> "Context":
        game = None if base is None else load_game(base)  # 下载社媒等命令不需要 GameData
        dialect = gsz.format.STAR_RAIL
        context = None
        match game:
            case gsz.gi.GameData():
                dialect = gsz.format.GENSHIN_IMPACT
            case gsz.sr.GameData():
                context = game
            case gsz.zzz.GameData():
                dialect = gsz.format.ZENLESS_ZONE_ZERO
            case None:
                pass
        formatter = gsz.format.Formatter(gsz.format.TerminalRenderer(), dialect=dialect, context=context)
        return cls(game=game, formatter=formatter)

    def sr(self) -> gsz.sr.GameData:
        if not isinstance(self.game, gsz.sr.GameData):
            raise SystemExit("需要 `--base <TurnBasedGameData>`")
        return self.game

    def zzz(self) -> gsz.zzz.GameData:
        if not isinstance(self.game, gsz.zzz.GameData):
            raise SystemExit("需要 `--base <ZenlessData>`")
        return self.game
