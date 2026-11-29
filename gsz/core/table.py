"""
数据表与索引描述符

在 GameData 类体中声明：

```python
class GameData:
    achievement_data = Table(view.AchievementData)
    \"\"\"成就列表\"\"\"

    achievement_data_by_series = Index(achievement_data, key=lambda achievement: achievement.series_id)
    \"\"\"按成就系列分组\"\"\"
```

- 属性名决定数据文件名（可用 file_name 参数覆盖），描述符在 __set_name__ 时登记到 GameData 上
- 第一次通过实例访问时加载数据，绑定结果缓存在实例的 __dict__ 中，不同 GameData 实例互不影响
- 表的键类型由 View 绑定的数据结构决定：ModelID 为 int，ModelStringID 为 str，ModelMainSubID 为 (main_id, sub_id)
"""

from __future__ import annotations

import collections.abc
import itertools
import typing

import typing_extensions

K = typing.TypeVar("K", bound=collections.abc.Hashable)
IK = typing.TypeVar("IK", bound=collections.abc.Hashable)
K_co = typing.TypeVar("K_co", bound=collections.abc.Hashable, covariant=True)
M_co = typing.TypeVar("M_co", covariant=True)
V = typing.TypeVar("V")


class Keyed(typing.Protocol[K_co]):
    """表中每一行数据结构都需要提供唯一键"""

    @property
    def key(self) -> K_co: ...


class IntKeyed(Keyed[int], typing.Protocol): ...


class StrKeyed(Keyed[str], typing.Protocol): ...


class PairKeyed(Keyed[tuple[int, int]], typing.Protocol): ...


class ViewOf(typing.Protocol[M_co]):
    """View 类型的约束：持有一行数据结构 _excel"""

    @property
    def _excel(self) -> M_co: ...


VI = typing.TypeVar("VI", bound=ViewOf[IntKeyed])
VS = typing.TypeVar("VS", bound=ViewOf[StrKeyed])
VP = typing.TypeVar("VP", bound=ViewOf[PairKeyed])


class Source(typing.Protocol):
    """GameData 需要实现的数据源接口"""

    def load_table(self, model: type[typing.Any], file_name: str) -> collections.abc.Sequence[Keyed[typing.Any]]:
        """
        读取 file_name 对应的数据文件并校验为 model 列表
        file_name 不带目录和后缀，例如 AchievementData
        文件不存在时返回空列表
        """
        ...

    def table_file_name(self, attr_name: str) -> str:
        """由 GameData 上的属性名推导数据文件名"""
        ...


class TableLoadError(Exception):
    """数据表此前已经加载失败，原始异常见 __cause__"""

    def __init__(self, name: str):
        super().__init__(f"{name} 数据加载失败")
        self.name: str = name


class Registry:
    """记录 GameData 类上声明的所有表，便于遍历"""

    def __init__(self) -> None:
        self.tables: dict[str, Table[typing.Any, typing.Any]] = {}


REGISTRY_ATTR = "__gsz_tables__"


def tables_of(owner: type) -> collections.abc.Mapping[str, Table[typing.Any, typing.Any]]:
    """返回 GameData 类上声明的所有表，键为属性名"""
    registry: Registry | None = owner.__dict__.get(REGISTRY_ATTR)
    return {} if registry is None else registry.tables


class Table(typing.Generic[K, V]):
    """
    数据表描述符，接受 View 类型
    View 类型需要通过 Excel 类变量绑定数据结构类型
    """

    @typing.overload
    def __init__(self: Table[int, VI], view: type[VI], file_name: str | None = None) -> None: ...
    @typing.overload
    def __init__(self: Table[str, VS], view: type[VS], file_name: str | None = None) -> None: ...
    @typing.overload
    def __init__(self: Table[tuple[int, int], VP], view: type[VP], file_name: str | None = None) -> None: ...
    def __init__(self, view: type[typing.Any], file_name: str | None = None) -> None:
        self.view: type[V] = view
        self.model: type[typing.Any] = view.Excel
        self.file_name: str | None = file_name
        self.name: str = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name
        registry = owner.__dict__.get(REGISTRY_ATTR)
        if registry is None:
            registry = Registry()
            setattr(owner, REGISTRY_ATTR, registry)
        registry.tables[name] = self

    @typing.overload
    def __get__(self, game: None, owner: type) -> typing_extensions.Self: ...
    @typing.overload
    def __get__(self, game: Source, owner: type) -> BoundTable[K, V]: ...
    def __get__(self, game: Source | None, owner: type) -> typing_extensions.Self | BoundTable[K, V]:
        if game is None:
            return self
        bound = BoundTable[K, V](game, self)
        game.__dict__[self.name] = bound
        return bound


class BoundTable(typing.Generic[K, V]):
    """绑定到某个 GameData 实例的数据表，首次查询时加载"""

    def __init__(self, game: Source, table: Table[K, V]):
        self.__game: Source = game
        self.__table: Table[K, V] = table
        self.__rows: dict[K, Keyed[K]] | None = None
        self.__groups: dict[int, list[Keyed[K]]] | None = None
        self.__error: Exception | None = None

    def __load(self) -> dict[K, Keyed[K]]:
        if self.__rows is not None:
            return self.__rows
        if self.__error is not None:
            raise TableLoadError(self.__table.name) from self.__error
        table = self.__table
        file_name = table.file_name or self.__game.table_file_name(table.name)
        try:
            rows = self.__game.load_table(table.model, file_name)
        except Exception as exc:
            self.__error = exc
            raise
        self.__rows = {row.key: row for row in rows}
        return self.__rows

    def __wrap(self, row: Keyed[K]) -> V:
        return self.__table.view(self.__game, row)  # pyright: ignore[reportCallIssue]

    def get(self, key: K) -> V | None:
        """按键查找，找不到返回 None"""
        row = self.__load().get(key)
        return None if row is None else self.__wrap(row)

    def __getitem__(self, key: K) -> V:
        """按键查找，找不到抛出 KeyError"""
        return self.__wrap(self.__load()[key])

    def __contains__(self, key: K) -> bool:
        return key in self.__load()

    def __len__(self) -> int:
        return len(self.__load())

    def get_many(self, keys: collections.abc.Iterable[K]) -> list[V]:
        """按键批量查找，任意一个找不到都抛出 KeyError"""
        rows = self.__load()
        return [self.__wrap(rows[key]) for key in keys]

    def all(self) -> collections.abc.Iterator[V]:
        """按数据文件中的顺序遍历全表"""
        return map(self.__wrap, self.__load().values())

    def keys(self) -> collections.abc.KeysView[K]:
        return self.__load().keys()

    def group(self: BoundTable[tuple[int, int], V], main_id: int) -> list[V]:
        """二元键的表中，main_id 相同的所有行，按数据文件中的顺序"""
        if self.__groups is None:
            self.__groups = {}
            for (main, _), row in self.__load().items():
                self.__groups.setdefault(main, []).append(row)
        return [self.__wrap(row) for row in self.__groups.get(main_id, ())]


class Chain(typing.Generic[K, V]):
    """
    把多个键类型、View 类型相同的数据表串联成一个只读视图描述符
    查找时按参数顺序依次查找，返回第一个找到的
    """

    def __init__(self, table: Table[K, V], *tables: Table[K, V]):
        self.tables: tuple[Table[K, V], ...] = (table, *tables)
        self.name: str = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    @typing.overload
    def __get__(self, game: None, owner: type) -> typing_extensions.Self: ...
    @typing.overload
    def __get__(self, game: Source, owner: type) -> BoundChain[K, V]: ...
    def __get__(self, game: Source | None, owner: type) -> typing_extensions.Self | BoundChain[K, V]:
        if game is None:
            return self
        tables: list[BoundTable[K, V]] = [getattr(game, table.name) for table in self.tables]
        bound = BoundChain(tables)
        game.__dict__[self.name] = bound
        return bound


class BoundChain(typing.Generic[K, V]):
    def __init__(self, tables: list[BoundTable[K, V]]):
        self.__tables: list[BoundTable[K, V]] = tables

    def get(self, key: K) -> V | None:
        """按键依次在各表中查找，都找不到返回 None"""
        return next((row for table in self.__tables if (row := table.get(key)) is not None), None)

    def __getitem__(self, key: K) -> V:
        """按键依次在各表中查找，都找不到抛出 KeyError"""
        row = self.get(key)
        if row is None:
            raise KeyError(key)
        return row

    def __contains__(self, key: K) -> bool:
        return any(key in table for table in self.__tables)

    def get_many(self, keys: collections.abc.Iterable[K]) -> list[V]:
        """按键批量查找，任意一个找不到都抛出 KeyError"""
        return [self[key] for key in keys]

    def all(self) -> collections.abc.Iterator[V]:
        """依次遍历各表"""
        return itertools.chain.from_iterable(table.all() for table in self.__tables)


class Index(typing.Generic[IK, V]):
    """
    在一个或多个数据表上建立的分组索引描述符

    key 返回 None 的行不进入索引；一行对应多个键时用 keys
    多个数据表按参数顺序依次遍历
    """

    @typing.overload
    def __init__(
        self,
        table: Table[typing.Any, V] | Chain[typing.Any, V],
        *tables: Table[typing.Any, V] | Chain[typing.Any, V],
        key: collections.abc.Callable[[V], IK | None],
    ) -> None: ...
    @typing.overload
    def __init__(
        self,
        table: Table[typing.Any, V] | Chain[typing.Any, V],
        *tables: Table[typing.Any, V] | Chain[typing.Any, V],
        keys: collections.abc.Callable[[V], collections.abc.Iterable[IK]],
    ) -> None: ...
    def __init__(
        self,
        table: Table[typing.Any, V] | Chain[typing.Any, V],
        *tables: Table[typing.Any, V] | Chain[typing.Any, V],
        key: collections.abc.Callable[[V], IK | None] | None = None,
        keys: collections.abc.Callable[[V], collections.abc.Iterable[IK]] | None = None,
    ) -> None:
        self.tables: tuple[Table[typing.Any, V] | Chain[typing.Any, V], ...] = (table, *tables)
        if keys is not None:
            self.keys: collections.abc.Callable[[V], collections.abc.Iterable[IK]] = keys
        else:
            assert key is not None
            single = key
            self.keys = lambda row: () if (value := single(row)) is None else (value,)
        self.name: str = ""

    def __set_name__(self, owner: type, name: str) -> None:
        self.name = name

    @typing.overload
    def __get__(self, game: None, owner: type) -> typing_extensions.Self: ...
    @typing.overload
    def __get__(self, game: Source, owner: type) -> BoundIndex[IK, V]: ...
    def __get__(self, game: Source | None, owner: type) -> typing_extensions.Self | BoundIndex[IK, V]:
        if game is None:
            return self
        groups: dict[IK, list[V]] = {}
        for table in self.tables:
            bound_table: BoundTable[typing.Any, V] | BoundChain[typing.Any, V] = getattr(game, table.name)
            for row in bound_table.all():
                for key in self.keys(row):
                    groups.setdefault(key, []).append(row)
        bound = BoundIndex(groups)
        game.__dict__[self.name] = bound
        return bound


class BoundIndex(typing.Generic[IK, V]):
    def __init__(self, groups: dict[IK, list[V]]):
        self.__groups: dict[IK, list[V]] = groups

    def get(self, key: IK) -> list[V]:
        """键对应的所有行，找不到返回空列表"""
        return list(self.__groups.get(key, ()))

    def first(self, key: IK) -> V | None:
        """键对应的第一行，找不到返回 None"""
        rows = self.__groups.get(key)
        return None if rows is None else rows[0]

    def __contains__(self, key: IK) -> bool:
        return key in self.__groups

    def keys(self) -> collections.abc.KeysView[IK]:
        return self.__groups.keys()
