import enum
import typing

import pydantic
import typing_extensions

from .base import Model, ModelID, Text


class MainType(enum.Enum):
    AvatarCard = "AvatarCard"
    """角色，仅出现在 ItemConfigAvatar.json 和 ActivityItemConfigAvatar.json 中"""
    Display = "Display"
    """
    有个图标用来展示，实际不存在的道具
    出现在黑塔模拟宇宙遗器模板
    """
    Equipment = "Equipment"
    """光锥，仅出现在 ItemConfigEquipment.json 中"""
    Material = "Material"
    """各种材料，非常多非常杂，参见 ItemSubType"""
    Mission = "Mission"
    """任务道具"""
    Pet = "Pet"
    """随宠"""
    Relic = "Relic"
    """遗器，仅出现在 ItemConfigRelic.json 中"""
    Usable = "Usable"
    """可交互的（可消耗、可阅读）"""
    Virtual = "Virtual"
    """
    各种不占据背包格子的数值项
    比如星琼、信用点、经验、开拓力、各类活动金币等
    """


class SubType(enum.Enum):
    AetherSkill = "AetherSkill"
    """
    以太战线技能芯片
    1.4 新增
    对应 MainType 为 Material
    """
    AetherSpirit = "AetherSpirit"
    """
    以太战线宠物
    1.4 新增
    对应 MainType 为 Material
    """
    AvatarCard = "AvatarCard"
    """
    角色
    仅出现在 ItemConfigAvatar.json 和 ActivityItemConfigAvatar.json 中
    对应 MainType 为 AvatarCard
    """
    AvatarExp = "AvatarExp"
    """
    角色经验书
    3.5 新增，从 SubType.Material 拆出来的
    对应 MainType 为 Material
    """
    AvatarExRankMaterial = "AvatarExRankMaterial"
    """奇缘星魂，4.7 新增"""
    AvatarRank = "AvatarRank"
    """
    大世界凝滞虚影掉落的角色突破素材
    3.5 新增，从 SubType.Material 拆出来的
    对应 MainType 为 Material
    """
    AvatarSkin = "AvatarSkin"
    """
    角色实装
    3.0 新增
    仅出现在 ItemConfigAvatarSkin.json 中
    对应 MainType 为 Usable
    """
    BlindBoxPet = "BlindBoxPet"
    """
    盲盒宠物
    4.6 新增
    """
    Book = "Book"
    """
    书籍
    对应 MainType 为 Usable
    对应 UseMethod 为 AutoConversionItem 自动转换
    """
    ChatBubble = "ChatBubble"
    """
    对话框
    对应 MainType 为 Usable
    对应 UseMethod 为 AutoConversionItem 自动转换
    """
    ChessRogueDiceSurface = "ChessRogueDiceSurface"
    """
    黄金与机械骰面
    1.6 新增
    对应 MainType 为 Usable
    对应 UseMethod 为 AutoConversionItem 自动转换
    """
    CommonMonsterDrop = "CommonMonsterDrop"
    """
    大世界游荡敌人掉落的天赋、角色突破素材，包括「灵之珠泪」
    3.5 新增，从 SubType.Material 拆出来的
    对应 MainType 为 Material
    """
    ComposeMaterial = "ComposeMaterial"
    """
    大世界破坏物掉落的普通合成台材料
    3.5 新增，从 SubType.Material 拆出来的
    对应 MainType 为 Material
    """
    DiceCombatAvatar = "DiceCombatAvatar"
    """
    「上骰了！战力党！」活动
    4.0 新增
    """
    DiceCombatDice = "DiceCombatDice"
    """
    「上骰了！战力党！」活动
    4.0 新增
    """
    Eidolon = "Eidolon"
    """星魂, 仅出现在 ItemConfigAvatarRank.json 中"""
    ElfRestaurantItem = "ElfRestaurantItem"
    """
    「黄金迷境大饭店」活动道具
    3.5 新增
    """
    Equipment = "Equipment"
    """光锥, 仅出现在 ItemConfigEquipment.json 中"""
    EquipmentExp = "EquipmentExp"
    """
    光锥经验书
    3.5 新增，从 SubType.Material 拆出来的
    对应 MainType 为 Material
    """
    Fiat = "Fiat"
    """星际幻宠相关礼券，4.7 新增"""
    FightFestSkill = "FightFestSkill"
    """
    星天演武仪典技能和饮料
    2.5 新增
    对应 ItemMainType 为 Material
    """
    FindChest = "FindChest"
    """寻找宝箱用的道具，3.0 新增"""
    Food = "Food"
    """
    食品
    对应 ItemMainType 为 Usable
    """
    ForceOpitonalGift = "ForceOpitonalGift"
    """
    一般是游戏赠送光锥、角色时使用的道具
    对应 ItemMainType 为 Usable
    """
    Formula = "Formula"
    """
    合成配方
    对应 ItemMainType 为 Usable
    """
    GameplayCounter = "GameplayCounter"
    """
    怪物隐身玩法
    资源废弃，只在 1.6 及之前出现
    """
    Gift = "Gift"
    """
    各种兑换类道具（包括商城礼包）
    对应 ItemMainType 为 Usable
    对应 UseMethod 为：
    大小月卡四种 MonthlyCard, BPUnlock68, BPUnlock128, BPUpgradeFrom68To128
    固定奖励 FixedRewardGift, 随机奖励 RandomRewardGift, 用户选择奖励 PlayerSelectedReward
    """
    HeadIcon = "HeadIcon"
    """用户头像"""
    HeadIconFrame = "HeadIconFrame"
    """用户头像框，3.6 新增"""
    HipplenOutfit = "HipplenOutfit"
    """大地兽活动大地兽装扮，3.6 新增"""
    IdleLiveItem = "IdleLiveItem"
    """三周年活动道具，4.2 新增"""
    MatchThreeV2 = "MatchThreeV2"
    """
    折纸小鸟对对碰相关道具
    3.4 新增
    只有一个「啾啾哒哒工具箱」
    """
    Material = "Material"
    """
    非常杂, MainType 为 Material 的剩下的都在里面
    包括但不限于角色, 天赋, 武器的突破材料, 周本材料; 遗器, 角色, 武器经验等 (3.5 之后拆分出了 SubType)
    抽卡用的专票、通票等，各种活动积分、道具等
    """
    Mission = "Mission"
    """任务道具, MainType 为 Mission 的都在这里"""
    MuseumExhibit = "MuseumExhibit"
    """
    冬城博物馆活动的展览品
    1.1 新增
    对应 ItemMainType 为 Material
    """
    MuseumStuff = "MuseumStuff"
    """
    冬城博物馆活动的员工
    1.1 新增
    对应 ItemMainType 为 Material
    """
    MusicAlbum = "MusicAlbum"
    """碟片（音乐专辑）"""
    NormalPet = "NormalPet"
    """
    随宠
    2.5 新增
    对应 ItemMainType 为 Pet
    """
    PamSkin = "PamSkin"
    """
    帕姆皮肤，派对车厢皮肤
    2.7 新增
    对应的 ItemMainType 为 Usable
    """
    PersonalCard = "PersonalCard"
    """
    角色名片，展示在好友列表里的
    3.2 新增
    对应 ItemMainType 为 Usable
    对应 UseMethod 为 AutoConversionItem 自动转换
    """
    PhoneCase = "PhoneCase"
    """
    手机壳
    3.2 新增
    对应 ItemMainType 为 Usabe
    对应 UseMethod 为 AutoConversionItem 自动转换
    """
    PhoneTheme = "PhoneTheme"
    """
    手机桌面主题
    对应 ItemMainType 为 Usable
    对应 UseMethod 为 AutoConversionItem 自动转换
    """
    PixAirMaterial = "PixAirMaterial"
    """「像素飞机大乱斗」活动奖励道具，4.3 新增"""
    PlanetFesItem = "PlanetFesItem"
    """
    二周年庆活动相关道具
    3.2 新增
    对应 ItemMainType 为 Material
    """
    PlatformBoundGift = "PlatformBoundGift"
    """
    头饰「加载中」
    4.0 新增
    """
    PlayerOutfit = "PlayerOutfit"
    """
    开拓者外观
    3.7 新增
    """
    Relic = "Relic"
    """遗器"""
    RelicExp = "RelicExp"
    """
    遗器经验书
    3.5 新增，从 SubType.Material 拆出来的
    对应 MainType 是 Material
    """
    RelicRarityShowOnly = "RelicRarityShowOnly"
    """
    图标展示用, 位面饰品套装图，代表任意的位面饰品
    出现在黑塔空间站地图上黑塔办公室传送点的沉浸奖励一栏
    对应 MainType 为 Display
    """
    RelicSetShowOnly = "RelicSetShowOnly"
    """
    图标展示用, 位面饰品套装图，不是绳球分别的遗器
    出现在模拟宇宙主界面提示每个宇宙能获得哪种套装的沉浸奖励处
    对应 MainType 为 Display
    """
    RogueMedal = "RogueMedal"
    """差分宇宙概率艺术馆展品"""
    TracePath = "TracePath"
    """
    拟造花萼（赤）掉落的角色天赋、光锥突破材料，包括「梦之珠泪」
    3.5 新增
    """
    TrainPartyDiyMaterial = "TrainPartyDiyMaterial"
    """
    开拓者房间装饰品（宇宙家装指南活动）
    2.7 新增
    """
    TravelBrochurePaster = "TravelBrochurePaster"
    """
    匹诺康尼梦境护照上的贴纸
    2.0 新增
    对应 ItemMainType 是 Usable
    """
    Virtual = "Virtual"
    """
    各种不占据背包格子的数值项
    比如星琼、信用点、经验、开拓力、各类活动金币等
    """
    WeeklyMonsterDrop = "WeeklyMonsterDrop"
    """
    从 SubType.Material 拆出来的。周本 BOSS 掉落的天赋突破材料，包括「命运的足迹」
    3.5 新增
    """


class Rarity(enum.Enum):
    Normal = "Normal"
    """一星"""
    NotNormal = "NotNormal"
    """二星"""
    Rare = "Rare"
    """三星"""
    VeryRare = "VeryRare"
    """四星"""
    SuperRare = "SuperRare"
    """五星"""

    @typing_extensions.override
    def __str__(self) -> str:
        match self:
            case self.Normal:
                return "1星"
            case self.NotNormal:
                return "2星"
            case self.Rare:
                return "3星"
            case self.VeryRare:
                return "4星"
            case self.SuperRare:
                return "5星"


class UseMethod(enum.Enum):
    Anniv3rdLiveItem = "Anniv3rdLiveItem"
    """三周年活动道具，4.2 新增"""
    AsatPramadDiceItem = "AsatPramadDiceItem"
    """归寂的头, 4.6 新增"""
    AutoConversionItem = "AutoConversionItem"
    """自动转换为图鉴等道具. 目前有图书, 聊天框, 黄金与机械骰面, 手机主题四种."""
    BPUnlock128 = "BPUnlock128"
    """128 月卡"""
    BPUnlock68 = "BPUnlock68"
    """68 月卡"""
    BPUpgradeFrom68To128 = "BPUpgradeFrom68To128"
    """68 月卡升级 128 月卡道具"""
    ClientGoto = "ClientGoto"
    """3.2 新增，旅伴金灵、旅伴银灵、光锥碎忆"""
    ExternalSystemFoodBenefit = "ExternalSystemFoodBenefit"
    """
    食物效果, 往往是战斗增益或减益.
    当 UseMethod 为此时, 会通过 UseDataID 关联到 ItemUseData.json
    再通过对应 ItemUseData 对象的 UerParam 作为主键关联到 ItemBuffData.json
    具体数值通过 ItemBuffData 的 MazeBuffID 关联到 MazeBuff.json
    """
    FightFestMemorialPaper = "FightFestMemorialPaper"
    """只有一个星天演武仪典的纪念道具"""
    FindChest = "FindChest"
    """3.0 新增寻宝罗盘"""
    FixedRewardGift = "FixedRewardGift"
    """
    固定奖励
    当 UseMethod 为此时, 会通过 UseDataID 关联到 ItemUseData.json
    再通过对应 ItemUseData 对象的 UerParam 作为主键关联到 RewardData.json
    再通过 RewardData 的 ItemID_* 作为主键关联到角色、光锥或道具
    """
    MonthlyCard = "MonthlyCard"
    """30 月卡"""
    PetSummonRecall = "PetSummonRecall"
    """随宠"""
    PlayerSelectedReward = "PlayerSelectedReward"
    """
    用户多选一, 一般是活动的角色或者光锥奖励
    当 UseMethod 为此时, 会通过 UseDataID 关联到 ItemUseData.json
    再通过对应 ItemUseData 对象的 UerParam 作为主键关联到 RewardData.json
    再通过 RewardData 的 ItemID_* 作为主键关联到角色、光锥或道具
    """
    PlayerSelectedRewardPack = "PlayerSelectedRewardPack"
    """3.0 新增"""
    RandomRewardGift = "RandomRewardGift"
    """随机多选一, 机制不明"""
    Recipe = "Recipe"
    """合成台配方"""
    TeamSpecificFoodBenefit = "TeamSpecificFoodBenefit"
    """
    食物效果, 往往是战斗增益或减益.
    当 UseMethod 为此时, 会通过 UseDataID 关联到 ItemUseData.json
    再通过对应 ItemUseData 对象的 UerParam 作为主键关联到 ItemBuffData.json
    具体数值通过 ItemBuffData 的 MazeBuffID 关联到 MazeBuff.json
    """
    TravelBrochurePasterUse = "TravelBrochurePasterUse"
    """匹诺康尼梦境护照上的剪贴纸"""
    TravelBrochureUse = "TravelBrochureUse"
    """梦境护照本身（只有一个道具）"""
    TreasureMap = "TreasureMap"
    """
    藏宝图, 一般是使用后带有额外文字或图片的书籍或者相册, 非消耗品
    当 UseMethod 为此时, 会通过 UseDataID 关联到 ItemCureInfoData.json
    """


class UseType(enum.Enum):
    Food = "Food"
    Formula = "Formula"
    Gift = "Gift"
    Treasure = "Treasure"


class SellType(enum.Enum):
    Destroy = "Destroy"
    Sell = "Sell"


class Pair(Model):
    """用于展示一整排物品，比如掉落物等，所以有数量"""

    item_id: int
    item_num: int | None = None


class ItemConfig(ModelID):
    id_: int
    item_main_type: MainType
    item_sub_type: SubType
    inventory_display_tag: typing.Literal[1, 2, 3]
    rarity: Rarity
    purpose_type: int | None = None
    is_visible: typing.Annotated[bool, pydantic.Field(alias="isVisible")] = False
    item_name: Text | None = None
    # 3.1 及之后，一些曾经名字为空的道具的名字字段被删除
    # 比如任务过场道具、黄金与机械骰子、梦境护照贴纸等
    item_desc: Text | None = None
    item_bg_desc: Text | None = None
    item_icon_path: str
    item_figure_icon_path: str
    item_currency_icon_path: str
    item_avatar_icon_path: str
    is_auto_use: bool = False  # 1.3 及之前，后面大概合并为 UseMethod 了
    pile_limit: int
    """堆叠上限"""
    use_method: UseMethod | None = None
    use_type: UseType | None = None  # 1.3 及之前，后面大概合并为 UseMethod 了
    use_data_id: int | None = None  # 2.5 及之前，可能因为值全部和 id 一样，所以后面删掉了
    custom_data_list: list[int]
    is_sellable: bool = False  # 仅出现于 2.4 之前
    return_item_id_list: list[Pair]
    """道具拆分效果，比如光锥、遗器"""
    item_group: int | None = None
    sell_type: SellType | None = None
    is_show_red_dot: bool = False

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class ItemCureInfoData(ModelID):
    id_: int
    cure_info_title: Text
    cure_info_desc: Text
    img_path: str

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class ItemPurpose(ModelID):
    id_: int
    purpose_text: Text

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.id_


class ItemUseData(ModelID):
    use_data_id: int
    use_param: list[int]
    use_multiple_max: int
    is_auto_use: bool = False

    @property
    @typing_extensions.override
    def id(self) -> int:
        return self.use_data_id
