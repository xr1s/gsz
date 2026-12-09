from __future__ import annotations

import enum
import functools
import pathlib
import typing

import jinja2
import pydantic
import xxhash

from ..core import Chain, Index, Table, load_rows
from ..format import STAR_RAIL, Formatter, MediaWikiRenderer, PlainRenderer
from . import view

if typing.TYPE_CHECKING:
    import collections.abc

    from .excel import Text


ABBR_WORDS = {"npc", "cg"}


def file_name_generator(attr_name: str) -> str:
    return "".join(word.upper() if word in ABBR_WORDS else word.capitalize() for word in attr_name.split("_"))


class Language(enum.Enum):
    CHS = ("CHS",)
    """简体中文"""
    CHT = ("CHT",)
    """繁体中文"""
    DE = ("DE",)
    """德文"""
    EN = ("EN",)
    """英文"""
    ES = ("ES",)
    """西班牙文"""
    FR = ("FR",)
    """法文"""
    ID = ("ID",)
    """印尼文"""
    JP = ("JP",)
    """日文"""
    KR = ("KR_0", "KR_1")
    """韩文"""
    PT = ("PT",)
    """葡萄牙文"""
    RU = ("RU_0", "RU_1")
    """俄文"""
    TH = ("TH_0", "TH_1")
    """泰文"""
    VI = ("VI",)
    """越文"""

    def candidates(self) -> list[tuple[str, ...]]:
        if self == self.CHS:
            return [("CN",), ("CHS",)]
        return [self.value]


@typing.final
class GameData:
    def __init__(self, base: str | pathlib.Path, *, language: Language = Language.CHS):
        self.base: pathlib.Path = pathlib.Path(base)
        self.__default_language: Language = language
        self.__text_map: dict[Language, dict[int, str]] = {}

    def table_file_name(self, attr_name: str) -> str:
        return file_name_generator(attr_name)

    def load_table(self, model: type[typing.Any], file_name: str) -> list[typing.Any]:
        path = self.base / "ExcelOutput" / f"{file_name}.json"
        if not path.exists():
            return []
        return load_rows(model, path)

    def __load_text_map(self, language: Language) -> dict[int, str]:
        text_map: dict[int, str] = {}
        for candidate in language.candidates():
            if len(candidate) == 0:
                continue
            if not all(self.base.joinpath("TextMap", f"TextMap{part}.json").exists() for part in candidate):
                continue
            for part in candidate:
                path = self.base / "TextMap" / f"TextMap{part}.json"
                text_map.update(pydantic.TypeAdapter(dict[int, str]).validate_json(path.read_bytes()))
        return text_map

    @staticmethod
    def __int32(integer: int) -> int:
        return (integer & 0xFFFFFFFF ^ 0x80000000) - 0x80000000

    @staticmethod
    def __stable_hash(key: str) -> int:
        hashes = [5381, 5381]
        for index, char in enumerate(key):
            hashes[index & 1] = GameData.__int32(hashes[index & 1] << 5) + hashes[index & 1] ^ ord(char)
        return GameData.__int32(hashes[0] + hashes[1] * 1566083941)

    def text(self, key: Text, *, language: Language | None = None) -> str:
        language = language or self.__default_language
        if language not in self.__text_map:
            text_map = self.__load_text_map(language)
            self.__text_map[language] = text_map
        else:
            text_map = self.__text_map[language]
        if isinstance(key, str):
            # 老版本使用 xxh32，后面改成 xxh64 了，为了兼容两个都试一下
            xxh64 = xxhash.xxh64_intdigest(key)
            return text_map.get(xxh64) or text_map.get(self.__stable_hash(key), "")
        return text_map.get(key.hash, "")

    @functools.cached_property
    def _plain_formatter(self) -> Formatter:
        return Formatter(PlainRenderer(), dialect=STAR_RAIL, context=self)

    @functools.cached_property
    def _mw_formatter(self) -> Formatter:
        return Formatter(MediaWikiRenderer(), dialect=STAR_RAIL, context=self)

    @functools.cached_property
    def _mw_pretty_formatter(self) -> Formatter:
        return Formatter(MediaWikiRenderer(pretty=True), dialect=STAR_RAIL, context=self)

    @functools.cached_property
    def _template_environment(self) -> jinja2.Environment:
        self_path = pathlib.Path(__file__)
        templates_path = self_path.parent / "templates"
        env = jinja2.Environment(
            block_start_string="<%",
            block_end_string="%>",
            variable_start_string="${",
            variable_end_string="}",
            comment_start_string="%",
            comment_end_string="\n",
            loader=jinja2.FileSystemLoader(templates_path),
        )
        env.filters.update(
            gszformat=self._mw_formatter.format,
            gszformat_pretty=self._mw_pretty_formatter.format,
            zip=zip,  # pyright: ignore[reportArgumentType]
        )
        return env

    ######## achievement ########
    achievement_data = Table(view.AchievementData)
    """成就列表"""
    achievement_series = Table(view.AchievementSeries)
    """成就系列"""
    achievement_data_by_series = Index(achievement_data, key=lambda achievement: achievement.series_id)
    """按成就系列分组的成就"""

    ######## avatar ########
    atlas_avatar_change_info = Table(view.AtlasAvatarChangeInfo)
    """角色阵营变更，如完成对应任务后，黄泉从巡海游侠变为自灭者，星期日从匹诺康尼变为银河"""
    atlas_avatar_change_info_by_avatar = Index(atlas_avatar_change_info, key=lambda change: change.avatar_id)
    """按角色分组的阵营变更"""
    avatar_atlas = Table(view.AvatarAtlas)
    """角色阵营、配音演员"""
    avatar_camp = Table(view.AvatarCamp)
    """角色阵营"""
    avatar_config = Table(view.AvatarConfig)
    """角色"""
    avatar_config_ld = Table(view.AvatarConfig, "AvatarConfigLD")
    """Fate 联动自机角色"""
    avatar_player_icon = Table(view.AvatarPlayerIcon)
    """角色对应的玩家头像"""
    avatar_promotion_config = Table(view.AvatarPromotionConfig)
    """角色突破需要素材、提升属性"""
    avatar_promotion_config_ld = Table(view.AvatarPromotionConfig, "AvatarPromotionConfigLD")
    """联动角色突破需要素材、提升属性"""
    avatar_rank_config = Table(view.AvatarRankConfig)
    """角色命座"""
    avatar_rank_config_ld = Table(view.AvatarRankConfig, "AvatarRankConfigLD")
    """角色命座"""
    avatar_servant_skill_config = Table(view.AvatarSkillConfig)
    """忆灵技能"""
    avatar_skill_config = Table(view.AvatarSkillConfig)
    """
    角色的所有技能
    举例来说：丹恒饮月的普攻和强化普攻这里分两种，AvatarSkillTreeConfig 都算在普攻中
    """
    avatar_skill_config_ld = Table(view.AvatarSkillConfig, "AvatarSkillConfigLD")
    """联动角色的所有技能"""
    avatar_skill_tree_config = Table(view.AvatarSkillTreeConfig)
    """角色详情页的技能树状图"""
    avatar_skill_tree_config_ld = Table(view.AvatarSkillTreeConfig, "AvatarSkillTreeConfigLD")
    """联动角色详情页的技能树状图"""
    avatar_player_icon_by_avatar = Index(avatar_player_icon, key=lambda icon: icon.avatar_id)
    """按角色分组的玩家头像"""
    avatar_skill_tree_config_by_avatar = Index(
        avatar_skill_tree_config, avatar_skill_tree_config_ld, key=lambda skill: skill.avatar_id
    )
    """按角色分组的技能树节点（含联动角色）"""
    story_atlas = Table(view.StoryAtlas)
    """角色故事"""
    voice_atlas = Table(view.VoiceAtlas)
    """角色语音"""

    ######## book ########
    book_display_type = Table(view.BookDisplayType)
    book_series_config = Table(view.BookSeriesConfig)
    """阅读物系列"""
    book_series_config_by_name = Index(book_series_config, key=lambda row: row.name)
    """阅读物系列"""
    book_series_world = Table(view.BookSeriesWorld)
    """阅读物所属的世界"""
    localbook_config = Table(view.LocalbookConfig)
    """每一卷阅读物"""
    localbook_config_by_series = Index(localbook_config, key=lambda book: book.series_id)
    """按阅读物系列分组的每一卷"""

    ######## challenge ########
    challenge_group_config = Table(view.ChallengeGroupConfig)
    """混沌回忆单期"""
    challenge_story_group_config = Table(view.ChallengeGroupConfig)
    """虚构叙事单期"""
    challenge_boss_group_config = Table(view.ChallengeGroupConfig)
    """末日幻影单期"""
    challenge_maze_group_extra = Table(view.ChallengeGroupExtra)
    """混沌回忆单期额外数据（如增益列表、图标背景等）"""
    challenge_story_group_extra = Table(view.ChallengeStoryGroupExtra)
    """虚构叙事单期额外数据（如增益列表、图标背景等）"""
    challenge_boss_group_extra = Table(view.ChallengeBossGroupExtra)
    """末日幻影单期额外数据（如增益列表、图标背景等）"""
    challenge_maze_config = Table(view.ChallengeMazeConfig)
    """混沌回忆单层"""
    challenge_story_maze_config = Table(view.ChallengeMazeConfig)
    """虚构叙事单层"""
    challenge_boss_maze_config = Table(view.ChallengeMazeConfig)
    """末日幻影单层"""
    challenge_maze_config_by_group = Index(
        challenge_maze_config, challenge_story_maze_config, challenge_boss_maze_config, key=lambda maze: maze.group_id
    )
    """同属一期逐光捡金的层"""
    challenge_story_maze_extra = Table(view.ChallengeStoryMazeExtra)
    """虚构叙事单层额外数据（一波敌方数量等）"""
    challenge_boss_maze_extra = Table(view.ChallengeBossMazeExtra)
    """末日幻影单层（首领敌人）"""
    schedule_data_challenge_maze = Table(view.ScheduleData)
    """混沌回忆持续期间"""
    schedule_data_challenge_story = Table(view.ScheduleData)
    """虚构叙事持续期间"""
    schedule_data_challenge_boss = Table(view.ScheduleData)
    """末日幻影持续期间"""

    ######## fate ########
    # Fate 联动活动

    fate_buff = Table(view.FateBuff)
    """Fate 棋子"""
    fate_handbook_master = Table(view.FateHandbookMaster)
    """Fate 联动敌方从者图鉴"""
    fate_master = Table(view.FateMaster)
    """Fate 联动敌方从者"""
    fate_master_talk = Table(view.FateMasterTalk)
    """Fate 联动从者对话"""
    fate_maze_buff = Table(view.MazeBuff)
    """Fate 棋子"""
    fate_reiju = Table(view.FateReiju)
    """Fate 令咒"""
    fate_trait = Table(view.FateTrait)
    """Fate 棋子组合增益"""
    fate_trait_buff = Table(view.FateTraitBuff)
    """Fate 棋子组合增益不同等级的效果"""

    ######## grid fight ########
    # 货币战争

    grid_fight_augment = Table(view.GridFightAugment)
    """货币战争投资策略"""
    grid_fight_back_role_rank = Table(view.GridFightBackRoleRank)
    """货币战争后台角色星魂效果"""
    grid_fight_front_skill = Table(view.GridFightFrontSkill)
    """货币战争前台角色技能详情"""
    grid_fight_role_basic_info = Table(view.GridFightRoleBasicInfo)
    """货币战争角色"""
    grid_fight_role_skill_display = Table(view.GridFightRoleSkillDisplay)
    """货币战争首页展示的技能方格，无详情"""
    grid_fight_role_star = Table(view.GridFightRoleStar)
    """货币战争角色升星后属性变化"""
    grid_fight_role_tag_info = Table(view.GridFightRoleTagInfo)
    """货币战争角色 Tag（输出、辅助、奶妈、护盾）"""
    grid_fight_trait_basic_info = Table(view.GridFightTraitBasicInfo)
    """货币战争羁绊"""

    ######## hipplen ########
    activity_hipplen_trait = Table(view.ActivityHipplenTrait)
    """大地兽活动"""

    ######## item ########
    activity_item_config_avatar = Table(view.ItemConfig)
    """不清楚，看起来是活动试用角色？但是只有开拓者和三月七"""
    item_config = Table(view.ItemConfig)
    """道具"""
    item_config_avatar = Table(view.ItemConfig)
    """角色"""
    item_config_avatar_ld = Table(view.ItemConfig, "ItemConfigAvatarLD")
    """联动角色"""
    item_config_avatar_player_icon = Table(view.ItemConfig)
    """用户头像（角色自带）"""
    item_config_avatar_rank = Table(view.ItemConfig)
    """星魂"""
    item_config_avatar_skin = Table(view.ItemConfig)
    """时装"""
    item_config_book = Table(view.ItemConfig)
    """书籍"""
    item_config_disk = Table(view.ItemConfig)
    """碟片（音乐专辑）"""
    item_config_equipment = Table(view.ItemConfig)
    """光锥"""
    item_config_relic = Table(view.ItemConfig)
    """遗器"""
    item_config_train_dynamic = Table(view.ItemConfig)
    item_config_player_room_dynamic = Table(view.ItemConfig)
    """玩家房间动态物件（4.x 新增，部分奖励物品只在这张表里）"""
    item_player_card = Table(view.ItemConfig)
    """用户头像（时装、大月卡、活动、成就等头像）"""
    item_cure_info_data = Table(view.ItemCureInfoData)
    """道具可阅读内容"""
    item_purpose = Table(view.ItemPurpose)
    """
    道具子类型，展示在背包右上道具大图标的左上角
    和道具 SubType 高度相关
    """
    item_use_data = Table(view.ItemUseData)
    """道具使用奖励"""
    item_config_all = Chain(
        item_config,
        item_config_avatar,
        item_config_avatar_player_icon,
        item_config_avatar_rank,
        item_config_avatar_skin,
        item_config_book,
        item_config_disk,
        item_config_equipment,
        item_config_relic,
        item_config_train_dynamic,
        item_config_player_room_dynamic,
        item_player_card,
    )
    """所有种类的 ItemConfig"""

    ######## message ########
    emoji_config = Table(view.EmojiConfig)
    """表情"""
    emoji_group = Table(view.EmojiGroup)
    """表情包"""
    limao_news_message = Table(view.LimaoNewsMessage)
    """《狸狸周刊》群聊中的一次聊天"""
    limao_news_message_item = Table(view.LimaoNewsMessageItem)
    """《狸狸周刊》群聊单条消息"""
    limao_news_user = Table(view.LimaoNewsUser)
    """《狸狸周刊》群聊发言人"""
    message_contacts_camp = Table(view.MessageContactsCamp)
    """联系人阵营"""
    message_contacts_config = Table(view.MessageContactsConfig)
    """联系人"""
    message_contacts_type = Table(view.MessageContactsType)
    """联系人类型（群聊、NPC、自机角色）"""
    message_group_config = Table(view.MessageGroupConfig)
    """联系人聊天记录（关联联系人和聊天记录）"""
    message_item_config = Table(view.MessageItemConfig)
    """聊天单条消息"""
    message_item_image = Table(view.MessageItemImage)
    """聊天单条消息中的图片"""
    message_item_link = Table(view.MessageItemLink)
    """聊天单条消息中的链接（只在绥园任务出现）"""
    message_item_raid_entrance = Table(view.MessageItemRaidEntrance)
    """聊天单条消息中的秘境任务（只在罗浮丹恒视角出现）"""
    message_item_video = Table(view.MessageItemVideo)
    """聊天单条消息中的视频（只在空间站冥火大公绑架案出现）"""
    message_section_config = Table(view.MessageSectionConfig)
    """一次聊天"""
    message_item_config_by_section = Index(message_item_config, key=lambda item: item.section_id)
    """按聊天小节分组的单条消息"""
    message_group_config_by_contacts = Index(message_group_config, key=lambda group: group.contacts_id)
    """按联系人分组的聊天记录"""
    message_group_config_by_section = Index(message_group_config, keys=lambda group: group.section_ids)
    """按聊天小节分组的聊天记录"""

    ######## misc ########
    extra_effect_config = Table(view.ExtraEffectConfig)
    """效果说明"""
    extra_effect_config_by_name = Index(extra_effect_config, key=lambda effect: effect.name)
    """按名称分组的效果说明"""

    def extra_effect_names(self) -> collections.abc.Set[str]:
        """供 `Formatter` 使用的效果说明名称"""
        return self.extra_effect_config_by_name.keys()

    loop_cg_config = Table(view.LoopCGConfig)
    """剧情视频"""
    maze_buff = Table(view.MazeBuff)
    """战斗助益（或增益），模拟宇宙祝福和逐光捡金效果都引用此"""
    reward_data = Table(view.RewardData)
    """奖励"""
    text_join_config = Table(view.TextJoinConfig)
    text_join_item = Table(view.TextJoinItem)

    def _text_join_config_item(self, id: int) -> tuple[int, list[str]]:
        config = self.text_join_config.get(id)
        if config is None:
            return 0, []
        default_item_index = [item.id for item in config.item_list].index(config.default_item.id)
        if default_item_index == -1:
            default_item_index = 1
        return default_item_index, [item.text for item in config.item_list]

    def text_join(self, text_join_id: int) -> tuple[int, collections.abc.Sequence[str]] | None:
        """供 `Formatter` 使用的 `{TEXTJOIN#id}` 默认项下标和所有文本"""
        if text_join_id not in self.text_join_config:
            return None
        return self._text_join_config_item(text_join_id)

    ######## mission ########
    chronicle_conclusion = Table(view.ChronicleConclusion)
    """命路歧途文案"""
    main_mission = Table(view.MainMission)
    """任务（会展示在任务列表里的内容）"""
    sub_mission = Table(view.SubMission)
    """子任务（某一小节，比如与某人对话、与敌人战斗）"""

    ######## monster ########
    elite_group = Table(view.EliteGroup)
    """精英组别"""
    hard_level_group = Table(view.HardLevelGroup)
    """敌人属性成长详情"""
    monster_camp = Table(view.MonsterCamp)
    """敌人阵营"""
    monster_config = Table(view.MonsterConfig)
    """敌人详情"""
    monster_config_by_name = Index(monster_config, key=lambda row: row.name)
    """敌人详情"""
    monster_config_by_summon = Index(monster_config, keys=lambda monster: monster.summon_ids)
    """按被召唤敌人分组的召唤者"""
    monster_skill_config = Table(view.MonsterSkillConfig)
    """敌人技能"""
    monster_template_config = Table(view.MonsterTemplateConfig)
    """敌人模板详情"""
    monster_template_unique_config = Table(view.MonsterTemplateConfig)
    """敌人模板（不清楚和不带 unique 的什么区别，不过有时候两个都要查）"""
    monster_config_by_template = Index(monster_config, key=lambda monster: monster.template_id)
    """按敌人模板分组的敌人"""
    monster_template_config_by_group = Index(monster_template_config, key=lambda template: template.group_id)
    """按模板组分组的敌人模板"""
    npc_monster_data = Table(view.NPCMonsterData)
    """敌人详情"""

    ######## monster guide ########
    monster_difficulty_guide = Table(view.MonsterDifficultyGuide)
    """末日幻影首领特性"""
    monster_guide_config = Table(view.MonsterGuideConfig)
    """末日幻影内置攻略"""
    monster_guide_phase = Table(view.MonsterGuidePhase)
    """末日幻影应对策略"""
    monster_guide_skill = Table(view.MonsterGuideSkill)
    """末日幻影应对策略展开详情"""
    monster_guide_skill_text = Table(view.MonsterGuideSkillText)
    """末日幻影应对策略展开详情文案"""
    monster_guide_tag = Table(view.MonsterGuideTag)
    """末日幻影首领特性"""
    monster_text_guide = Table(view.MonsterTextGuide)
    """末日幻影挑战策略"""

    ######## performance ########
    cut_scene_config = Table(view.CutSceneConfig)
    """过场"""
    performance_a = Table(view.Performance)
    """剧情演出"""
    performance_c = Table(view.Performance)
    """剧情演出"""
    performance_cg = Table(view.Performance)
    """剧情演出"""
    performance_d = Table(view.Performance)
    """剧情演出"""
    performance_ds = Table(view.Performance, "PerformanceDS")
    """剧情演出"""
    performance_e = Table(view.Performance)
    """剧情演出"""
    performance_video = Table(view.Performance)
    """剧情演出"""
    video_config = Table(view.VideoConfig)
    """游戏内视频"""

    ######## planet fes ########
    # 二周年活动

    planet_fes_avatar = Table(view.PlanetFesAvatar)
    """3.2 二周年庆活动助理"""
    planet_fes_avatar_buff = Table(view.PlanetFesBuff)
    """3.2 二周年庆活动助理特质"""
    planet_fes_avatar_event = Table(view.PlanetFesAvatarEvent)
    """3.2 二周年庆活动访客事件"""
    planet_fes_avatar_event_option = Table(view.PlanetFesAvatarEventOption)
    """3.2 二周年庆活动访客事件选项"""
    planet_fes_avatar_level = Table(view.PlanetFesAvatarLevel)
    """3.2 二周年庆活动助理等级升级需要金币和升级后收入金币"""
    planet_fes_avatar_rarity = Table(view.PlanetFesAvatarRarity)
    """3.2 二周年庆活动助理工作技巧"""
    planet_fes_buff = Table(view.PlanetFesBuff)
    """3.2 二周年庆活动增益"""
    planet_fes_buff_type = Table(view.PlanetFesBuffType)
    """3.2 二周年庆活动增益类型（和描述）"""
    planet_fes_card = Table(view.PlanetFesCard)
    """3.2 二周年庆活动回忆卡"""
    planet_fes_card_theme = Table(view.PlanetFesCardTheme)
    """3.2 二周年庆活动回忆卡主题（阵营）"""
    planet_fes_finishway = Table(view.PlanetFesFinishway)
    """3.2 二周年庆活动参数列表"""
    planet_fes_game_reward = Table(view.PlanetFesGameReward)
    """3.2 二周年庆活动访客事件奖励"""
    planet_fes_game_reward_pool = Table(view.PlanetFesGameRewardPool)
    """3.2 二周年庆活动访客事件奖励池"""
    planet_fes_land_type = Table(view.PlanetFesLandType)
    """3.2 二周年庆活动地块类型"""
    planet_fes_quest = Table(view.PlanetFesQuest)
    """3.2 二周年庆活动任务"""

    ######## rogue ########
    rogue_bonus = Table(view.RogueBonus)
    """模拟宇宙祝福"""
    rogue_buff = Table(view.RogueBuff)
    """模拟宇宙祝福"""
    rogue_buff_by_name = Index(rogue_buff, key=lambda row: row.name)
    """模拟宇宙祝福"""
    rogue_buff_group = Table(view.RogueBuffGroup)
    """模拟宇宙祝福组，似乎是按 DLC 分类的"""
    rogue_buff_group_by_drop = Index(rogue_buff_group, keys=lambda group: group.rogue_buff_drop)
    """按掉落的祝福 tag 分组的祝福组"""
    rogue_buff_by_tag = Index(rogue_buff, key=lambda buff: buff.tag)
    """按 tag 分组的祝福"""
    rogue_buff_type = Table(view.RogueBuffType)
    """模拟宇宙祝福命途（因为是模拟宇宙所以不包含同谐）"""
    rogue_dialogue_dynamic_display = Table(view.RogueDialogueDynamicDisplay)
    """模拟宇宙事件对话选项的展示 ID（暂时不明作用）"""
    rogue_dialogue_option_display = Table(view.RogueDialogueOptionDisplay)
    """模拟宇宙事件对话选项"""
    rogue_event_special_option = Table(view.RogueEventSpecialOption)
    """模拟宇宙事件特殊选项，如阮梅特殊选项、寰宇蝗灾命途选项等"""
    rogue_hand_book_event = Table(view.RogueHandBookEvent)
    """模拟宇宙事件图鉴信息"""
    rogue_hand_book_event_by_name = Index(rogue_hand_book_event, key=lambda row: row.name)
    """差分宇宙事件图鉴信息"""
    rogue_hand_book_event_type = Table(view.RogueHandBookEventType)
    """模拟宇宙事件图鉴所属模式、DLC"""
    rogue_handbook_miracle = Table(view.RogueHandbookMiracle)
    """模拟宇宙奇物图鉴信息（解锁奖励、在哪些 DLC 中出现等）"""
    rogue_handbook_miracle_by_name = Index(rogue_handbook_miracle, key=lambda row: row.name)
    """模拟宇宙图鉴奇物（如「绝对失败处方」、「塔奥牌」等有不同效果的奇物故事等会出现于此）"""
    rogue_handbook_miracle_type = Table(view.RogueHandbookMiracleType)
    """模拟宇宙奇物图鉴所属 DLC"""
    rogue_maze_buff = Table(view.MazeBuff)
    """模拟、差分宇宙增益（可能来自祝福、奇物、方程、金血）"""
    rogue_miracle = Table(view.RogueMiracle)
    """模拟宇宙奇物"""
    rogue_miracle_by_name = Index(rogue_miracle, key=lambda row: row.name)
    """模拟宇宙奇物"""
    rogue_miracle_display = Table(view.RogueMiracleDisplay)
    """模拟宇宙奇物效果"""
    rogue_miracle_effect_display = Table(view.RogueMiracleEffectDisplay)
    """模拟宇宙奇物效果"""
    rogue_monster = Table(view.RogueMonster)
    """模拟宇宙敌人"""
    rogue_monster_group = Table(view.RogueMonsterGroup)
    """为每个位面首领区域中可能出现的敌人"""
    rogue_npc = Table(view.RogueNPC)
    """模拟宇宙事件对应的配置文件"""
    rogue_talk_name_config = Table(view.RogueTalkNameConfig)
    """模拟宇宙事件对应的配置文件"""

    ######## rogue magic ########
    rogue_magic_miracle = Table(view.RogueMiracle)
    """不可知域奇物"""
    rogue_miracle_by_handbook = Index(
        rogue_miracle, rogue_magic_miracle, key=lambda miracle: miracle.handbook_miracle_id
    )
    """按图鉴奇物分组的奇物"""
    rogue_magic_miracle_by_name = Index(rogue_magic_miracle, key=lambda row: row.name)
    """不可知域奇物"""
    rogue_magic_miracle_display = Table(view.RogueMiracleDisplay)
    """不可知域奇物效果"""
    rogue_magic_npc = Table(view.RogueNPC)
    """不可知域事件配置"""

    ######## rogue tourn ########
    rogue_persona_style = Table(view.RoguePersonaStyle)
    """差分宇宙面具"""
    rogue_tourn_buff = Table(view.RogueTournBuff)
    """差分宇宙祝福"""
    rogue_tourn_buff_group = Table(view.RogueTournBuffGroup)
    """差分宇宙祝福组，似乎是按 TournMode 分类的"""
    rogue_tourn_buff_group_by_drop = Index(rogue_tourn_buff_group, keys=lambda group: group.rogue_buff_drop)
    """按掉落的祝福 tag 分组的祝福组"""
    rogue_tourn_buff_by_tag = Index(rogue_tourn_buff, key=lambda buff: buff.tag)
    """按 tag 分组的祝福"""
    rogue_tourn_buff_by_name = Index(rogue_tourn_buff, key=lambda row: row.name)
    """模拟宇宙祝福"""
    rogue_tourn_buff_type = Table(view.RogueTournBuffType)
    """差分宇宙祝福"""
    rogue_tourn_formula = Table(view.RogueTournFormula)
    """差分宇宙方程"""
    rogue_tourn_formula_display = Table(view.RogueTournFormulaDisplay)
    """差分宇宙方程效果"""
    rogue_tourn_hand_book_event = Table(view.RogueTournHandBookEvent)
    """差分宇宙事件图鉴信息"""
    rogue_tourn_hand_book_event_by_name = Index(rogue_tourn_hand_book_event, key=lambda row: row.name)
    """差分宇宙事件图鉴信息"""
    rogue_tourn_handbook_miracle = Table(view.RogueTournHandbookMiracle)
    """差分宇宙图鉴奇物（如「绝对失败处方」、「塔奥牌」等有不同效果的奇物故事等会出现于此）"""
    rogue_tourn_handbook_miracle_by_name = Index(rogue_tourn_handbook_miracle, key=lambda row: row.name)
    """差分宇宙图鉴奇物（如「绝对失败处方」、「塔奥牌」等有不同效果的奇物故事等会出现于此）"""
    rogue_tourn_miracle = Table(view.RogueTournMiracle)
    """差分宇宙奇物（如「天慧合金Ⅰ型」、「绝对失败处方」、「塔奥牌」等的具体奇物会各自分列于此）"""
    rogue_tourn_miracle_by_handbook = Index(rogue_tourn_miracle, key=lambda miracle: miracle.handbook_miracle_id)
    """按图鉴奇物分组的奇物"""
    rogue_tourn_miracle_by_name = Index(rogue_tourn_miracle, key=lambda row: row.name)
    """差分宇宙奇物"""
    rogue_tourn_miracle_display = Table(view.RogueMiracleDisplay)
    """差分宇宙奇物展示信息"""
    rogue_tourn_npc = Table(view.RogueNPC)
    """差分宇宙事件对应的配置文件"""
    rogue_tourn_titan_bless = Table(view.RogueTournTitanBless)
    """差分宇宙金血祝颂"""
    rogue_tourn_weekly_challenge = Table(view.RogueTournWeeklyChallenge)
    """差分宇宙周期演算"""
    rogue_tourn_weekly_display = Table(view.RogueTournWeeklyDisplay)
    """差分宇宙周期演算预设"""

    ######## stage ########
    stage_config = Table(view.StageConfig)
    """战斗波次信息"""
    stage_infinite_group = Table(view.StageInfiniteGroup)
    """战斗波次信息（目前已知虚构叙事波次信息在此）"""
    stage_infinite_monster_group = Table(view.StageInfiniteMonsterGroup)
    """战斗波次信息（目前已知虚构叙事波次信息在此）"""
    stage_infinite_wave_config = Table(view.StageInfiniteWaveConfig)
    """战斗波次信息（目前已知虚构叙事波次信息在此）"""

    ######## talk ########
    voice_config = Table(view.VoiceConfig)
    """语音"""
    talk_sentence_config = Table(view.TalkSentenceConfig)
    """各种对话，包括剧情、模拟宇宙事件等"""
    heart_dial_talk = Table(view.HeartDialTalk)
    """语音"""

    ######## tutorial ########
    tutorial_guide_data = Table(view.TutorialGuideData)
    """教学内容，单页"""
    tutorial_guide_group = Table(view.TutorialGuideGroup)
    """教学内容"""
