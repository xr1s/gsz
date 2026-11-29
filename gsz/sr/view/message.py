from __future__ import annotations

import dataclasses
import functools
import io
import typing

import typing_extensions

from .. import excel
from ..excel import message
from .base import View

if typing.TYPE_CHECKING:
    import collections.abc

    from ...format import Formatter
    from .mission import MainMission


class EmojiConfig(View[excel.EmojiConfig]):
    Excel: typing.Final = excel.EmojiConfig

    @property
    def id(self) -> int:
        return self._excel.id

    __WIKI_MAPPING: dict[int, str] = {
        # 隐藏，仅用于游戏内短信，不可用于玩家之间私聊短信
        30101: "00-01",  # 布洛妮娅（短信对象）-干杯
        30102: "00-02",  # 布洛妮娅（短信对象）-鲜花
        30001: "00-03",  # 艾丝妲（短信对象）-坏笑
        30002: "00-04",  # 阿兰（短信对象）-威胁
        30014: "00-05",  # 花火（短信对象）-照片
        30015: "00-06",  # 花火（短信对象）-照片
        30016: "00-07",  # 花火（短信对象）-照片
        # 帕姆展览馆第1弹 三月七
        101002: "01-01",  # 能量发射
        101003: "01-14",  # 点赞
        101005: "01-16",  # 悄悄话
        30006: "01-15",  # 生气
        101006: "01-11",  # 盯
        30004: "01-09",  # 骄傲
        101007: "01-10",  # 加油
        30005: "01-07",  # 哭
        30003: "01-03",  # 暗中观察
        # 帕姆展览馆第2弹 漫游测试篇
        102001: "02-01",  # 丹恒-思考
        102002: "02-02",  # 姬子-笑
        30007: "02-11",  # 银狼-吹泡泡
        # 帕姆展览馆第3弹 跃迁测试篇
        30201: "03-05",  # 刃-来了
        103002: "03-11",  # 彦卿-哼
        103004: "03-15",  # 星-吃瓜
        103007: "03-09",  # 驭空-叹气
        103013: "03-07",  # 素裳-冲鸭
        # 帕姆展览馆第5弹 呜呜伯
        106001: "05-01",  # 委屈
        106002: "05-02",  # 惊吓
        106003: "05-03",  # 开心
        106004: "05-10",  # 睡觉
        106005: "05-12",  # 比心
        106006: "05-15",  # 无奈
        106007: "05-09",  # 无语
        106008: "05-11",  # 点赞
        106009: "05-16",  # 晕
        106010: "05-05",  # 气气
        106011: "05-06",  # 疑惑
        106012: "05-14",  # 恶作剧
        106013: "05-08",  # 坏笑
        106014: "05-07",  # 期待
        106015: "05-04",  # 认真
        106016: "05-13",  # 敲黑板
        # 帕姆展览馆第7弹 帕姆篇
        20001: "07-01",  # 嗨
        20002: "07-07",  # 比心
        20003: "07-08",  # 不可以
        20004: "07-03",  # 收到
        20005: "07-04",  # 哭哭
        20006: "07-02",  # 点赞
        20007: "07-05",  # 疑惑
        20008: "07-06",  # 震惊
        # 帕姆展览馆第8弹 一部分 Wiki 顺序错位，具体而言
        # 1. 108011 本来在 11 位，被提前到了 9 位，108009 和 108010 顺序延后
        # 2. 108012 (12 位) 和 108013 (13 位) 错位
        108011: "08-09",  # 玲可-冲
        108012: "08-13",  # 艾丝妲-发红包
        108013: "08-12",  # 白露-吐泡泡
        # 帕姆展览馆第11弹 后大半部分 Wiki 顺序错位，具体而言：
        # 1. 111005 (5 位) 被移动到了 13 位
        # 2. 111006 (6 位) 被移动到了 16 位
        111005: "11-13",
        111006: "11-16",
        # 提前实装的表情，为了游戏内短信提前实装的表情包
        # 实装时仍不可用于玩家间短信，一般下个版本就可以了
        30008: "11-01",
        30009: "11-02",
        30010: "11-03",
        30011: "11-16",
        30012: "11-13",
        30013: "11-04",
        # 14 15 16 是花火发给玩家的短信中出现，见最顶上的隐藏款
        30017: "16-03",
        30018: "16-04",
        30021: "17-04",
        30024: "18-02",
        30025: "19-01",
        30026: "19-02",
        30027: "19-03",
        30028: "19-07",
        30029: "20-05",
        30030: "20-07",
        30031: "20-10",
        30032: "21-05",
        30033: "21-07",
        30034: "24-05",
    }

    @functools.cached_property
    def keywords(self) -> str:
        return self._game.text(self._excel.key_words)

    def wiki(self) -> str:
        # 毫无办法，Wiki 上顺序是乱的，只能硬编码了
        # 除了玩家不可用的隐藏表情包之外，其它表情包均按照游戏内顺序在 match 中排序
        def wiki_id(group: int, order: int) -> str:
            return f"{group:02}-{order:02}"

        match self.id:
            case id_ if 107001 <= id_ <= 107008:
                # 107000 是第7弹
                assert self._excel.emoji_group_id is not None
                assert self._excel.same_group_order is not None
                return wiki_id(self._excel.emoji_group_id - 100, self._excel.same_group_order)
            case id_ if id_ in (108009, 108010):
                # 第8弹错位处理
                return wiki_id(id_ // 1000 - 100, id_ % 1000 + 1)
            case id_ if 111007 <= id_ <= 111014:
                # 第11弹错位处理
                return wiki_id(id_ // 1000 - 100, id_ % 1000 - 2)
            case id_ if id_ in (111015, 111016):
                # 第11弹错位处理
                return wiki_id(id_ // 1000 - 100, id_ % 1000 - 1)
            case id_ if 105000 < id_ <= 105016 or 108000 < id_ <= 111004 or 121000 < id_ <= 121016:
                # 105000 是第6弹
                # 108000 是第8弹
                # 109000 是第9弹
                # 110000 是第10弹
                # 111000 是第11弹
                # 121000 是第12弹
                assert self._excel.emoji_group_id is not None
                assert self._excel.same_group_order is not None
                return wiki_id(self._excel.emoji_group_id - 100, self._excel.same_group_order)
            # 从「帕姆展览馆第13弹」开始
            # 因为 Wiki 中间插入了一个不属于游戏的表情包系列（来自微信）
            # 因此需要 group_id 要从 -100 变成 -99 才是 Wiki 顺序
            case id_ if 114000 <= id_ < 129000 or 131000 <= id_ < 132000:
                # 131000 是第 13 弹，给我整不会了
                # 114000 是第 14 弹
                # 115000 是第 15 弹
                # 116000 是第 16 弹
                # 13 弹除外，后面都依此类推
                # 这里的系列中 id 序可能和 same_group_order 序不一致了
                assert self._excel.emoji_group_id is not None
                assert self._excel.same_group_order is not None
                return wiki_id(self._excel.emoji_group_id - 99, self._excel.same_group_order)
            case id_ if 129000 <= id_ < 130000:  # 这批表情包的上传者按 id 编号，而不是游戏内 group_order 编号
                assert self._excel.emoji_group_id is not None
                assert self._excel.same_group_order is not None
                return wiki_id(self._excel.emoji_group_id - 99, id_ - 129000)
            case id_:
                return self.__WIKI_MAPPING.get(id_) or " ".join(
                    f"""
                        表情未匹配 wiki
                        id: {self.id}, name: {self.keywords}
                        group: {self._excel.emoji_group_id}
                        order: {self._excel.same_group_order}
                        path: {self._excel.emoji_path}
                    """.split()
                )


class EmojiGroup(View[excel.EmojiGroup]):
    Excel: typing.Final = excel.EmojiGroup


class MessageContactsCamp(View[excel.MessageContactsCamp]):
    Excel: typing.Final = excel.MessageContactsCamp

    @functools.cached_property
    def name(self) -> str:
        return self._game.text(self._excel.name)


class MessageContactsConfig(View[excel.MessageContactsConfig]):
    Excel: typing.Final = excel.MessageContactsConfig

    @property
    def id(self) -> int:
        return self._excel.id

    @functools.cached_property
    def name(self) -> str:
        return self._game.text(self._excel.name)

    @functools.cached_property
    def signature(self) -> str:
        return "" if self._excel.signature_text is None else self._game.text(self._excel.signature_text)

    def camp(self) -> MessageContactsCamp | None:
        if self._excel.contacts_camp is None:
            return None
        return self._game.message_contacts_camp.get(self._excel.contacts_camp)

    def type(self) -> MessageContactsType | None:
        if self._excel.contacts_type is None:
            return None
        return self._game.message_contacts_type.get(self._excel.contacts_type)

    def sections(self) -> list[MessageSectionConfig]:
        sections = [
            section
            for group in self._game.message_group_config_by_contacts.get(self.id)
            for section in self._game.message_section_config.get_many(group.section_ids)
        ]
        sections.sort(key=lambda section: section.id)
        return sections

    def wiki_signature(self) -> str:
        """Wiki 上只有非自机角色才展示签名"""
        contacts_type = self.type()
        if contacts_type is not None and contacts_type.name == "角色":
            return ""
        return self.signature

    @property
    def __formatter(self) -> Formatter:
        return self._game._mw_formatter  # pyright: ignore[reportPrivateUsage]

    def wiki(self) -> str:
        name = self.__formatter.format(self.name)
        camp = self.camp()
        contacts_type = self.type()
        signature = self.wiki_signature()
        wiki = io.StringIO()
        # 下面两个 write 是故意放到同一行的，如果需要美观，复制到 Wiki 的时候再手动添加换行
        _ = wiki.write("{{提示|蓝色|此为数据储存区域，如果您是不小心进入此页面的，请返回[[短信|主页面]]。}}")
        _ = wiki.write("{{#subobject:")
        _ = wiki.write(name)
        _ = wiki.write("-短信内容")
        _ = wiki.write("\n|@category=短信头像")
        _ = wiki.write("\n|名称=")
        _ = wiki.write(name)
        _ = wiki.write("\n|阵营=")
        _ = wiki.write("" if camp is None else camp.name)
        _ = wiki.write("\n|类型=")
        _ = wiki.write("" if contacts_type is None else contacts_type.name)
        _ = wiki.write("\n|头像= <!-- ")
        _ = wiki.write(self._excel.icon_path)
        _ = wiki.write(" -->")
        _ = wiki.write("\n}}")
        for section in self.sections():
            _ = wiki.write("\n\n{{短信内容\n|人物=")
            _ = wiki.write(name)
            if signature != "":
                _ = wiki.write("\n|签名=")
                _ = wiki.write(signature)
            _ = wiki.write("\n|短信标题=<!-- 填入相关事件或任务 -->")
            _ = wiki.write("\n|版本=<!-- 填入版本 -->")
            _ = wiki.write("\n|排序=<!-- 填入排序 -->")
            main_mission = section.main_mission()
            if main_mission is not None:
                _ = wiki.write("\n|接取任务=")
                _ = wiki.write(main_mission.name)
            else:
                _ = wiki.write("\n|任务链接=<!-- 填入任务名 -->")
                _ = wiki.write("\n|活动链接=<!-- 填入活动名 -->")
            _ = wiki.write("\n|内容=")
            _ = wiki.write(section.wiki_content("\n  "))
            _ = wiki.write("\n}}")
        return wiki.getvalue()


class MessageContactsType(View[excel.MessageContactsType]):
    Excel: typing.Final = excel.MessageContactsType

    @functools.cached_property
    def name(self) -> str:
        return self._game.text(self._excel.name)


class MessageGroupConfig(View[excel.MessageGroupConfig]):
    Excel: typing.Final = excel.MessageGroupConfig

    @property
    def contacts_id(self) -> int:
        return self._excel.message_contacts_id

    @property
    def section_ids(self) -> collections.abc.Sequence[int]:
        return self._excel.message_section_id_list


class MessageItemConfig(View[excel.MessageItemConfig]):
    Excel: typing.Final = excel.MessageItemConfig

    @property
    def id(self) -> int:
        return self._excel.id

    @property
    def section_id(self) -> int | None:
        return self._excel.section_id

    def section(self) -> MessageSectionConfig | None:
        return None if self._excel.section_id is None else self._game.message_section_config.get(self._excel.section_id)

    @functools.cached_property
    def main_text(self) -> str:
        return "" if self._excel.main_text is None else self._game.text(self._excel.main_text)

    @functools.cached_property
    def option_text(self) -> str:
        return "" if self._excel.option_text is None else self._game.text(self._excel.option_text)

    @property
    def type(self) -> message.ItemType:
        return self._excel.item_type

    @property
    def next_ids(self) -> tuple[int, ...]:
        return tuple(self._excel.next_item_id_list)

    @property
    def content_id(self) -> int | None:
        if self._excel.item_content_id is not None:
            return self._excel.item_content_id
        if self._excel.item_image_id is not None:
            return self._excel.item_image_id
        return None

    @property
    def __formatter(self) -> Formatter:
        return self._game._mw_formatter  # pyright: ignore[reportPrivateUsage]

    def __wiki_image(self, image_id: int) -> str:
        image = self._game.message_item_image.get(image_id)
        assert image is not None
        main_text = "" if self.main_text == "" else self.__formatter.format(self.main_text) + " "
        return (
            f"{main_text}<!-- Image: {image.image_path} -->"
            if image.female_image_path is None or image.female_image_path == ""
            else f"{main_text}<!-- Image: 穹 {image.image_path} 星 {image.female_image_path} -->"
        )

    def contacts(self) -> MessageContactsConfig | None:
        if self._excel.contacts_id is None:
            return None
        return self._game.message_contacts_config.get(self._excel.contacts_id)

    def wiki_sticker(self) -> EmojiConfig | None:
        if self.content_id is None:
            return None
        emoji = self._game.emoji_config.get(self.content_id)
        if emoji is not None:
            return emoji
        # 1.2 版本及之前没有解包 emoji 信息，尝试一下手动组装
        # 因为没有 group 因此出错会 panic
        model = excel.EmojiConfig(
            emoji_id=self.content_id,
            gender=message.EmojiGender.All,
            emoji_group_id=None,
            key_words="",
            emoji_path="",
            same_group_order=None,
            gender_link=None,
            is_train_members=False,
        )
        return EmojiConfig(self._game, model)

    def wiki_type(self) -> str:
        match self.type:
            case message.ItemType.Image | message.ItemType.Link | message.ItemType.Raid | message.ItemType.Video:
                return "图片"
            case message.ItemType.Sticker:
                return "表情"
            case message.ItemType.Text:
                return "文本" if self.content_id is None else "图片"

    def wiki_main_text(self) -> str:
        match self.type:
            case message.ItemType.Image:
                assert self.content_id is not None
                text = self.__wiki_image(self.content_id)
            case message.ItemType.Link:
                assert self.content_id is not None
                link = self._game.message_item_link.get(self.content_id)
                assert link is not None
                text = f"<!-- Link: {link.image_path} -->"
            case message.ItemType.Raid:
                return "<!-- Raid -->"
                # print(self._excel)
                # assert self.content_id is not None
                # raid = self._game.message_item_raid_entrance(self.content_id)
                # assert raid is not None
                # text = f"<!-- Raid: {raid.image_path} -->"
            case message.ItemType.Sticker:
                assert self.content_id is not None
                sticker = self.wiki_sticker()
                assert sticker is not None
                text = sticker.wiki()
            case message.ItemType.Text:
                text = (
                    self.__formatter.format(self.main_text)
                    if self.content_id is None
                    else self.__wiki_image(self.content_id)  # 1.2 及之前 image 的 type 也是 Text
                )
            case message.ItemType.Video:
                assert self.content_id is not None
                video = self._game.message_item_video.get(self.content_id)
                assert video is not None
                text = f"<!-- Video: {video.image_path} -->"
        return text

    def wiki_bubble(self, npc_name: str) -> _Bubble:
        """npc_name 是 NPC 消息没有指定联系人时显示的名字，一般就是本次聊天的联系人"""
        contacts = self.contacts()
        contacts_name = None if contacts is None else self.__formatter.format(contacts.name)
        match self._excel.sender:
            case message.Sender.NPC:
                line = _wiki_dialogue("左", contacts_name or npc_name, self.wiki_type(), self.wiki_main_text())
            case message.Sender.Player | message.Sender.PlayerAuto:
                line = _wiki_dialogue("右", contacts_name or "开拓者", self.wiki_type(), self.wiki_main_text())
            case message.Sender.System:
                line = _wiki_warning(self.__formatter.format(self.main_text))
        sticker = self.wiki_sticker() if self.type is message.ItemType.Sticker else None
        return _Bubble(
            line=line,
            option=self.__formatter.format(self.option_text),
            sticker=None if sticker is None else sticker.wiki(),
            next_ids=self.next_ids,
        )


class MessageItemImage(View[excel.MessageItemImage]):
    Excel: typing.Final = excel.MessageItemImage

    @property
    def image_path(self) -> str:
        return self._excel.image_path

    @property
    def female_image_path(self) -> str | None:
        return self._excel.female_image_path

    def wiki(self) -> str:
        return (
            f"<!-- {self._excel.image_path} -->"
            if self._excel.female_image_path is None
            else f"<!-- 穹: {self._excel.image_path} 星: {self._excel.female_image_path} -->"
        )


class MessageItemLink(View[excel.MessageItemLink]):
    Excel: typing.Final = excel.MessageItemLink

    @property
    def image_path(self) -> str:
        return self._excel.image_path


class MessageItemRaidEntrance(View[excel.MessageItemRaidEntrance]):
    Excel: typing.Final = excel.MessageItemRaidEntrance

    @property
    def image_path(self) -> str:
        return self._excel.image_path


class MessageItemVideo(View[excel.MessageItemVideo]):
    Excel: typing.Final = excel.MessageItemVideo

    @property
    def image_path(self) -> str:
        return self._excel.image_path


class MessageSectionConfig(View[excel.MessageSectionConfig]):
    Excel: typing.Final = excel.MessageSectionConfig

    @property
    def id(self) -> int:
        return self._excel.id

    def contacts(self) -> MessageContactsConfig:
        group = self._game.message_group_config_by_section.first(self.id)
        assert group is not None
        return self._game.message_contacts_config[group.contacts_id]

    def main_mission(self) -> MainMission | None:
        if self._excel.main_mission_link is None:
            return None
        return self._game.main_mission.get(self._excel.main_mission_link)

    def items(self) -> list[MessageItemConfig]:
        return self._game.message_item_config_by_section.get(self.id)

    @property
    def __formatter(self) -> Formatter:
        return self._game._mw_formatter  # pyright: ignore[reportPrivateUsage]

    def wiki_content(self, indent: str) -> str:
        """短信正文，每条消息之前都会写入 indent"""
        npc_name = self.__formatter.format(self.contacts().name)
        bubbles = {item.id: item.wiki_bubble(npc_name) for item in self.items()}
        return _MessageFlow(bubbles, self._excel.start_message_item_id_list).wiki(indent)

    def wiki(self) -> str:
        wiki = io.StringIO()
        _ = wiki.write(_wiki_chat_start(self.contacts()))
        _ = wiki.write(self.wiki_content("\n  "))
        main_mission = self.main_mission()
        if main_mission is not None:
            _ = wiki.write("\n  {{接取任务|")
            _ = wiki.write(str(main_mission.type))
            _ = wiki.write("|")
            _ = wiki.write(main_mission.name)
            _ = wiki.write("}}")
        _ = wiki.write("\n{{角色对话|模板结束}}")
        return wiki.getvalue()


class LimaoNewsUser(View[excel.LimaoNewsUser]):
    Excel: typing.Final = excel.LimaoNewsUser

    @property
    def id(self) -> int:
        return self._excel.id

    @functools.cached_property
    def name(self) -> str:
        return self._game.text(self._excel.name)

    @property
    def icon_path(self) -> str:
        return self._excel.icon_path


class LimaoNewsMessageItem(View[excel.LimaoNewsMessageItem]):
    Excel: typing.Final = excel.LimaoNewsMessageItem

    @property
    def id(self) -> int:
        return self._excel.id

    @property
    def sender(self) -> message.LimaoNewsSender:
        return self._excel.sender

    @property
    def type(self) -> message.ItemType:
        return self._excel.item_type

    @functools.cached_property
    def main_text(self) -> str:
        return "" if self._excel.main_text is None else self._game.text(self._excel.main_text)

    @functools.cached_property
    def option_text(self) -> str:
        return "" if self._excel.option_text is None else self._game.text(self._excel.option_text)

    @property
    def next_ids(self) -> tuple[int, ...]:
        return tuple(self._excel.next_item_id_list)

    def user(self) -> LimaoNewsUser | None:
        return None if self._excel.user_id is None else self._game.limao_news_user.get(self._excel.user_id)

    def wiki_sticker(self) -> EmojiConfig | None:
        return None if self._excel.emoji_id is None else self._game.emoji_config.get(self._excel.emoji_id)

    @property
    def __formatter(self) -> Formatter:
        return self._game._mw_formatter  # pyright: ignore[reportPrivateUsage]

    def wiki_type(self) -> str:
        match self.type:
            case message.ItemType.Sticker:
                return "表情"
            case message.ItemType.Text:
                return "文本"
            case _:
                return "图片"

    def wiki_main_text(self) -> str:
        match self.type:
            case message.ItemType.Sticker:
                sticker = self.wiki_sticker()
                assert sticker is not None
                return sticker.wiki()
            case message.ItemType.Image:
                main_text = "" if self.main_text == "" else self.__formatter.format(self.main_text) + " "
                return f"{main_text}<!-- Image: {self._excel.image_path} -->"
            case _:
                return self.__formatter.format(self.main_text)

    def wiki_bubble(self) -> _Bubble:
        match self.sender:
            case message.LimaoNewsSender.Limao:
                user = self.user()
                assert user is not None
                name = self.__formatter.format(user.name)
                line = _wiki_dialogue("左", name, self.wiki_type(), self.wiki_main_text())
            case message.LimaoNewsSender.PlayerAuto | message.LimaoNewsSender.PlayerOption:
                line = _wiki_dialogue("右", "开拓者", self.wiki_type(), self.wiki_main_text())
            case message.LimaoNewsSender.System:
                line = _wiki_warning(self.__formatter.format(self.main_text))
        sticker = self.wiki_sticker() if self.type is message.ItemType.Sticker else None
        return _Bubble(
            line=line,
            option=self.__formatter.format(self.option_text),
            sticker=None if sticker is None else sticker.wiki(),
            next_ids=self.next_ids,
        )


class LimaoNewsMessage(View[excel.LimaoNewsMessage]):
    Excel: typing.Final = excel.LimaoNewsMessage

    CONTACTS_ID: typing.Final = 210
    """游戏内这些聊天显示在「AAA《狸狸周刊》需求批发」群聊中"""

    @property
    def id(self) -> int:
        return self._excel.id

    def contacts(self) -> MessageContactsConfig:
        contacts = self._game.message_contacts_config.get(self.CONTACTS_ID)
        assert contacts is not None
        return contacts

    def items(self) -> list[LimaoNewsMessageItem]:
        """从起始消息出发，沿着后继找到的所有消息"""
        items: dict[int, LimaoNewsMessageItem] = {}
        pending = [self._excel.start_item_id]
        while len(pending) > 0:
            item_id = pending.pop()
            if item_id in items:
                continue
            item = self._game.limao_news_message_item.get(item_id)
            assert item is not None
            items[item_id] = item
            pending.extend(item.next_ids)
        return sorted(items.values(), key=lambda item: item.id)

    def wiki_content(self, indent: str) -> str:
        """短信正文，每条消息之前都会写入 indent"""
        bubbles = {item.id: item.wiki_bubble() for item in self.items()}
        return _MessageFlow(bubbles, (self._excel.start_item_id,)).wiki(indent)

    def wiki(self) -> str:
        wiki = io.StringIO()
        _ = wiki.write(_wiki_chat_start(self.contacts()))
        _ = wiki.write(self.wiki_content("\n  "))
        _ = wiki.write("\n{{角色对话|模板结束}}")
        return wiki.getvalue()


def _wiki_chat_start(contacts: MessageContactsConfig) -> str:
    signature = contacts.wiki_signature()
    if signature == "":
        return "{{角色对话|模板开始|" + contacts.name + "}}"
    return "{{角色对话|模板开始|" + contacts.name + "|" + signature + "}}"


def _wiki_dialogue(direction: typing.Literal["左", "右"], name: str, item_type: str, text: str) -> str:
    return "{{角色对话|" + direction + "|" + name + "|" + item_type + "|" + text + "}}"


def _wiki_warning(text: str) -> str:
    return "{{短信警告|" + text + "}}"


@dataclasses.dataclass(frozen=True)
class _Bubble:
    """渲染好的单条消息，与消息来自哪张表无关"""

    line: str
    """消息本身"""
    option: str
    """作为选项时的选项文本，为空表示这条消息不是选项"""
    sticker: str | None
    """表情消息作为选项时显示的表情"""
    next_ids: tuple[int, ...]


@dataclasses.dataclass(frozen=True, eq=False)
class _Say:
    """一条消息"""

    line: str
    next: _Say | _Choice | None


@dataclasses.dataclass(frozen=True)
class _Option:
    label: str
    sticker: str | None
    say: _Say
    """选择后玩家发出的消息，后续剧情从这里开始"""


@dataclasses.dataclass(frozen=True, eq=False)
class _Choice:
    """需要玩家选择的选项"""

    options: tuple[_Option, ...]


_Node: typing_extensions.TypeAlias = _Say | _Choice


class _MessageFlow:
    """
    一次聊天的对话图

    构图时自底向上合并内容完全相同的节点：渲染结果相同、后继也相同的两个节点会变成同一个对象
    因此选项分支只要后续剧情一样（即使是数据里不同 ID 的消息），也会汇合到同一个节点上
    之后判断节点是否相同只需要比较对象本身
    """

    def __init__(self, bubbles: collections.abc.Mapping[int, _Bubble], start_ids: collections.abc.Sequence[int]):
        self.__bubbles = bubbles
        self.__says: dict[int, _Say] = {}
        self.__nodes: dict[object, _Node] = {}
        self.__meets: dict[_Choice, _Node | None] = {}
        self.__root = self.__follow(start_ids)

    def __intern(self, key: object, node: _Node) -> _Node:
        return self.__nodes.setdefault(key, node)

    def __say(self, id: int) -> _Say:
        say = self.__says.get(id)
        if say is not None:
            return say
        bubble = self.__bubbles[id]
        successor = self.__follow(bubble.next_ids)
        say = self.__intern((bubble.line, successor), _Say(bubble.line, successor))
        assert isinstance(say, _Say)
        self.__says[id] = say
        return say

    def __follow(self, ids: collections.abc.Sequence[int]) -> _Node | None:
        """消息的后继：没有后继、直接接下一条消息、或者先让玩家选择"""
        if len(ids) == 0:
            return None
        if len(ids) == 1 and self.__bubbles[ids[0]].option == "":
            return self.__say(ids[0])
        options = tuple(_Option(self.__bubbles[id].option, self.__bubbles[id].sticker, self.__say(id)) for id in ids)
        return self.__intern(options, _Choice(options))

    def __step(self, node: _Node) -> _Node | None:
        """跳过 node 之后（如果是选项，则跳过整个选项分支）的下一个节点"""
        if isinstance(node, _Say):
            return node.next
        return self.__meet(node)

    def __meet(self, choice: _Choice) -> _Node | None:
        """所有分支的第一个公共节点，也就是选项结束后的剧情"""
        if choice in self.__meets:
            return self.__meets[choice]
        chains = [self.__chain(option.say) for option in choice.options]
        others = [set(chain) for chain in chains[1:]]
        meet = next((node for node in chains[0] if all(node in other for other in others)), None)
        self.__meets[choice] = meet
        return meet

    def __chain(self, node: _Node | None) -> list[_Node]:
        chain: list[_Node] = []
        while node is not None:
            chain.append(node)
            node = self.__step(node)
        return chain

    def wiki(self, indent: str) -> str:
        wiki = io.StringIO()
        self.__wiki_write(wiki, indent, self.__root, None)
        return wiki.getvalue()

    def __wiki_write(self, wiki: typing.IO[str], indent: str, node: _Node | None, stop: _Node | None):
        while node is not None and node is not stop:
            if isinstance(node, _Say):
                _ = wiki.write(indent)
                _ = wiki.write(node.line)
            else:
                self.__wiki_write_choice(wiki, indent, node)
            node = self.__step(node)

    def __wiki_write_choice(self, wiki: typing.IO[str], indent: str, choice: _Choice):
        meet = self.__meet(choice)
        _ = wiki.write(indent)
        _ = wiki.write("{{短信选项")
        is_sticker = all(option.sticker is not None for option in choice.options)
        if is_sticker:
            _ = wiki.write("|表情")
        if len(choice.options) == 1:
            indent = ""  # 只有一个选项时写在同一行
        next_indent = indent + "  "
        for index, option in enumerate(choice.options, 1):
            _ = wiki.write(indent)
            _ = wiki.write(f"|选项{index}=")
            _ = wiki.write(option.sticker if is_sticker and option.sticker is not None else option.label)
            if option.say is not meet:
                _ = wiki.write(indent)
                _ = wiki.write(f"|剧情{index}=")
                self.__wiki_write(wiki, next_indent, option.say, meet)
        _ = wiki.write(indent)
        _ = wiki.write("}}")
