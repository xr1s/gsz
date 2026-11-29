"""数据文件读取"""

from __future__ import annotations

import json
import typing

import pydantic

if typing.TYPE_CHECKING:
    import pathlib

M = typing.TypeVar("M")


def load_rows(model: type[M], path: pathlib.Path) -> list[M]:
    """
    读取一个数据文件并校验为 model 列表

    具体的结构是一个巨大的 JSON Array
    Array 中的每一项都是一个 Object，包含需要的数据
    每个 Object 都会有唯一键（单个 ID，或 ID 与 SubID 的二元组，字段名未必就是 ID）

    ```json
    [
        {"ID": 1001, "Lv": 1, "Attr": ""},
        {"ID": 1001, "Lv": 2, "Attr": ""},
        {"ID": 1010, "Lv": 1, "Attr": ""}
    ]
    ```

    较早的版本（如 SR 2.3 及之前）结构是以 ID 为键的 Object，二元键的表则嵌套两层
    ```json
    {
        "1001": {"ID": 1001, "Attr": ""},
        "1010": {"ID": 1010, "Attr": ""}
    }
    ```
    ```json
    {
        "1001": {
            "1": {"ID": 1001, "Lv": 1, "Attr": ""},
            "2": {"ID": 1001, "Lv": 2, "Attr": ""}
        }
    }
    ```
    """
    excels = json.loads(path.read_bytes())
    # 数据中偶尔混有 null（例如 SR 的 ItemConfigAvatarSkin.json），过滤掉
    if isinstance(excels, list):
        rows = pydantic.TypeAdapter(list[model | None]).validate_python(excels)
        return [row for row in rows if row is not None]
    try:
        return list(pydantic.TypeAdapter(dict[str, model]).validate_python(excels).values())
    except pydantic.ValidationError as exc:
        try:
            nested = pydantic.TypeAdapter(dict[str, dict[str, model]]).validate_python(excels)
        except pydantic.ValidationError as nested_exc:
            raise nested_exc from exc
        return [row for group in nested.values() for row in group.values()]
