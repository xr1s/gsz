import dataclasses
import pathlib
import typing

import tyro

from .context import Context
from .message import Message
from .social_media import SocialMedia
from .sr.achievement import Achievement
from .sr.avatar import Avatar
from .sr.book import Book
from .sr.challenge import Challenge
from .sr.monster import Monster
from .sr.rogue import Extrapolation, Formula, Miracle, RogueBuff, RogueEvent, RogueNpc, RogueTournEvent
from .sr.talk import Talk
from .text import Text
from .zzz.inter_knot import InterKnot

Command = (
    Achievement
    | Avatar
    | Book
    | Challenge
    | Extrapolation
    | Formula
    | InterKnot
    | Message
    | Miracle
    | Monster
    | RogueBuff
    | RogueEvent
    | RogueNpc
    | RogueTournEvent
    | SocialMedia
    | Talk
    | Text
)


@dataclasses.dataclass
class Args:
    """GSZ 游戏数据工具"""

    command: tyro.conf.OmitSubcommandPrefixes[Command]
    base: typing.Annotated[pathlib.Path | None, tyro.conf.arg(aliases=["-b"], metavar="PATH")] = None
    """GameData 根目录，自动识别原神、星穹铁道、绝区零"""


def main():
    args = tyro.cli(Args, config=(tyro.conf.CascadeSubcommandArgs,))
    args.command.run(Context.load(args.base))


if __name__ == "__main__":
    main()
