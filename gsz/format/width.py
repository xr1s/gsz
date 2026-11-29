from __future__ import annotations

import unicodedata

ROMAN_NUMERALS = frozenset("ⅠⅡⅢⅣⅤⅥⅦⅧⅨⅩⅪⅫⅬⅭⅮⅯ")
"""终端中显示宽度不一致的罗马数字，统一按两个字符宽处理"""


def strip_ansi(text: str) -> str:
    """去掉形如 `ESC [ ... m` 的 ANSI 样式序列"""
    output: list[str] = []
    index = 0
    while index < len(text):
        if text[index] == "\033":
            end = text.find("m", index)
            if end != -1:
                index = end + 1
                continue
        output.append(text[index])
        index += 1
    return "".join(output)


def text_width(text: str) -> int:
    """
    估算文本在终端中的显示宽度

    不完全精确，只是为了实现简单。文本宽度与字符类型、终端配置、字体都有关。
    """
    return sum(
        2 if unicodedata.east_asian_width(char) in "AFNW" or char in ROMAN_NUMERALS else 1 for char in strip_ansi(text)
    )
