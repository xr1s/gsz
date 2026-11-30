import dataclasses

import tyro

from ..context import Context


@dataclasses.dataclass
class Talk:
    """按 ID 打印对话"""

    ids: tyro.conf.Positional[tuple[int, ...]]

    def run(self, ctx: Context):
        game = ctx.sr()
        for id in self.ids:
            talk = game.talk_sentence_config.get(id)
            if talk is None:
                raise SystemExit(f"不存在对话：{id}")
            print(f"{talk.name}：{talk.text}")
