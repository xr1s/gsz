"""绳网"""

from __future__ import annotations

import functools
import typing

from .. import filecfg
from .base import View

if typing.TYPE_CHECKING:
    import collections.abc


class InterKnotConfig(View[filecfg.InterKnotConfig]):
    Excel: typing.Final = filecfg.InterKnotConfig

    @property
    def id(self) -> int:
        return self._excel.id_

    @functools.cached_property
    def poster(self) -> str:
        return self._game.text(self._excel.poster)

    @functools.cached_property
    def title(self) -> str:
        return self._game.text(self._excel.title)

    @functools.cached_property
    def text(self) -> str:
        return self._game.text(self._excel.text)

    @property
    def image(self) -> str:
        return self._excel.image

    @functools.cached_property
    def __comments(self) -> list[PostCommentConfig]:
        return self._game.post_comment_config_by_group.get(self._excel.comment_id)

    def comments(self) -> collections.abc.Iterable[PostCommentConfig]:
        return iter(self.__comments)

    @functools.cached_property
    def post_script(self) -> str:
        return self._game.text(self._excel.script)

    @functools.cached_property
    def replies(self) -> tuple[str, str] | None:
        if self._excel.reply_1 == "" and self._excel.reply_2 == "":
            return None
        reply_1 = self._game.text(self._excel.reply_1)
        reply_2 = self._game.text(self._excel.reply_2)
        if reply_1 == "" and reply_2 == "":
            return None
        return reply_1, reply_2

    @property
    def same_follow_up(self) -> bool:
        return self._excel.follow_up_1 == self._excel.follow_up_2

    @functools.cached_property
    def __follow_up(self) -> tuple[list[PostCommentConfig], list[PostCommentConfig]] | None:
        if self._excel.follow_up_1 == 0 and self._excel.follow_up_2 == 0:
            return None
        comments_under_post = self._game.post_comment_config_by_group
        follow_up_1 = comments_under_post.get(self._excel.follow_up_1)
        if self.same_follow_up:
            follow_up_2 = follow_up_1
        elif self._excel.follow_up_2 == 0:
            follow_up_2 = []
        else:
            follow_up_2 = comments_under_post.get(self._excel.follow_up_2)
        if len(follow_up_1) == 0 and len(follow_up_2) == 0:
            return None
        return follow_up_1, follow_up_2

    def follow_up(self) -> tuple[list[PostCommentConfig], list[PostCommentConfig]] | None:
        if self.__follow_up is None:
            return None
        follow_up_1, follow_up_2 = self.__follow_up
        if self.same_follow_up:
            return follow_up_1, follow_up_1
        return follow_up_1, follow_up_2


class PostCommentConfig(View[filecfg.PostCommentConfig]):
    Excel: typing.Final = filecfg.PostCommentConfig

    @property
    def group_id(self) -> int:
        return self._excel.group_id

    @functools.cached_property
    def commentator(self) -> str:
        return self._game.text(self._excel.commentator)

    @functools.cached_property
    def text(self) -> str:
        return self._game.text(self._excel.text)
