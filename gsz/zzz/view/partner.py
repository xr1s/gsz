from __future__ import annotations

import functools
import typing

from .. import filecfg
from .base import View


class PartnerConfig(View[filecfg.PartnerConfig]):
    Excel: typing.Final = filecfg.PartnerConfig

    @functools.cached_property
    def name(self) -> str:
        return self._game.text(self._excel.name)

    @property
    def icon(self) -> str:
        return self._excel.icon
