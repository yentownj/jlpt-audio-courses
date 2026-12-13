#!/usr/bin/env python3
"""
Builds 10 curated, 100% commercial-licensed (CC0 1.0 & CC BY 4.0) N5-N1
real-human Japanese shadowing courses with:
  - silence trimming + RMS loudness normalization (-17 dBFS) + soft peak limiting
  - sample-accurate millisecond [startMs, endMs] timestamps
  - clean <ruby><rt> furigana, natural zh-CN translations, key vocabulary
  - full per-course attribution & LICENSE-ATTRIBUTIONS.md audit file
"""
import json
import math
import os
import struct
import subprocess
import tempfile
import wave

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
CACHE = os.path.join(ROOT, "cache")
DATA = os.path.join(ROOT, "data")
PACKS_DIR = os.path.join(DATA, "packs")
AUDIO_DIR = os.path.join(DATA, "audio")
os.makedirs(PACKS_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)

SAMPLE_RATE = 22050
GAP_MS = 500

CURATED_COURSES = [
    {
        "id": "n5_01_tatoeba_phrases",
        "level": "N5",
        "category": "真人极短句",
        "titleJa": "ネイティブの基本フレーズ8選",
        "titleTranslated": "N5 真人高频日常短句（第 1 课）",
        "summary": "母语者真实发音的 8 句高频极短句，训练语尾升调疑问、日常问候与简短请求。",
        "vocab": [
            {"word": "彼女", "reading": "かのじょ", "meaning": "她；女朋友", "level": "N5"},
            {"word": "先生", "reading": "せんせい", "meaning": "老师", "level": "N5"},
            {"word": "お疲れ様", "reading": "おつかれさま", "meaning": "辛苦了", "level": "N4"},
            {"word": "十分", "reading": "じゅうぶん", "meaning": "足够，充分", "level": "N4"},
        ],
        "items": [
            ("tatoeba_1283521", "<ruby>彼女<rt>かのじょ</rt></ruby>は<ruby>先生<rt>せんせい</rt></ruby>です。", "她是一位老师。"),
            ("tatoeba_1283522", "<ruby>行<rt>い</rt></ruby>くの？", "你要去吗？"),
            ("tatoeba_1283526", "<ruby>何<rt>なに</rt></ruby>を<ruby>食<rt>た</rt></ruby>べた？", "你吃了什么？"),
            ("tatoeba_1283528", "<ruby>電話<rt>でんわ</rt></ruby>して。", "给我打个电话。"),
            ("tatoeba_1283533", "お<ruby>疲<rt>つか</rt></ruby>れ<ruby>様<rt>さま</rt></ruby>。", "辛苦了。"),
            ("tatoeba_1283538", "<ruby>十分<rt>じゅうぶん</rt></ruby>です。", "已经足够了。"),
            ("tatoeba_1283541", "それじゃ。", "那就这样吧（再见）。"),
            ("tatoeba_1283547", "お<ruby>金<rt>かね</rt></ruby>はどこ？", "钱在哪里？"),
        ],
    },
    {
        "id": "n5_02_daily_life",
        "level": "N5",
        "category": "日常起居",
        "titleJa": "毎日の天気と暮らし",
        "titleTranslated": "N5 日常天气与生活会话（第 2 课）",
        "summary": "精选 Common Voice 多位日本母语者真人录音，涵盖天气、饮食、交通与感谢表达。",
        "vocab": [
            {"word": "晴れ", "reading": "はれ", "meaning": "晴天", "level": "N5"},
            {"word": "熱い", "reading": "あつい", "meaning": "烫的，热的（饮品/物体）", "level": "N5"},
            {"word": "大変", "reading": "たいへん", "meaning": "非常；辛苦", "level": "N5"},
            {"word": "涼しい", "reading": "すずしい", "meaning": "凉爽的", "level": "N5"},
        ],
        "items": [
            ("cv_5", "きのうは<ruby>八時間<rt>はちじかん</rt></ruby><ruby>寝<rt>ね</rt></ruby>ました。", "昨天睡了八个小时。"),
            ("cv_11", "<ruby>東京<rt>とうきょう</rt></ruby>は<ruby>晴<rt>は</rt></ruby>れでした。", "东京是晴天。"),
            ("cv_48", "わたしはバスを<ruby>待<rt>ま</rt></ruby>っています。", "我正在等公交车。"),
            ("cv_66", "<ruby>熱<rt>あつ</rt></ruby>いお<ruby>茶<rt>ちゃ</rt></ruby>が<ruby>飲<rt>の</rt></ruby>みたいです。", "我想喝杯热茶。"),
            ("cv_107", "コーヒーはいかがですか。", "要来杯咖啡吗？"),
            ("cv_93", "<ruby>秋<rt>あき</rt></ruby>は<ruby>涼<rt>すず</rt></ruby>しいです。", "秋天很凉爽。"),
            ("cv_111", "きょうは<ruby>大変<rt>たいへん</rt></ruby><ruby>楽<rt>たの</rt></ruby>しかったです。", "今天非常开心。"),
            ("cv_32", "どうもありがとうございました。", "非常感谢您。"),
        ],
    },
    {
        "id": "n4_01_giving_receiving",
        "level": "N4",
        "category": "授受与互动",
        "titleJa": "人とのやり取り・授受表現",
        "titleTranslated": "N4 授受动词与日常互动（第 1 课）",
        "summary": "攻克日语初学者最易混淆的「〜てくれる / 〜てもらう」以及连体修饰句的真实听感。",
        "vocab": [
            {"word": "見せる", "reading": "みせる", "meaning": "给……看", "level": "N5"},
            {"word": "奥さん", "reading": "おくさん", "meaning": "（别人的）太太，夫人", "level": "N5"},
            {"word": "作文", "reading": "さくぶん", "meaning": "作文", "level": "N5"},
            {"word": "貸す", "reading": "かす", "meaning": "借出", "level": "N5"},
        ],
        "items": [
            ("cv_0", "<ruby>木村<rt>きむら</rt></ruby>さんはわたしに<ruby>写真<rt>しゃしん</rt></ruby>を<ruby>見<rt>み</rt></ruby>せてくれました。", "木村先生把照片给我看了。"),
            ("cv_1", "<ruby>田中<rt>たなか</rt></ruby>さんの<ruby>奥<rt>おく</rt></ruby>さんは<ruby>大学<rt>だいがく</rt></ruby>の<ruby>先生<rt>せんせい</rt></ruby>です。", "田中先生的太太是大学老师。"),
            ("cv_2", "わたしは<ruby>松井<rt>まつい</rt></ruby>さんが<ruby>書<rt>か</rt></ruby>いた<ruby>作文<rt>さくぶん</rt></ruby>を<ruby>読<rt>よ</rt></ruby>みました。", "我读了松井写的作文。"),
            ("cv_3", "<ruby>木村<rt>きむら</rt></ruby>さんに<ruby>電話<rt>でんわ</rt></ruby>を<ruby>貸<rt>か</rt></ruby>してもらいました。", "我向木村先生借了电话用。"),
            ("cv_25", "<ruby>小林<rt>こばやし</rt></ruby>さんの<ruby>弟<rt>おとうと</rt></ruby>さんはサッカーをしています。", "小林的弟弟正在踢足球。"),
            ("cv_74", "あした<ruby>忘<rt>わす</rt></ruby>れないで、<ruby>本<rt>ほん</rt></ruby>を<ruby>返<rt>かえ</rt></ruby>します。", "明天别忘了，我要把书还回去。"),
            ("cv_118", "<ruby>田中<rt>たなか</rt></ruby>さんはテニスができます。", "田中先生会打网球。"),
        ],
    },
    {
        "id": "n4_02_plans_seasons",
        "level": "N4",
        "category": "出行与生活",
        "titleJa": "生活の習慣とできごと",
        "titleTranslated": "N4 出行习惯与生活变化（第 2 课）",
        "summary": "练习原因理由「〜ので」、完了遗憾「〜てしまいました」以及能力可能态的真人自然语速。",
        "vocab": [
            {"word": "海外", "reading": "かいがい", "meaning": "海外，国外", "level": "N4"},
            {"word": "散歩", "reading": "さんぽ", "meaning": "散步", "level": "N5"},
            {"word": "二十歳", "reading": "はたち", "meaning": "二十岁（特殊读音）", "level": "N5"},
            {"word": "南側", "reading": "みなみがわ", "meaning": "南侧，朝南", "level": "N4"},
        ],
        "items": [
            ("cv_9", "わたしは<ruby>静<rt>しず</rt></ruby>かできれいな<ruby>所<rt>ところ</rt></ruby>に<ruby>住<rt>す</rt></ruby>みたいです。", "我想住在安静又干净的地方。"),
            ("cv_12", "<ruby>一年<rt>いちねん</rt></ruby>に<ruby>一回<rt>いっかい</rt></ruby><ruby>海外<rt>かいがい</rt></ruby>へ<ruby>行<rt>い</rt></ruby>きます。", "我一年去一次国外。"),
            ("cv_17", "<ruby>先月<rt>せんげつ</rt></ruby><ruby>隣<rt>となり</rt></ruby>の<ruby>町<rt>まち</rt></ruby>にデパートができました。", "上个月隔壁镇新开了一家百货商场。"),
            ("cv_21", "<ruby>夕方<rt>ゆうがた</rt></ruby><ruby>公園<rt>こうえん</rt></ruby>へ<ruby>散歩<rt>さんぽ</rt></ruby>に<ruby>行<rt>い</rt></ruby>きました。", "傍晚我去公园散步了。"),
            ("cv_22", "<ruby>大人<rt>おとな</rt></ruby>になったら、お<ruby>酒<rt>さけ</rt></ruby>を<ruby>飲<rt>の</rt></ruby>むことができます。", "长大成人之后就可以喝酒了。"),
            ("cv_27", "<ruby>来月<rt>らいげつ</rt></ruby>わたしの<ruby>弟<rt>おとうと</rt></ruby>は<ruby>二十歳<rt>はたち</rt></ruby>になります。", "下个月我弟弟就满二十岁了。"),
            ("cv_28", "きのうは<ruby>疲<rt>つか</rt></ruby>れていたので、すぐ<ruby>寝<rt>ね</rt></ruby>てしまいました。", "昨天太累了，很快就睡着了。"),
            ("cv_39", "わたしの<ruby>部屋<rt>へや</rt></ruby>は<ruby>南側<rt>みなみがわ</rt></ruby>にあるので、<ruby>明<rt>あか</rt></ruby>るいです。", "我的房间朝南，所以很明亮。"),
        ],
    },
    {
        "id": "n3_01_natural_scenes",
        "level": "N3",
        "category": "自然表达",
        "titleJa": "日常の描写と自然な語り",
        "titleTranslated": "N3 日常叙述与地道感叹（第 1 课）",
        "summary": "过渡到更长、更地道的日本母语者自然语句，体会停顿节奏、意志形与书面表达衔接。",
        "vocab": [
            {"word": "授業", "reading": "じゅぎょう", "meaning": "课程，上课", "level": "N5"},
            {"word": "誕生日", "reading": "たんじょうび", "meaning": "生日", "level": "N5"},
            {"word": "最上階", "reading": "さいじょうかい", "meaning": "顶层，最高层", "level": "N3"},
            {"word": "処理", "reading": "しょり", "meaning": "处理", "level": "N3"},
        ],
        "items": [
            ("cv_57", "きょうの<ruby>授業<rt>じゅぎょう</rt></ruby>はここまでです。それでは、また<ruby>来週<rt>らいしゅう</rt></ruby>、<ruby>会<rt>あ</rt></ruby>いましょう。", "今天的课就到这里。那么我们下周再见。"),
            ("cv_86", "きょうは<ruby>妻<rt>つま</rt></ruby>の<ruby>誕生日<rt>たんじょうび</rt></ruby>なので、<ruby>早<rt>はや</rt></ruby>くうちへ<ruby>帰<rt>かえ</rt></ruby>ろうと<ruby>思<rt>おも</rt></ruby>います。", "今天是妻子的生日，我想早点回家。"),
            ("cv_14", "<ruby>野球<rt>やきゅう</rt></ruby>の<ruby>後<rt>あと</rt></ruby>のビールぐらい、うまいものはない。", "没有什么比打完棒球后来一杯啤酒更美味的了。"),
            ("cv_13", "うちの<ruby>中学<rt>ちゅうがく</rt></ruby>は<ruby>弁当制<rt>べんとうせい</rt></ruby>で、<ruby>持<rt>も</rt></ruby>って<ruby>行<rt>い</rt></ruby>けない<ruby>場合<rt>ばあい</rt></ruby>は、<ruby>五十円<rt>ごじゅうえん</rt></ruby>の<ruby>学校販売<rt>がっこうはんばい</rt></ruby>のパンを<ruby>買<rt>か</rt></ruby>う。", "我们中学实行自带便当制，带不了的时候就买学校卖的五十日元面包。"),
            ("cv_91", "デパートへ<ruby>行<rt>い</rt></ruby>って、エレベーターで<ruby>最上階<rt>さいじょうかい</rt></ruby>にあがり、まず、お<ruby>好<rt>この</rt></ruby>み<ruby>食堂<rt>しょくどう</rt></ruby>へ<ruby>入<rt>はい</rt></ruby>った。", "去了百货商店，坐电梯上到顶楼，先走进了综合餐厅。"),
            ("cv_20", "<ruby>留守中<rt>るすちゅう</rt></ruby>の<ruby>郵便物<rt>ゆうびんぶつ</rt></ruby>を<ruby>処理<rt>しょり</rt></ruby>するだけで、<ruby>優<rt>ゆう</rt></ruby>に<ruby>半日<rt>はんにち</rt></ruby>はかかる。", "光是处理不在家期间积攒的邮件，就足足要花掉半天时间。"),
            ("cv_56", "ここ<ruby>一ヶ月<rt>いっかげつ</rt></ruby>は、ほとんど<ruby>不眠不休<rt>ふみんふきゅう</rt></ruby>の<ruby>徹夜続<rt>てつやつづ</rt></ruby>きで、<ruby>目<rt>め</rt></ruby>が<ruby>腫<rt>は</rt></ruby>れ<ruby>上<rt>あ</rt></ruby>がっている。", "这一个月几乎是不眠不休地连续熬夜，眼睛都肿起来了。"),
        ],
    },
    {
        "id": "n3_02_practical_notes",
        "level": "N3",
        "category": "实用信息",
        "titleJa": "旅行・生活のアドバイス",
        "titleTranslated": "N3 出行建议与社会常识（第 2 课）",
        "summary": "结合 Common Voice 与 Google FLEURS 真人录音，贴近 JLPT N3 听力实用说明文语境。",
        "vocab": [
            {"word": "散策", "reading": "さんさく", "meaning": "散步，漫步观光", "level": "N2"},
            {"word": "旅行代理店", "reading": "りょこうだいりてん", "meaning": "旅行社", "level": "N3"},
            {"word": "比較的", "reading": "ひかくてき", "meaning": "比较，相对", "level": "N3"},
            {"word": "国産品", "reading": "こくさんひん", "meaning": "国产品", "level": "N2"},
        ],
        "items": [
            ("fleurs_1607", "<ruby>興味<rt>きょうみ</rt></ruby>をそそられる<ruby>村<rt>むら</rt></ruby>を30<ruby>分<rt>ぷん</rt></ruby>ほど<ruby>散策<rt>さんさく</rt></ruby>するのは<ruby>価値<rt>かち</rt></ruby>があります。", "花三十分钟左右漫步在这座引人入胜的小村庄里是非常值得的。"),
            ("fleurs_1559", "イタリア<ruby>語<rt>ご</rt></ruby>の<ruby>発音<rt>はつおん</rt></ruby>は<ruby>比較的<rt>ひかくてき</rt></ruby><ruby>簡単<rt>かんたん</rt></ruby>で、ほとんどの<ruby>単語<rt>たんご</rt></ruby>は<ruby>文字通<rt>もじどお</rt></ruby>りに<ruby>発音<rt>はつおん</rt></ruby>されます。", "意大利语的发音相对简单，大多数单词都是按拼写直接发音的。"),
            ("fleurs_1545", "カレーは<ruby>水分量<rt>すいぶんりょう</rt></ruby>に<ruby>応<rt>おう</rt></ruby>じて「ドライ」か「ウェット」のどちらかに<ruby>分類<rt>ぶんるい</rt></ruby>されます。", "咖喱会根据水分含量被归类为“干式”或“湿式”两种之一。"),
            ("fleurs_1657", "しかし、<ruby>変更願<rt>へんこうねが</rt></ruby>いや<ruby>要望<rt>ようぼう</rt></ruby>は、ホテルに<ruby>直接<rt>ちょくせつ</rt></ruby>ではなく、まず<ruby>旅行代理店<rt>りょこうだいりてん</rt></ruby>に<ruby>連絡<rt>れんらく</rt></ruby>してください。", "不过，如有变更申请或需求，请不要直接联系酒店，而应先联系旅行社。"),
            ("cv_92", "<ruby>国産品<rt>こくさんひん</rt></ruby>のように<ruby>見<rt>み</rt></ruby>えて、<ruby>実<rt>じつ</rt></ruby>は<ruby>外国産<rt>がいこくさん</rt></ruby>という<ruby>食品<rt>しょくひん</rt></ruby>が、<ruby>氾濫<rt>はんらん</rt></ruby>している。", "看起来像国产、实际上却是进口产地的食品正在市场上泛滥。"),
            ("cv_30", "<ruby>今度<rt>こんど</rt></ruby>は<ruby>逆<rt>ぎゃく</rt></ruby>に、<ruby>黒<rt>くろ</rt></ruby>い<ruby>部分<rt>ぶぶん</rt></ruby>に<ruby>注目<rt>ちゅうもく</rt></ruby>してみる。", "这次我们反过来，把注意力放到黑色的部分看看。"),
        ],
    },
    {
        "id": "n2_01_science_nature",
        "level": "N2",
        "category": "自然与科普",
        "titleJa": "地球・宇宙・自然現象",
        "titleTranslated": "N2 自然地理与宇宙科普（第 1 课）",
        "summary": "Google FLEURS 真人播音级日语录音，专攻 N2 常见的科普说明文、被动句与数字信息听辨。",
        "vocab": [
            {"word": "人工衛星", "reading": "じんこうえいせい", "meaning": "人造卫星", "level": "N2"},
            {"word": "瞬時", "reading": "しゅんじ", "meaning": "瞬间，刹那", "level": "N1"},
            {"word": "摩擦", "reading": "まさつ", "meaning": "摩擦", "level": "N2"},
            {"word": "地平線", "reading": "ちへいせん", "meaning": "地平线", "level": "N2"},
        ],
        "items": [
            ("fleurs_1634", "<ruby>日本<rt>にほん</rt></ruby>には<ruby>約<rt>やく</rt></ruby>7,000の<ruby>島々<rt>しまじま</rt></ruby>があり、その<ruby>最大<rt>さいだい</rt></ruby>は<ruby>本州列島<rt>ほんしゅうれっとう</rt></ruby>で、<ruby>世界<rt>せかい</rt></ruby>で7<ruby>番目<rt>ばんめ</rt></ruby>に<ruby>大<rt>おお</rt></ruby>きい<ruby>島<rt>しま</rt></ruby>とされています。", "日本约有七千个岛屿，其中最大的本州岛被认为是世界第七大岛。"),
            ("fleurs_1581", "アマゾン<ruby>川<rt>がわ</rt></ruby>は<ruby>地球上<rt>ちきゅうじょう</rt></ruby>で<ruby>最<rt>もっと</rt></ruby>も<ruby>広<rt>ひろ</rt></ruby>い<ruby>川<rt>かわ</rt></ruby>でもあり、<ruby>川幅<rt>かわはば</rt></ruby>が6マイルに<ruby>及<rt>およ</rt></ruby>ぶ<ruby>場所<rt>ばしょ</rt></ruby>もあります。", "亚马逊河也是地球上最宽的河流，有些地段的河面宽度可达六英里。"),
            ("fleurs_1521", "<ruby>宇宙<rt>うちゅう</rt></ruby>にある<ruby>人工衛星<rt>じんこうえいせい</rt></ruby>は<ruby>通話<rt>つうわ</rt></ruby>を<ruby>受信<rt>じゅしん</rt></ruby>して、ほぼ<ruby>瞬時<rt>しゅんじ</rt></ruby>にそれを<ruby>反映<rt>はんえい</rt></ruby>します。", "位于太空中的人造卫星接收通话信号后，几乎会在瞬间将其传回。"),
            ("fleurs_1551", "<ruby>彼<rt>かれ</rt></ruby>らは、<ruby>衝突<rt>しょうとつ</rt></ruby>がどのくらいの<ruby>規模<rt>きぼ</rt></ruby>で、<ruby>地球<rt>ちきゅう</rt></ruby>がどのような<ruby>影響<rt>えいきょう</rt></ruby>を<ruby>受<rt>う</rt></ruby>けるのかについて<ruby>現在<rt>げんざい</rt></ruby>も<ruby>調査<rt>ちょうさ</rt></ruby>しています。", "他们目前仍在调查碰撞会有多大规模，以及地球将会受到怎样的影响。"),
            ("fleurs_1640", "<ruby>雪道<rt>ゆきみち</rt></ruby>や<ruby>凍<rt>こお</rt></ruby>った<ruby>道<rt>みち</rt></ruby>は<ruby>摩擦<rt>まさつ</rt></ruby>が<ruby>少<rt>すく</rt></ruby>なく、アスファルト<ruby>道路<rt>どうろ</rt></ruby>を<ruby>走<rt>はし</rt></ruby>るような<ruby>運転<rt>うんてん</rt></ruby>はできません。", "雪地和结冰路面摩擦力很小，无法像在柏油路上那样正常驾驶。"),
            ("fleurs_1526", "<ruby>冬<rt>ふゆ</rt></ruby>に<ruby>北極<rt>ほっきょく</rt></ruby>や<ruby>南極<rt>なんきょく</rt></ruby>を<ruby>訪<rt>おとず</rt></ruby>れると、<ruby>太陽<rt>たいよう</rt></ruby>が<ruby>地平線<rt>ちへいせん</rt></ruby>から<ruby>昇<rt>のぼ</rt></ruby>らない「<ruby>極夜<rt>きょくや</rt></ruby>」を<ruby>体験<rt>たいけん</rt></ruby>することができます。", "冬天到访北极或南极，就能体验到太阳不会从地平线升起的“极夜”现象。"),
        ],
    },
    {
        "id": "n2_02_world_travel",
        "level": "N2",
        "category": "文化与社会",
        "titleJa": "歴史・文化・国際社会",
        "titleTranslated": "N2 历史文化与国际观察（第 2 课）",
        "summary": "涵盖古代文明、跨文化学习、贸易关税与新闻播报句型，锻炼 N2 听力快速抓取主干。",
        "vocab": [
            {"word": "選択肢", "reading": "せんたくし", "meaning": "选项，选择", "level": "N2"},
            {"word": "関税", "reading": "かんぜい", "meaning": "关税", "level": "N1"},
            {"word": "驚嘆", "reading": "きょうたん", "meaning": "惊叹", "level": "N1"},
            {"word": "焦点", "reading": "しょうてん", "meaning": "焦点", "level": "N2"},
        ],
        "items": [
            ("fleurs_1651", "ギャップイヤーを<ruby>計画<rt>けいかく</rt></ruby>している<ruby>学生<rt>がくせい</rt></ruby>の<ruby>間<rt>あいだ</rt></ruby>で、<ruby>旅行<rt>りょこう</rt></ruby>して<ruby>学<rt>まな</rt></ruby>ぶという<ruby>選択肢<rt>せんたくし</rt></ruby>はますます<ruby>人気<rt>にんき</rt></ruby>です。", "在计划间隔年的学生中间，边旅行边学习这一选择正变得越来越受欢迎。"),
            ("fleurs_1537", "<ruby>暗闇<rt>くらやみ</rt></ruby>の<ruby>中<rt>なか</rt></ruby>にピラミッドが<ruby>見<rt>み</rt></ruby>え、<ruby>開演前<rt>かいえんまえ</rt></ruby>には<ruby>沈黙<rt>ちんもく</rt></ruby>の<ruby>中<rt>なか</rt></ruby>でピラミッドを<ruby>見学<rt>けんがく</rt></ruby>できます。", "在夜色中可以望见金字塔，开演前还能在静谧之中参观金字塔。"),
            ("fleurs_1631", "<ruby>新王国<rt>しんおうこく</rt></ruby>の<ruby>古代<rt>こだい</rt></ruby>エジプト<ruby>人<rt>じん</rt></ruby>たちは、<ruby>当時<rt>とうじ</rt></ruby><ruby>千年以上前<rt>せんねんいじょうまえ</rt></ruby>に<ruby>建<rt>た</rt></ruby>てられた<ruby>前身<rt>ぜんしん</rt></ruby>のモニュメントに<ruby>驚嘆<rt>きょうたん</rt></ruby>しました。", "新王国时期的古埃及人对当时已建成一千多年以上的前代纪念碑惊叹不已。"),
            ("fleurs_1648", "カナンの<ruby>地<rt>ち</rt></ruby>には<ruby>大規模<rt>だいきぼ</rt></ruby>な<ruby>森林<rt>しんりん</rt></ruby>が<ruby>存在<rt>そんざい</rt></ruby>しなかったので<ruby>木材<rt>もくざい</rt></ruby>は<ruby>非常<rt>ひじょう</rt></ruby>に<ruby>高価<rt>こうか</rt></ruby>で<ruby>貴重<rt>きちょう</rt></ruby>なものでした。", "由于迦南地区没有大规模森林，木材在当地是非常昂贵且珍贵的资源。"),
            ("fleurs_1566", "しかし、こちらの<ruby>商品<rt>しょうひん</rt></ruby>の80%は<ruby>中米諸国<rt>ちゅうべいしょこく</rt></ruby>で<ruby>関税<rt>かんぜい</rt></ruby>をかけられていました。", "不过，这类商品中有 80% 在中美洲各国被征收了关税。"),
            ("fleurs_1610", "そういったものは、<ruby>実生活<rt>じっせいかつ</rt></ruby>の<ruby>問題解決<rt>もんだいかいけつ</rt></ruby>に<ruby>焦点<rt>しょうてん</rt></ruby>を<ruby>当<rt>あ</rt></ruby>てた<ruby>別<rt>べつ</rt></ruby>の<ruby>分野<rt>ぶんや</rt></ruby>になっています。", "这些内容已经发展成了聚焦于解决现实生活问题的另一门领域。"),
        ],
    },
    {
        "id": "n1_01_science_inquiry",
        "level": "N1",
        "category": "科研与自然",
        "titleJa": "科学的方法と生態研究",
        "titleTranslated": "N1 科学方法与生命演化（第 1 课）",
        "summary": "高密度 N1 书面学术口播训练，涵盖「〜にもかかわらず」「〜を示唆する」「〜が挙げられる」等高频核心结构。",
        "vocab": [
            {"word": "解明", "reading": "かいめい", "meaning": "阐明，查明", "level": "N1"},
            {"word": "指針", "reading": "ししん", "meaning": "方针，指南", "level": "N1"},
            {"word": "示唆", "reading": "しさ", "meaning": "暗示，提示，表明", "level": "N1"},
            {"word": "回避", "reading": "かいひ", "meaning": "回避，躲避", "level": "N1"},
        ],
        "items": [
            ("fleurs_1565", "<ruby>科学<rt>かがく</rt></ruby>の<ruby>主<rt>おも</rt></ruby>な<ruby>目的<rt>もくてき</rt></ruby>は、<ruby>科学的方法<rt>かがくてきほうほう</rt></ruby>によって<ruby>世界<rt>せかい</rt></ruby>の<ruby>仕組<rt>しく</rt></ruby>みを<ruby>解明<rt>かいめい</rt></ruby>することです。<ruby>実際<rt>じっさい</rt></ruby>、この<ruby>方法<rt>ほうほう</rt></ruby>はほとんどの<ruby>科学研究<rt>かがくけんきゅう</rt></ruby>の<ruby>指針<rt>ししん</rt></ruby>となっています。", "科学的主要目的是通过科学方法来阐明世界的运行机制。事实上，这种方法已成为绝大多数科学研究的指导方针。"),
            ("fleurs_1544", "<ruby>昆虫<rt>こんちゅう</rt></ruby>は<ruby>空<rt>そら</rt></ruby>を<ruby>飛<rt>と</rt></ruby>んだ<ruby>最初<rt>さいしょ</rt></ruby>の<ruby>動物<rt>どうぶつ</rt></ruby>でした。<ruby>空<rt>そら</rt></ruby>を<ruby>飛<rt>と</rt></ruby>ぶ<ruby>能力<rt>のうりょく</rt></ruby>は、<ruby>敵<rt>てき</rt></ruby>を<ruby>回避<rt>かいひ</rt></ruby>したり、<ruby>餌<rt>えさ</rt></ruby>や<ruby>仲間<rt>なかま</rt></ruby>を<ruby>効率<rt>こうりつ</rt></ruby>よく<ruby>見<rt>み</rt></ruby>つけるのに<ruby>役立<rt>やくだ</rt></ruby>ちました。", "昆虫是最早飞上天空的动物。飞行能力有助于它们躲避天敌，并更高效地寻找食物和同伴。"),
            ("fleurs_1563", "<ruby>研究者<rt>けんきゅうしゃ</rt></ruby>らは、この<ruby>標本<rt>ひょうほん</rt></ruby>が<ruby>若<rt>わか</rt></ruby>い<ruby>恐竜<rt>きょうりゅう</rt></ruby>の<ruby>尻尾<rt>しっぽ</rt></ruby>であるにもかかわらず、ひなの<ruby>羽毛<rt>うもう</rt></ruby>ではなく<ruby>大人<rt>おとな</rt></ruby>の<ruby>羽毛<rt>うもう</rt></ruby>が<ruby>生<rt>は</rt></ruby>えていることを<ruby>示唆<rt>しさ</rt></ruby>している。", "研究者们指出，尽管该标本属于一只幼年恐龙的尾巴，但其上生长的并非雏鸟般的绒羽，而是成体羽毛。"),
            ("fleurs_1600", "<ruby>現地<rt>げんち</rt></ruby>での<ruby>活動<rt>かつどう</rt></ruby>の<ruby>例<rt>れい</rt></ruby>としては、<ruby>狩猟<rt>しゅりょう</rt></ruby>、<ruby>釣<rt>つ</rt></ruby>り、<ruby>写真撮影<rt>しゃしんさつえい</rt></ruby>、バードウォッチング、<ruby>公園<rt>こうえん</rt></ruby>の<ruby>見学<rt>けんがく</rt></ruby>や<ruby>生態系<rt>せいたいけい</rt></ruby>に<ruby>関<rt>かん</rt></ruby>する<ruby>情報調査<rt>じょうほうちょうさ</rt></ruby>などが<ruby>挙<rt>あ</rt></ruby>げられます。", "当地活动的例子包括狩猎、垂钓、摄影、观鸟、参观公园以及开展有关生态系统的信息调研等。"),
            ("fleurs_1533", "<ruby>一般的<rt>いっぱんてき</rt></ruby>な<ruby>記録形式<rt>きろくけいしき</rt></ruby>（<ruby>例<rt>たと</rt></ruby>えば、APS<ruby>系<rt>けい</rt></ruby>の<ruby>記録形式<rt>きろくけいしき</rt></ruby>）の<ruby>多<rt>おお</rt></ruby>くは、このアスペクト<ruby>比<rt>ひ</rt></ruby>と<ruby>同等<rt>どうとう</rt></ruby>かそれに<ruby>近<rt>ちか</rt></ruby>いものです。", "许多常见的记录格式（例如 APS 系列格式）大多与这一长宽比相同或非常接近。"),
            ("fleurs_1549", "これらの<ruby>理論<rt>りろん</rt></ruby>は、<ruby>人々<rt>ひとびと</rt></ruby>が<ruby>成人期<rt>せいじんき</rt></ruby>を<ruby>迎<rt>むか</rt></ruby>えて<ruby>成熟<rt>せいじゅく</rt></ruby>するにつれて<ruby>内在化<rt>ないざいか</rt></ruby>した<ruby>特定<rt>とくてい</rt></ruby>のニーズや<ruby>欲望<rt>よくぼう</rt></ruby>を<ruby>抱<rt>いだ</rt></ruby>いていることを<ruby>示唆<rt>しさ</rt></ruby>しています。", "这些理论表明，随着人们步入成年并走向成熟，内心会逐渐形成特定的内在化需求与欲望。"),
        ],
    },
    {
        "id": "n1_02_society_culture",
        "level": "N1",
        "category": "人文思辨",
        "titleJa": "思想・文化・政策論述",
        "titleTranslated": "N1 人文哲学与社会评论（第 2 课）",
        "summary": "挑战 N1 级别抽象概念、长定语从句与新闻深度评论，适合高阶影子跟读与口译热身。",
        "vocab": [
            {"word": "象徴的", "reading": "しょうちょうてき", "meaning": "象征性的", "level": "N1"},
            {"word": "隠語", "reading": "いんご", "meaning": "黑话，行话，隐语", "level": "N1"},
            {"word": "冒頭", "reading": "ぼうとう", "meaning": "开头，开篇", "level": "N1"},
            {"word": "形成", "reading": "けいせい", "meaning": "形成", "level": "N1"},
        ],
        "items": [
            ("fleurs_1539", "サブカルチャーのメンバーはしばしば、ファッション、マンネリズム、<ruby>隠語<rt>いんご</rt></ruby>を<ruby>含<rt>ふく</rt></ruby>む<ruby>象徴的<rt>しょうちょうてき</rt></ruby>な<ruby>独特<rt>どくとく</rt></ruby>のスタイルで、<ruby>自分<rt>じぶん</rt></ruby>がその<ruby>一員<rt>いちいん</rt></ruby>であることを<ruby>示<rt>しめ</rt></ruby>します。", "亚文化群体的成员常常通过包含服饰、习惯动作和内部行话在内的象征性独特风格，来表明自己的成员身份。"),
            ("fleurs_1596", "<ruby>自然主義者<rt>しぜんしゅぎしゃ</rt></ruby>や<ruby>哲学者<rt>てつがくしゃ</rt></ruby>たちは、<ruby>古典書<rt>こてんしょ</rt></ruby>、<ruby>特<rt>とく</rt></ruby>にラテン<ruby>語<rt>ご</rt></ruby>で<ruby>書<rt>か</rt></ruby>かれた<ruby>聖書<rt>せいしょ</rt></ruby>に<ruby>注目<rt>ちゅうもく</rt></ruby>していました。", "自然主义者和哲学家们非常关注古典文献，尤其是用拉丁语写成的圣经。"),
            ("fleurs_1569", "<ruby>報告書<rt>ほうこくしょ</rt></ruby>の<ruby>冒頭<rt>ぼうとう</rt></ruby>は、<ruby>公開討論<rt>こうかいとうろん</rt></ruby>と<ruby>中東政策<rt>ちゅうとうせいさく</rt></ruby>について<ruby>米国内<rt>べいこくない</rt></ruby>のコンセンサス<ruby>形成<rt>けいせい</rt></ruby>を<ruby>嘆願<rt>たんがん</rt></ruby>する<ruby>一節<rt>いっせつ</rt></ruby>で<ruby>始<rt>はじ</rt></ruby>まっています。", "报告的开篇以一段呼吁展开公开讨论、并在美国国内就中东政策形成共识的文字拉开序幕。"),
            ("fleurs_1519", "<ruby>多<rt>おお</rt></ruby>くの<ruby>場合<rt>ばあい</rt></ruby>、<ruby>海外<rt>かいがい</rt></ruby>のギャップイヤーコースに<ruby>入学<rt>にゅうがく</rt></ruby>することで、<ruby>帰国後<rt>きこくご</rt></ruby>に<ruby>実際<rt>じっさい</rt></ruby>に<ruby>大学<rt>だいがく</rt></ruby>に<ruby>進学<rt>しんがく</rt></ruby>しやすくなります。", "在许多情况下，参加海外间隔年课程能让学生回国后更容易顺利升入大学。"),
            ("fleurs_1555", "<ruby>教会<rt>きょうかい</rt></ruby>の<ruby>墓地<rt>ぼち</rt></ruby>では、<ruby>興味深<rt>きょうみぶか</rt></ruby>い<ruby>大理石製<rt>だいりせきせい</rt></ruby>の<ruby>鳩<rt>はと</rt></ruby>の<ruby>彫刻<rt>ちょうこく</rt></ruby>が<ruby>一部<rt>いちぶ</rt></ruby>の<ruby>墓<rt>はか</rt></ruby>に<ruby>飾<rt>かざ</rt></ruby>られています。", "在教堂墓地里，一些墓碑上装饰着颇具特色的白色大理石鸽子雕像。"),
            ("fleurs_1621", "<ruby>当初<rt>とうしょ</rt></ruby>の<ruby>装<rt>よそお</rt></ruby>いは<ruby>東方<rt>とうほう</rt></ruby>のビザンチン<ruby>文化<rt>ぶんか</rt></ruby>の<ruby>影響<rt>えいきょう</rt></ruby>を<ruby>強<rt>つよ</rt></ruby>く<ruby>受<rt>う</rt></ruby>けたものでした。", "最初的服饰风格深受东方拜占庭文化的强烈影响。"),
        ],
    },
]


def load_trim_normalize(wav_path: str, target_rms: float = 0.14) -> list[int]:
    with wave.open(wav_path, "rb") as wf:
        assert wf.getframerate() == SAMPLE_RATE and wf.getnchannels() == 1
        raw = wf.readframes(wf.getnframes())
    samples = list(struct.unpack(f"<{len(raw)//2}h", raw))
    if not samples:
        return []

    # Trim leading/trailing near-silence (windowed RMS) keeping ~80ms natural padding
    win = int(SAMPLE_RATE * 0.02)
    pad = int(SAMPLE_RATE * 0.08)
    thresh = 450.0  # ~-37 dBFS
    start = 0
    for i in range(0, len(samples) - win, win):
        rms = math.sqrt(sum(s * s for s in samples[i : i + win]) / win)
        if rms > thresh:
            start = max(0, i - pad)
            break
    end = len(samples)
    for i in range(len(samples) - win, start, -win):
        rms = math.sqrt(sum(s * s for s in samples[i : i + win]) / win)
        if rms > thresh:
            end = min(len(samples), i + win + pad)
            break
    trimmed = samples[start:end] if end > start else samples

    # Loudness normalize to uniform target RMS with gentle soft-clip protection
    cur_rms = math.sqrt(sum(s * s for s in trimmed) / max(1, len(trimmed))) / 32768.0
    if cur_rms < 1e-4:
        return trimmed
    gain = min(target_rms / cur_rms, 8.0)
    peak = max(abs(s) for s in trimmed) / 32768.0
    if peak * gain > 0.92:
        gain = 0.92 / max(peak, 1e-4)

    return [max(-32767, min(32767, int(round(s * gain)))) for s in trimmed]


def main():
    with open(os.path.join(CACHE, "candidates.json"), encoding="utf-8") as f:
        cand_map = {c["uid"]: c for c in json.load(f)}

    index_entries = []
    attribution_lines = [
        "# JCode Real-Human Japanese Audio Courses — Commercial License Audit\n",
        "All audio clips included in this repository are strictly filtered to commercial-permitted licenses (`CC0 1.0 Public Domain` and `CC BY 4.0`). Zero NC/ND or non-commercial academic clips are included.\n",
    ]

    gap_samples = [0] * int(SAMPLE_RATE * GAP_MS / 1000)

    for course in CURATED_COURSES:
        cid = course["id"]
        all_samples = []
        sentences = []
        authors = []
        licenses = []
        source_urls = []
        cursor = 0

        for idx, (uid, ruby_html, translation) in enumerate(course["items"]):
            cand = cand_map.get(uid)
            if not cand:
                raise RuntimeError(f"Missing candidate {uid} for course {cid}")
            norm = load_trim_normalize(cand["wav"])
            start_ms = int(round(cursor * 1000 / SAMPLE_RATE))
            cursor += len(norm)
            end_ms = int(round(cursor * 1000 / SAMPLE_RATE))
            all_samples.extend(norm)
            if idx < len(course["items"]) - 1:
                all_samples.extend(gap_samples)
                cursor += len(gap_samples)

            sentences.append({
                "index": idx,
                "startMs": start_ms,
                "endMs": end_ms,
                "ja": cand["ja"],
                "rubyHtml": ruby_html,
                "translation": translation,
            })
            if cand["author"] not in authors:
                authors.append(cand["author"])
            if cand["license"] not in licenses:
                licenses.append(cand["license"])
            if cand["source_url"] not in source_urls:
                source_urls.append(cand["source_url"])

        total_ms = int(round(cursor * 1000 / SAMPLE_RATE))
        m4a_path = os.path.join(AUDIO_DIR, f"{cid}.m4a")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_wav = os.path.join(tmp, f"{cid}.wav")
            with wave.open(tmp_wav, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(SAMPLE_RATE)
                wf.writeframes(struct.pack(f"<{len(all_samples)}h", *all_samples))
            subprocess.run(
                ["afconvert", "-f", "m4af", "-d", "aac", "-b", "64000", tmp_wav, m4a_path],
                check=True,
            )

        audio_bytes = os.path.getsize(m4a_path)
        source_type = "tatoebaPack" if cid.startswith("n5_01") else "librivoxStory"
        pack_json = {
            "id": cid,
            "sourceType": source_type,
            "level": course["level"],
            "category": course["category"],
            "date": "真人原声",
            "titleJa": course["titleJa"],
            "titleTranslated": course["titleTranslated"],
            "summary": course["summary"],
            "audioPath": f"audio/{cid}.m4a",
            "audioBytes": audio_bytes,
            "durationMs": total_ms,
            "attribution": {
                "author": " / ".join(authors),
                "license": " & ".join(licenses),
                "sourceUrl": source_urls[0] if source_urls else "",
            },
            "sentences": sentences,
            "vocab": course["vocab"],
        }

        pack_path = os.path.join(PACKS_DIR, f"{cid}.json")
        with open(pack_path, "w", encoding="utf-8") as f:
            json.dump(pack_json, f, ensure_ascii=False, indent=2)

        index_entries.append({
            "id": cid,
            "level": course["level"],
            "category": course["category"],
            "titleJa": course["titleJa"],
            "titleTranslated": course["titleTranslated"],
            "summary": course["summary"],
            "sentenceCount": len(sentences),
            "durationMs": total_ms,
            "audioBytes": audio_bytes,
            "attribution": pack_json["attribution"],
        })
        attribution_lines.append(
            f"- **{cid}** (`{course['level']}` · {len(sentences)}句 · {round(total_ms/1000,1)}s · {round(audio_bytes/1024)}KB): "
            f"{pack_json['attribution']['author']} — `{pack_json['attribution']['license']}` ({pack_json['attribution']['sourceUrl']})\n"
        )
        print(f"Built {cid:24s} | {course['level']} | {len(sentences)} sents | {total_ms/1000:5.1f}s | {audio_bytes/1024:5.1f} KB")

    with open(os.path.join(DATA, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 1, "courses": index_entries}, f, ensure_ascii=False, indent=2)

    with open(os.path.join(ROOT, "LICENSE-ATTRIBUTIONS.md"), "w", encoding="utf-8") as f:
        f.writelines(attribution_lines)

    print(f"\nDone! Built {len(index_entries)} courses -> {DATA}/index.json")


if __name__ == "__main__":
    main()
