import dataclasses
import datetime
import typing

from ..context import Context

if typing.TYPE_CHECKING:
    import gsz.sr.view


@dataclasses.dataclass
class Challenge:
    """忘却之庭 / 虚构叙事 / 末日幻影"""

    type: typing.Literal["memory", "story", "boss"] | None = None
    current: bool = False
    """只输出当期"""
    next: bool = False
    """只输出下期"""
    date: str | None = None
    """只输出指定日期（YYYY-MM-DD）开放的期数"""

    def run(self, ctx: Context):
        game = ctx.sr()
        if sum((self.current, self.next, self.date is not None)) > 1:
            raise SystemExit("--current、--next、--date 只能指定一个")
        challenges: list[gsz.sr.view.ChallengeGroupConfig] = []
        if self.type == "memory" or self.type is None:
            challenges.extend(game.challenge_group_config.all())
        if self.type == "story" or self.type is None:
            challenges.extend(game.challenge_story_group_config.all())
        if self.type == "boss" or self.type is None:
            challenges.extend(game.challenge_boss_group_config.all())
        ask_datetime: datetime.datetime | None = None
        if self.date is not None:
            dt = datetime.datetime.strptime(self.date, "%Y-%m-%d").date()  # noqa: DTZ007
            ask_datetime = datetime.datetime.combine(dt, datetime.time(4))
        if self.current or self.next:
            ask_datetime = datetime.datetime.now()  # noqa: DTZ005
            ask_datetime = ask_datetime + datetime.timedelta(days=42 if self.next else 0)
        for challenge in challenges:
            sched = challenge.schedule()
            if ask_datetime is not None and (sched is None or not sched.contains(ask_datetime)):
                continue
            print(challenge.wiki(), end="\n\n")
