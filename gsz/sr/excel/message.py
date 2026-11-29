import enum
import pathlib
import typing

import pydantic
import typing_extensions

from .base import ModelID, Text


class EmojiGender(enum.Enum):
    All = "All"
    Female = "Female"
    Male = "Male"


class EmojiConfig(ModelID):
    emoji_id: int
    gender: EmojiGender
    emoji_group_id: int | None = None
    key_words: Text
    emoji_path: str
    same_group_order: int | None = None
    gender_link: int | None = None
    is_train_members: bool = False

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.emoji_id


class EmojiGroup(ModelID):
    emoji_group_id: int
    emoji_group_type: typing.Literal["All"]
    group_name: Text
    img_path: pathlib.Path

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.emoji_group_id


class MessageContactsCamp(ModelID):
    contacts_camp: int
    name: Text
    sort_id: int

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.contacts_camp


class MessageContactsConfig(ModelID):
    id_: int
    name: Text
    icon_path: str
    signature_text: Text | None = None
    contacts_type: int | None = None
    contacts_camp: int | None = None

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class MessageContactsType(ModelID):
    contacts_type: int
    name: Text
    sort_id: int

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.contacts_type


class MessageGroupConfig(ModelID):
    id_: int
    message_contacts_id: int
    message_section_id_list: list[int]
    activity_module_id: int | None = None

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class Sender(enum.Enum):
    NPC = "NPC"
    Player = "Player"
    PlayerAuto = "PlayerAuto"
    System = "System"


class ItemType(enum.Enum):
    Image = "Image"
    """
    目前只有四个，罗浮杂俎新阶段任务小桂子发的短信
    MessageItemLink.json 中找对应条目
    """
    Link = "Link"
    """
    目前只有两个，穿插在首次抵达罗浮主线时候丹恒视角的故事
    MessageItemRaidEntrance.json 中找对应条目
    """
    Raid = "Raid"
    Sticker = "Sticker"
    Text = "Text"
    Video = "Video"


class MessageItemConfig(ModelID):
    id_: int
    contacts_id: int | None = None
    sender: Sender
    item_type: ItemType
    main_text: Text | None = None
    item_content_id: int | None = None
    item_image_id: int | None = None
    option_text: Text | None = None
    next_item_id_list: list[int]
    section_id: int | None = None

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class MessageItemImage(ModelID):
    id_: int
    image_path: str
    female_image_path: str | None = None

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class MessageItemLink(ModelID):
    id_: int
    title: Text
    image_path: str
    type: typing.Literal["Exit"]
    once_only: typing.Literal[True]

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class MessageItemRaidEntrance(ModelID):
    id_: int
    raid_id: int
    image_path: str
    invalid_mission_list: list[int]

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class MessageItemVideo(ModelID):
    id_: int
    image_path: str
    video_id: int

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class MessageSectionConfig(ModelID):
    id_: int
    start_message_item_id_list: list[int]
    is_perform_message: bool = False
    main_mission_link: int | None = None

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


LIMAO_NEWS_MESSAGE_ID = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "IIAJADPLGLH",  # 4.3
        "ONKMDEANOMO",  # 4.2
        "JINBPJBCLOK",  # 4.1
        "GKKAJONCCLJ",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_START_ITEM_ID = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "JNFGLIOMLEJ",  # 4.3
        "HDBILEBEHBG",  # 4.2
        "ADBLKAKMMHP",  # 4.1
        "PFEKJKHEGNJ",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_UNKNOWN_1 = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "JOPENKFKBOH",  # 4.3
        "NAGCEOKBIBA",  # 4.2
        "IAICGDJDMML",  # 4.1
        "FNCAAFLFIKA",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_ID = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "IJBDLNLOJKK",  # 4.3
        "BFDBIABGJPP",  # 4.2
        "OKCJLHLICKP",  # 4.1
        "PPKNOLHDECJ",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_SENDER = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "GEFCMECLLIJ",  # 4.3
        "NGIIFILPHNI",  # 4.2
        "AEELKNKIICI",  # 4.1
        "BOFJJHIKIJL",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_TYPE = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "LINLNNHIBAK",  # 4.3
        "EGIMPFHCCDJ",  # 4.2
        "BDMBJAONENN",  # 4.1
        "EJIKPKFMKNM",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_MAIN_TEXT = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "JGMIOKAJMFB",  # 4.3
        "NCHJINCDMCH",  # 4.2
        "FKFOHMBELMG",  # 4.1
        "IJINHLCKLFN",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_OPTION_TEXT = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "HMGLFJABIII",  # 4.3
        "PDICFJKOFJN",  # 4.2
        "FJPNBBIPOMD",  # 4.1
        "MDNLKBGINDF",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_IMAGE_PATH = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "FBKAMIHGLFK",  # 4.3
        "EDBHNBJLNCM",  # 4.2
        "NDOEKFPAKIP",  # 4.1
        "HJLMBALLDAO",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_EMOJI_ID = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "NJFABJDCPNC",  # 4.3
        "HOHPGCFGPPD",  # 4.2
        "EENBEPHCONL",  # 4.1
        "CPPCPDIPMMJ",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_NEXT_ITEM_ID_LIST = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "BHNIBPKLDKO",  # 4.3
        "GMEGAHBHBBG",  # 4.2
        "MOBBDHMDFLC",  # 4.1
        "HLIGMAFBAME",  # 4.0
    )
)
LIMAO_NEWS_USER_ID = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "JAKLCIIEDON",  # 4.3
        "DOHHCELDAJO",  # 4.2
        "OILGNEFPOIJ",  # 4.1
        "DLGPMDBCCOJ",  # 4.0
    )
)
LIMAO_NEWS_USER_NAME = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "NJPLKACOMMM",  # 4.3
        "FHCOGFNHCDC",  # 4.2
        "JKHOKLLJHDC",  # 4.1
        "CCAPDCAGNMB",  # 4.0
    )
)
LIMAO_NEWS_USER_ICON_PATH = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "DKCPEGMOAHB",  # 4.3
        "ELPLCDFNGKP",  # 4.2
        "MLLJJNKAFJA",  # 4.1
        "GPDOBONICMN",  # 4.0
    )
)
LIMAO_NEWS_USER_TYPE = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "JEJNHIBLJNM",  # 4.3
        "NNGHENFBLED",  # 4.2
        "KDIOGGDAIKG",  # 4.1
        "CMCGMGOODGL",  # 4.0
    )
)
LIMAO_NEWS_MESSAGE_ITEM_IS_DECISION = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "BGOCHGHFOLJ",  # 4.5
    )
)
LIMAO_NEWS_MESSAGE_ITEM_RESULT = pydantic.Field(
    validation_alias=pydantic.AliasChoices(
        "LDLDCLEIFML",  # 4.5
    )
)


class LimaoNewsMessage(ModelID):
    """《狸狸周刊》群聊中的一次聊天，没有 Section，只能从起始消息沿 next_item_id_list 展开"""

    id_: typing.Annotated[int, LIMAO_NEWS_MESSAGE_ID]
    start_item_id: typing.Annotated[int, LIMAO_NEWS_MESSAGE_START_ITEM_ID]
    unknown_1: typing.Annotated[bool, LIMAO_NEWS_MESSAGE_UNKNOWN_1] = False

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class LimaoNewsSender(enum.Enum):
    Limao = "Limao"
    """狸猫员工，具体是谁见 user_id"""
    PlayerAuto = "PlayerAuto"
    PlayerOption = "PlayerOption"
    """玩家选项，选项文本为 option_text，选择后发出 main_text"""
    System = "System"


class LimaoNewsMessageItem(ModelID):
    id_: typing.Annotated[int, LIMAO_NEWS_MESSAGE_ITEM_ID]
    user_id: typing.Annotated[int | None, LIMAO_NEWS_USER_ID] = None
    sender: typing.Annotated[LimaoNewsSender, LIMAO_NEWS_MESSAGE_ITEM_SENDER]
    item_type: typing.Annotated[ItemType, LIMAO_NEWS_MESSAGE_ITEM_TYPE]
    main_text: typing.Annotated[Text | None, LIMAO_NEWS_MESSAGE_ITEM_MAIN_TEXT] = None
    option_text: typing.Annotated[Text | None, LIMAO_NEWS_MESSAGE_ITEM_OPTION_TEXT] = None
    image_path: typing.Annotated[str, LIMAO_NEWS_MESSAGE_ITEM_IMAGE_PATH] = ""
    emoji_id: typing.Annotated[int | None, LIMAO_NEWS_MESSAGE_ITEM_EMOJI_ID] = None
    next_item_id_list: typing.Annotated[list[int], LIMAO_NEWS_MESSAGE_ITEM_NEXT_ITEM_ID_LIST]
    is_decision: typing.Annotated[bool, LIMAO_NEWS_MESSAGE_ITEM_IS_DECISION] = False
    """猜测：影响结果的关键选项，这类选项文本后面会用高亮括号说明后果"""
    result: typing.Annotated[int | None, LIMAO_NEWS_MESSAGE_ITEM_RESULT] = None
    """猜测：结局编号，只出现在聊天的最后一条消息上，取值为 1 或 2"""

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class LimaoNewsUser(ModelID):
    id_: typing.Annotated[int, LIMAO_NEWS_USER_ID]
    name: typing.Annotated[Text, LIMAO_NEWS_USER_NAME]
    icon_path: typing.Annotated[str, LIMAO_NEWS_USER_ICON_PATH]
    user_type: typing.Annotated[typing.Literal["Official"] | None, LIMAO_NEWS_USER_TYPE] = None

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_
