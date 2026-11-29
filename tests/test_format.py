import collections.abc
import textwrap

import typing_extensions

from gsz.format import (
    GENSHIN_IMPACT,
    STAR_RAIL,
    ZENLESS_ZONE_ZERO,
    Dialect,
    Formatter,
    GameContext,
    GenderOrder,
    MarkdownRenderer,
    MediaWikiRenderer,
    PlainRenderer,
    RenderContext,
    TerminalRenderer,
    ast,
    text_width,
)


class MockContext(GameContext):
    def __init__(
        self,
        *,
        extra_effect_names: set[str] | None = None,
        text_joins: dict[int, tuple[int, list[str]]] | None = None,
    ):
        self.__extra_effect_names: set[str] = extra_effect_names or set()
        self.__text_joins: dict[int, tuple[int, list[str]]] = text_joins or {}

    @typing_extensions.override
    def extra_effect_names(self) -> collections.abc.Set[str]:
        return self.__extra_effect_names

    @typing_extensions.override
    def text_join(self, text_join_id: int) -> tuple[int, collections.abc.Sequence[str]] | None:
        return self.__text_joins.get(text_join_id)


def plain(dialect: Dialect = STAR_RAIL, *, gender_order: GenderOrder = GenderOrder.Preserve) -> Formatter:
    return Formatter(PlainRenderer(), dialect=dialect, gender_order=gender_order)


def mediawiki(dialect: Dialect = STAR_RAIL, *, pretty: bool = False, context: GameContext | None = None) -> Formatter:
    return Formatter(MediaWikiRenderer(pretty=pretty), dialect=dialect, context=context)


######## Star Rail parameters ########


def test_format_simple():
    formatter = plain()
    assert formatter.format("#1到#2", [0, 100]) == "0到100"
    assert formatter.format("世界第#1美少女", [1]) == "世界第1美少女"
    assert formatter.format("造成#1[i]%基础伤害", [18]) == "造成1,800%基础伤害"
    assert formatter.format("所有角色失去#2[f1]%生命值", [0, 0.3]) == "所有角色失去30.0%生命值"
    assert formatter.format("#1[i]", [(1, 2, 3)]) == "1/2/3"
    assert formatter.format("#1[i]", [(2, 2)]) == "2"


def test_format_incomplete():
    formatter = plain()
    params = [0, 42]
    assert formatter.format("#", params) == "#"
    assert formatter.format("#$", params) == "#$"
    assert formatter.format("#2", params) == "42"
    assert formatter.format("#2$", params) == "42$"
    assert formatter.format("#2[", params) == "42["
    assert formatter.format("#2[$", params) == "42[$"
    assert formatter.format("#2[f", params) == "42[f"
    assert formatter.format("#2[f1", params) == "42[f1"
    assert formatter.format("#2[f1$", params) == "42[f1$"
    assert formatter.format("#2[f1]", params) == "42.0"
    assert formatter.format("#2[f1]$", params) == "42.0$"
    assert formatter.format("#2[f1]%", params) == "4200.0%"
    assert formatter.format("#2[f1]%$", params) == "4200.0%$"


def test_format_param_num():
    formatter = plain()
    assert formatter.format("尊贵的#100号客人", [0, 1, 2]) == "尊贵的#100号客人"
    assert formatter.format("启动#0号预案") == "启动#0号预案"
    assert formatter.format("#100[i") == "#100[i"


def test_format_invalid_specifier():
    formatter = plain()
    assert formatter.format("#1[f]%", [0.3]) == "0.3[f]%"
    assert formatter.format("#1[g]", [0.3]) == "0.3[g]"


def test_percent_as_plain():
    formatter = Formatter(PlainRenderer(), dialect=STAR_RAIL, percent_as_plain=True)
    assert formatter.format("#1%", [30]) == "30%"


def test_positional_param():
    formatter = plain(ZENLESS_ZONE_ZERO)
    assert formatter.format("{0}/{1}", ["a", "b"]) == "a/b"
    assert formatter.format("{2}", ["a"]) == "{2}"


def test_runtime_expression():
    formatter = plain()
    assert formatter.format("剩余#{blackboard:Count}[i]次") == "剩余#{blackboard:Count}[i]次"
    assert formatter.format("{scenevar(HP)}") == "{scenevar(HP)}"


######## MediaWiki ########


def test_simple_tag():
    formatter = mediawiki()
    assert formatter.format("<i>斜体</i>") == "''斜体''"
    assert formatter.format("<b>粗体</b>") == "'''粗体'''"
    assert formatter.format("<u>下划线</u>") == "<u>下划线</u>"
    assert formatter.format("<s>删除线</s>") == "<s>删除线</s>"
    assert formatter.format("<unbreak>不折行</unbreak>") == "不折行"
    assert formatter.format("<color=#abcdef>文本颜色</color>") == "{{颜色|abcdef|文本颜色}}"
    assert formatter.format("<size=+4px>字号</size>") == '<span style="font-size: 1.2em">字号</span>'
    assert formatter.format('<align="right">右对齐</align>') == '<p style="text-align: right">右对齐</p>'
    assert formatter.format('<align="left">左对齐</align>') == "左对齐<br />"
    assert formatter.format("<color=#f29e38ff>特殊颜色</color>") == "{{颜色|描述2|特殊颜色}}"
    assert formatter.format("<b></b>") == ""
    assert formatter.format("<b>多\\n行</b>") == "<b>多<br />行</b>"


def test_text_escape():
    formatter = mediawiki()
    assert formatter.format("a=b|c&d") == "a{{=}}b&#x7c;c&amp;d"
    assert formatter.format("a  b") == "a&nbsp;&nbsp;b"
    assert formatter.format("·") == "•"


def test_plain_syntax():
    formatter = plain()
    assert formatter.format("<b>粗体<i>加粗斜体</i>粗体</b>") == "粗体加粗斜体粗体"
    assert formatter.format("第一行\\n第二行\\n\\n") == "第一行\n第二行"


def test_nested_tags():
    formatter = mediawiki()
    assert formatter.format("<b>粗体<i>加粗斜体</i>粗体</b>") == "'''粗体''加粗斜体''粗体'''"
    assert formatter.format("<b>粗体<i>加粗斜体</i>粗体</b>#") == "'''粗体''加粗斜体''粗体'''#"
    assert formatter.format("<color=#abcdef>彩色<i>斜体</i></color>") == "{{颜色|abcdef|彩色''斜体''}}"
    assert (
        formatter.format("天依<b><color=#66ccff>蓝</color></b>\\n阿绫<b><color=#ee0000>红</color></b>")
        == "天依'''{{颜色|66ccff|蓝}}'''<br />阿绫'''{{颜色|ee0000|红}}'''"
    )


def test_invalid_tag():
    formatter = mediawiki()
    assert formatter.format("<>") == "&lt;&gt;"
    assert formatter.format("<=>") == "&lt;{{=}}&gt;"
    assert formatter.format("<(￣︶￣)>") == "&lt;(￣︶￣)&gt;"
    assert formatter.format("<Grand\u00a0Melodie\u00a0黄金的时刻>") == "&lt;Grand Melodie 黄金的时刻&gt;"
    assert formatter.format("</b>") == "&lt;/b&gt;"
    assert formatter.format("<i>斜体</b>这是什么</i>") == "''斜体&lt;/b&gt;这是什么''"
    assert formatter.format("<<<</i>") == "&lt;&lt;&lt;&lt;/i&gt;"
    assert formatter.format("<unknown>内容</unknown>") == "&lt;unknown&gt;内容&lt;/unknown&gt;"


def test_unclosed_tag():
    formatter = mediawiki()
    assert formatter.format("<i>斜体") == "''斜体''"
    assert formatter.format('<align="center">居中') == '<p style="text-align: center">居中</p>'


def test_pretty_print_mediawiki():
    formatter = mediawiki(pretty=True)
    assert (
        formatter.format('<i><align="center">这是内容</align></i>')
        == """''<p style="text-align: center">这是内容</p>''"""
    )
    assert (
        formatter.format('<align="center">这是内容</align>\\n\\n.')
        == """<p style="text-align: center">这是内容</p>\n<br />\n."""
    )
    assert (
        formatter.format('<s><align="center">这是内容</align></s>\\n\\n')
        == """<s><p style="text-align: center">这是内容</p></s>\n<br />"""
    )
    assert (
        formatter.format('<i><align="center">这是内容</align></i>#')
        == """''<p style="text-align: center">这是内容</p>''\n#"""
    )
    assert (
        formatter.format('<align="center">第一段</align><align="center">第二段</align>')
        == """<p style="text-align: center">第一段</p>\n<p style="text-align: center">第二段</p>"""
    )


def test_image():
    formatter = mediawiki(pretty=True)
    assert formatter.format("{Img#1}", images=["a.png"]) == "<!-- a.png -->"
    assert formatter.format("{Img#2}", images=["a.png"]) == "{Img#2}"


######## variables ########


def test_simple_var():
    assert plain().format("{NICKNAME}") == "开拓者"
    assert plain(ZENLESS_ZONE_ZERO).format("{NICKNAME}") == "绳匠"
    assert plain().format("{BIRTH}") == "生日"
    assert mediawiki().format("{RUBY_B#丰饶星神}「药师」{RUBY_E}") == "{{注音|「药师」|丰饶星神}}"
    assert plain().format("{RUBY_B#丰饶星神}「药师」{RUBY_E#}") == "「药师」"
    assert plain().format("{UNKNOWN#<b>x</b>}") == "{UNKNOWN#x}"


def test_var_male_female_order():
    formatter = plain()
    assert formatter.format("{F#她}{M#他}") == "她/他"
    assert formatter.format("{M#他}{F#她}") == "他/她"
    assert formatter.format("{M#他}") == "他"
    formatter = plain(gender_order=GenderOrder.Male)
    assert formatter.format("{F#她}{M#他}") == "他/她"
    assert formatter.format("{M#他}{F#她}") == "他/她"
    formatter = plain(gender_order=GenderOrder.Female)
    assert formatter.format("{F#她}{M#他}") == "她/他"
    assert formatter.format("{M#他}{F#她}") == "她/他"


def test_extra_effect():
    formatter = mediawiki(context=MockContext(extra_effect_names={"abc"}))
    assert formatter.format("<u>abc</u>") == "{{效果说明|abc}}"
    assert formatter.format("<u>abb</u>") == "<u>abb</u>"
    assert formatter.format("【<u>abc</u>】") == "【{{效果说明|abc}}】"
    assert formatter.format("<u>【abc】</u>") == "【{{效果说明|abc}}】"


def test_text_join():
    context = MockContext(
        extra_effect_names={"特殊效果"},
        text_joins={
            1: (1, ["abc", "def", "ghi"]),
            2: (1, ["你好", "{NICKNAME}", "谢谢", "<color=#abcdef>再见</color>"]),
            3: (0, ["aaa", "bbb", "ccc", "ddd"]),
            4: (3, ["aaa", "bbb", "ccc", "ddd"]),
            5: (0, ["你" * 20, "好" * 20, "世" * 20, "界" * 20]),
            6: (1, ["<s>删除线</s>", "<u>下划线</u>"]),
            7: (0, ["<i>斜体</i>", "<u>特殊效果</u>"]),
        },
    )
    formatter = Formatter(PlainRenderer(), dialect=STAR_RAIL, context=context)
    assert formatter.format("{TEXTJOIN#1}") == "abc/def/ghi"
    assert formatter.format("{TEXTJOIN#2}") == "你好/开拓者/谢谢/再见"
    assert formatter.format("{TEXTJOIN#99}") == "{TEXTJOIN#99}"
    formatter = mediawiki(pretty=True, context=context)
    assert formatter.format("{TEXTJOIN#2}") == "{{黑幕|你好/}}开拓者{{黑幕|/谢谢/{{颜色|abcdef|再见}}}}"
    assert formatter.format("{TEXTJOIN#3}") == "aaa{{黑幕|/bbb/ccc/ddd}}"
    assert formatter.format("{TEXTJOIN#4}") == "{{黑幕|aaa/bbb/ccc/}}ddd"
    assert formatter.format("{TEXTJOIN#5}") == textwrap.dedent("""\
      {{切换板|开始}}
        {{切换板|默认显示|<!-- 补充标题 -->}}
        {{切换板|默认折叠|<!-- 补充标题 -->}}
        {{切换板|默认折叠|<!-- 补充标题 -->}}
        {{切换板|默认折叠|<!-- 补充标题 -->}}
        {{切换板|显示内容}}你你你你你你你你你你你你你你你你你你你你{{切换板|内容结束}}
        {{切换板|折叠内容}}好好好好好好好好好好好好好好好好好好好好{{切换板|内容结束}}
        {{切换板|折叠内容}}世世世世世世世世世世世世世世世世世世世世{{切换板|内容结束}}
        {{切换板|折叠内容}}界界界界界界界界界界界界界界界界界界界界{{切换板|内容结束}}
      {{切换板|结束}}""")
    assert formatter.format("{TEXTJOIN#6}") == "{{黑幕|<s>删除线</s>/}}<u>下划线</u>"
    assert formatter.format("{TEXTJOIN#7}") == "''斜体''{{黑幕|/{{效果说明|特殊效果}}}}"


######## Star Rail icons ########


def test_sr_icon():
    assert plain().format("<icon SpriteName=Icon_A id=0>攻击") == "<icon SpriteName=Icon_A id=0>攻击"
    assert mediawiki().format("<icon SpriteName=Icon_A>") == "&lt;icon SpriteName{{=}}Icon_A&gt;"


######## Genshin Impact ########


def test_gi_hash_prefix():
    formatter = plain(GENSHIN_IMPACT)
    assert formatter.format("#{NICKNAME}，{F#你好}{M#您好}") == "旅行者，你好/您好"
    assert formatter.format("{NICKNAME}") == "{NICKNAME}"
    assert formatter.format("#1级") == "1级"


def test_gi_removed_suffix():
    formatter = plain(GENSHIN_IMPACT)
    assert formatter.format("(test)测试文本$UNRELEASED$HIDDEN") == "(test)测试文本"
    assert formatter.format("测试$HIDDEN") == "测试"


def test_gi_link_and_sprite():
    formatter = plain(GENSHIN_IMPACT)
    assert formatter.format("施加{LINK#N211903}冰岚{/LINK}") == "施加冰岚"
    assert formatter.format("{SPRITE_PRESET#3505}") == "{SPRITE_PRESET#3505}"
    assert formatter.format("{SPRITE#[S1.8]ART/UI/X}") == "{SPRITE#[S1.8]ART/UI/X}"
    assert formatter.format("造成$[K3]点伤害，${[GCG_TOKEN_COUNTER]}") == "造成$[K3]点伤害，${[GCG_TOKEN_COUNTER]}"


def test_gi_layout():
    formatter = plain(GENSHIN_IMPACT)
    text = "#按{LAYOUT_MOBILE#点击}{LAYOUT_PC#左键}{LAYOUT_KEYBOARD#按键}{LAYOUT_FALLBACK#回退}"
    assert formatter.format(text) == "按按键"
    assert formatter.format("#{LAYOUT_MOBILE#点击}{LAYOUT_FALLBACK#回退}") == "回退"


def test_gi_ruby():
    assert plain(GENSHIN_IMPACT).format("{RUBY#[D]注音}正文") == "正文"
    assert mediawiki(GENSHIN_IMPACT).format("{RUBY#[D]注音}正文") == "{RUBY#[D]注音}正文"


######## Zenless Zone Zero ########


def test_zzz_syntax():
    formatter = plain(ZENLESS_ZONE_ZERO)
    assert formatter.format("第一行\n第二行\r\n第三行") == "第一行\n第二行\n第三行"
    assert formatter.format("a\\nb") == "a\\nb"
    assert formatter.format("<IconMap:Icon_Normal>普攻") == "<IconMap:Icon_Normal>普攻"
    assert mediawiki(ZENLESS_ZONE_ZERO).format("<ruby><rt>zhù</rt>注</ruby>") == "{{注音|注|zhù}}"
    assert mediawiki(ZENLESS_ZONE_ZERO).format("{M#哲}{F#铃}") == "{{敲敲主角|哲|哲}}{{敲敲主角|铃|铃}}"


######## other renderers ########


def test_terminal():
    formatter = Formatter(TerminalRenderer(), dialect=STAR_RAIL)
    assert formatter.format("<b>粗</b><color=#ff0000>红</color>") == "\033[1m粗\033[22m\033[38;2;255;0;0m红\033[39m"
    assert formatter.format("Ⅰ") == "Ⅰ "
    assert text_width("\033[1m粗\033[22mA") == 3


def test_markdown():
    formatter = Formatter(MarkdownRenderer(), dialect=STAR_RAIL)
    assert formatter.format("<b>粗</b><i>斜</i><s>删</s>") == "**粗***斜*~~删~~"
    assert formatter.format("a*b_c\\n第二行") == "a\\*b\\_c\\\n第二行"
    assert formatter.format("{RUBY_B#注音}正文{RUBY_E#}") == "<ruby>正文<rt>注音</rt></ruby>"


def test_custom_renderer():
    class IconRenderer(PlainRenderer):
        @typing_extensions.override
        def icon(self, node: ast.Icon, ctx: RenderContext) -> str:
            return f"[{node.kind}:{node.name}]"

    formatter = Formatter(IconRenderer(), dialect=ZENLESS_ZONE_ZERO)
    assert formatter.format("<IconMap:Icon_Normal>普攻") == "[icon_map:Icon_Normal]普攻"
    assert formatter.format("<quad name=UI/X.png/>") == "[quad:UI/X.png]"
    assert Formatter(IconRenderer(), dialect=STAR_RAIL).format("<icon SpriteName=A>") == "[sprite:A]"
