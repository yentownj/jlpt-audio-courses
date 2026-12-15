#!/usr/bin/env python3
"""
Generate the clean scene-refactored curated JSON files:
  - scripts/curated/scene_basics_2.json  (2 Tatoeba N5 warm-up drills)
  - scripts/curated/scene_jvnv_18.json   (18 single-scene JVNV conversational courses)
  - scripts/curated/scene_fleurs_22.json (22 cohesive same-article FLEURS mini-passages)
Combined with existing 20 LibriVox story chapters -> 62 high-cohesion native Japanese courses!
"""
import json
import os
import re

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
CACHE = os.path.join(ROOT, "cache")
CURATED = os.path.join(ROOT, "scripts", "curated")

NEW_TRANSLATIONS = {
    "anger_regular_19": (
        "なぜあなたはいつも<ruby>部屋<rt>へや</rt></ruby>を<ruby>汚<rt>よご</rt></ruby>すの？もう<ruby>一度<rt>いちど</rt></ruby>やったら、<ruby>怒<rt>いか</rt></ruby>りがおさまらないわよ。",
        "你为什么总是把房间弄脏？要是再弄脏一次，我可真的要发火了。"
    ),
    "anger_regular_28": (
        "こん<ruby>汚<rt>きたな</rt></ruby>い<ruby>部屋<rt>へや</rt></ruby>で<ruby>生活<rt>せいかつ</rt></ruby>するつもりなの？<ruby>早<rt>はや</rt></ruby>く<ruby>片付<rt>かたづ</rt></ruby>けなさい！",
        "你打算在这么脏的房间里过日子吗？赶紧收拾干净！"
    ),
    "anger_regular_34": (
        "<ruby>無駄遣<rt>むだづか</rt></ruby>いばかりして<ruby>何<rt>なに</rt></ruby>が<ruby>楽<rt>たの</rt></ruby>しいの？<ruby>金<rt>かね</rt></ruby>を<ruby>大事<rt>だいじ</rt></ruby>にしろよ。",
        "老是乱花钱到底有什么好玩的？珍惜一点钱吧。"
    ),
    "anger_regular_35": (
        "こんなに<ruby>如何<rt>いかが</rt></ruby>わしい<ruby>商売<rt>しょうばい</rt></ruby>しているとは<ruby>知<rt>し</rt></ruby>らなかったよ！<ruby>信用<rt>しんよう</rt></ruby>していたのに。",
        "真没想到你在做这么不正经的生意！我本来还那么信任你。"
    ),
    "anger_regular_51": (
        "こんなインチキ<ruby>商品<rt>しょうひん</rt></ruby>を<ruby>売<rt>う</rt></ruby>っているとは<ruby>何事<rt>なにごと</rt></ruby>だ！お<ruby>金<rt>かね</rt></ruby>を<ruby>返<rt>かえ</rt></ruby>せ！",
        "卖这种假冒伪劣商品算怎么回事！快把钱退回来！"
    ),
    "disgust_regular_59": (
        "<ruby>本物<rt>ほんもの</rt></ruby>と<ruby>思<rt>おも</rt></ruby>ったら<ruby>偽者<rt>にせもの</rt></ruby>だったなんて<ruby>本当<rt>ほんとう</rt></ruby>に<ruby>信<rt>しん</rt></ruby>じられない。<ruby>気持<rt>きも</rt></ruby>ち<ruby>悪<rt>わる</rt></ruby>い！",
        "以为是正品结果竟然是假货，真是难以置信。太恶心了！"
    ),
    "fear_regular_48": (
        "<ruby>国<rt>くに</rt></ruby>の<ruby>通貨<rt>つうか</rt></ruby><ruby>危機<rt>きき</rt></ruby>で<ruby>物価<rt>ぶっか</rt></ruby>が<ruby>暴騰<rt>ぼうとう</rt></ruby>して、<ruby>買<rt>か</rt></ruby>い<ruby>物<rt>もの</rt></ruby>ができなくなるかもしれない。",
        "受国家货币危机影响，物价暴涨，说不定以后都买不起东西了。"
    ),
    "sad_regular_17": (
        "<ruby>今日<rt>きょう</rt></ruby>の<ruby>試合<rt>しあい</rt></ruby>は<ruby>本当<rt>ほんとう</rt></ruby>に<ruby>惨敗<rt>ざんぱい</rt></ruby>だった。<ruby>全然<rt>ぜんぜん</rt></ruby><ruby>勝<rt>か</rt></ruby>てる<ruby>気<rt>き</rt></ruby>がしなかったけど、やっぱり<ruby>負<rt>ま</rt></ruby>けるとこんなに<ruby>悔<rt>くや</rt></ruby>しいんだな。",
        "今天的比赛真是惨败。虽然本来就觉得赢不了，但真输了还是好不甘心啊。"
    ),
    "sad_free_03": (
        "この<ruby>部活動<rt>ぶかつどう</rt></ruby>が<ruby>廃部<rt>はいぶ</rt></ruby>になると<ruby>聞<rt>き</rt></ruby>いた<ruby>時<rt>とき</rt></ruby>、<ruby>胸<rt>むね</rt></ruby>が<ruby>締<rt>し</rt></ruby>め<ruby>付<rt>つ</rt></ruby>けられる<ruby>思<rt>おも</rt></ruby>いがした。もう<ruby>二度<rt>にど</rt></ruby>とこの<ruby>場所<rt>ばしょ</rt></ruby>で、<ruby>友達<rt>ともだち</rt></ruby>と<ruby>一緒<rt>いっしょ</rt></ruby>に<ruby>汗<rt>あせ</rt></ruby>をかいたり、<ruby>笑<rt>わら</rt></ruby>ったりすることができないんだ。",
        "听说这个社团要解散时，心里像被揪紧一样难受。再也不能在这里和朋友们一起挥洒汗水、开怀大笑了。"
    ),
    "sad_regular_42": (
        "<ruby>今回<rt>こんかい</rt></ruby>の<ruby>試験<rt>しけん</rt></ruby>の<ruby>点数<rt>てんすう</rt></ruby>は<ruby>絶望的<rt>ぜつぼうてき</rt></ruby>に<ruby>低<rt>ひく</rt></ruby>くて、もう<ruby>何<rt>なに</rt></ruby>もできないと<ruby>思<rt>おも</rt></ruby>ってしまう。",
        "这次考试的分数低得令人绝望，总觉得自己什么都做不到了。"
    ),
    "anger_regular_43": (
        "<ruby>何度<rt>なんど</rt></ruby>も<ruby>夫婦喧嘩<rt>ふうふげんか</rt></ruby>してどうするんだ？<ruby>話<rt>はな</rt></ruby>し<ruby>合<rt>あ</rt></ruby>いができないなら、<ruby>別<rt>わか</rt></ruby>れた<ruby>方<rt>ほう</rt></ruby>がいいんじゃないか。",
        "老是夫妻吵架有什么用？要是没法好好沟通，不如分开算了。"
    ),
    "sad_regular_37": (
        "<ruby>最近<rt>さいきん</rt></ruby><ruby>夫婦喧嘩<rt>ふうふげんか</rt></ruby>が<ruby>増<rt>ふ</rt></ruby>えて、とうとう<ruby>別居<rt>べっきょ</rt></ruby>することになった。<ruby>寂<rt>さび</rt></ruby>しくて<ruby>泣<rt>な</rt></ruby>きたくなる。",
        "最近夫妻吵架越来越多，最后还是决定分居了。好寂寞，真想哭。"
    ),
    "sad_regular_19": (
        "<ruby>彼女<rt>かのじょ</rt></ruby>にフラれたのは<ruby>本当<rt>ほんとう</rt></ruby>に<ruby>悔<rt>くや</rt></ruby>しい。こんなに<ruby>愛<rt>あい</rt></ruby>しているのに、どうして<ruby>私<rt>わたし</rt></ruby>とは<ruby>一緒<rt>いっしょ</rt></ruby>にいたくないのか。",
        "被她甩了真的好不甘心。我这么爱她，为什么她不愿和我在一起呢？"
    ),
    "sad_regular_63": (
        "<ruby>彼<rt>かれ</rt></ruby>と<ruby>別<rt>わか</rt></ruby>れたけど、<ruby>未練<rt>みれん</rt></ruby>がまだあって、ずっと<ruby>彼<rt>かれ</rt></ruby>のことを<ruby>考<rt>かんが</rt></ruby>えてしまって、もう<ruby>一度<rt>いちど</rt></ruby>やり<ruby>直<rt>なお</rt></ruby>したいと<ruby>思<rt>おも</rt></ruby>うけど、もう<ruby>無理<rt>むり</rt></ruby>だろうな。",
        "虽然和他分手了，但我心里还有留恋，总忍不住想起他，很想重新来过，大概已经不可能了吧。"
    ),
    "happy_regular_42": (
        "<ruby>今日<rt>きょう</rt></ruby>はプロジェクトを<ruby>完成<rt>かんせい</rt></ruby>させたんだ！<ruby>本当<rt>ほんとう</rt></ruby>に<ruby>大変<rt>たいへん</rt></ruby>だったけど、クライアントからのフィードバックを<ruby>聞<rt>き</rt></ruby>いて、この<ruby>仕事<rt>しごと</rt></ruby>にやりがいを<ruby>感<rt>かん</rt></ruby>じているよ！",
        "今天终于把项目做完了！虽然过程很辛苦，但听到客户的反馈后，我觉得这份工作特别有成就感！"
    ),
    "disgust_regular_10": (
        "あの<ruby>専横<rt>せんおう</rt></ruby>な<ruby>上司<rt>じょうし</rt></ruby>には<ruby>本当<rt>ほんとう</rt></ruby>に<ruby>辟易<rt>へきえき</rt></ruby>としてしまいます。<ruby>仕事<rt>しごと</rt></ruby>ができるとは<ruby>言<rt>い</rt></ruby>え、<ruby>人間性<rt>にんげんせい</rt></ruby>が<ruby>欠如<rt>けつじょ</rt></ruby>していると<ruby>思<rt>おも</rt></ruby>います。",
        "对那位专横独断的上司我真是受够了。虽然业务能力强，但我觉得他缺乏基本的人情味。"
    ),
    "anger_regular_59": (
        "<ruby>私<rt>わたし</rt></ruby>たちの<ruby>提案<rt>ていあん</rt></ruby>が<ruby>却下<rt>きゃっか</rt></ruby>されたって<ruby>本当<rt>ほんとう</rt></ruby>ですか？もっと<ruby>真剣<rt>しんけん</rt></ruby>に<ruby>検討<rt>けんとう</rt></ruby>してくださいよ。",
        "我们的提案被驳回了吗，真的假的？请再认真考虑一下吧！"
    ),
    "sad_regular_50": (
        "<ruby>最近<rt>さいきん</rt></ruby><ruby>運動不足<rt>うんどうぶそく</rt></ruby>と<ruby>食生活<rt>しょくせいかつ</rt></ruby>の<ruby>乱<rt>みだ</rt></ruby>れで、<ruby>医者<rt>いしゃ</rt></ruby>から<ruby>高脂血症<rt>こうしけっしょう</rt></ruby>と<ruby>診断<rt>しんだん</rt></ruby>された。<ruby>自分<rt>じぶん</rt></ruby>がこんなに<ruby>健康<rt>けんこう</rt></ruby>を<ruby>害<rt>がい</rt></ruby>しているのを<ruby>思<rt>おも</rt></ruby>うと、<ruby>悲<rt>かな</rt></ruby>しくなってしまう。",
        "最近因为缺乏运动、饮食不规律，被医生诊断出高脂血症。想到自己把身体糟蹋成这样，心里真难过。"
    ),
    "fear_regular_10": (
        "ばい<ruby>菌<rt>きん</rt></ruby>に<ruby>感染<rt>かんせん</rt></ruby>してしまったら<ruby>大変<rt>たいへん</rt></ruby>なことになる！<ruby>早<rt>はや</rt></ruby>く<ruby>医者<rt>いしゃ</rt></ruby>に<ruby>診<rt>み</rt></ruby>てもらわなきゃ。",
        "要是被细菌感染就麻烦了！得赶紧让医生看看。"
    ),
    "fear_regular_23": (
        "<ruby>傷口<rt>きずぐち</rt></ruby>から<ruby>細菌<rt>さいきん</rt></ruby>が<ruby>入<rt>はい</rt></ruby>って<ruby>敗血症<rt>はいけつしょう</rt></ruby>になったら、もう<ruby>手遅<rt>ておく</rt></ruby>れになってしまうかもしれない。<ruby>早<rt>はや</rt></ruby>く<ruby>病院<rt>びょういん</rt></ruby>に<ruby>行<rt>い</rt></ruby>かなければ。",
        "万一细菌从伤口进入引发败血症，可能就来不及了。必须赶紧去医院。"
    ),
    "sad_regular_54": (
        "<ruby>手術後<rt>しゅじゅつご</rt></ruby>に<ruby>合併症<rt>がっぺいしょう</rt></ruby>が<ruby>起<rt>お</rt></ruby>きてしまって、また<ruby>入院<rt>にゅういん</rt></ruby>しなければならなくなった。こんなに<ruby>長<rt>なが</rt></ruby>い<ruby>間<rt>あいだ</rt></ruby>、<ruby>病院<rt>びょういん</rt></ruby>で<ruby>過<rt>す</rt></ruby>ごすのは<ruby>辛<rt>つら</rt></ruby>い。",
        "手术后出现了并发症，不得不再次住院。要在医院里度过这么长时间，真的太煎熬了。"
    ),
    "fear_regular_03": (
        "<ruby>地震<rt>じしん</rt></ruby>だ！<ruby>早<rt>はや</rt></ruby>く<ruby>逃<rt>に</rt></ruby>げろ！",
        "地震了！快跑！"
    ),
    "fear_regular_34": (
        "あの<ruby>建物<rt>たてもの</rt></ruby>は<ruby>地震<rt>じしん</rt></ruby>の<ruby>後<rt>あと</rt></ruby>から<ruby>不安定<rt>ふあんてい</rt></ruby>のままになっていた、<ruby>今<rt>いま</rt></ruby>いるのはとても<ruby>危険<rt>きけん</rt></ruby>だ。",
        "那栋建筑自地震之后一直处于不稳固的状态，现在待在里面非常危险。"
    ),
    "fear_regular_25": (
        "この<ruby>雨<rt>あめ</rt></ruby>が<ruby>続<rt>つづ</rt></ruby>けば、もしかしたら<ruby>大洪水<rt>だいこうずい</rt></ruby>になるかもしれない。すぐに<ruby>避難<rt>ひなん</rt></ruby>しなければ。",
        "如果这场雨一直下下去，说不定会引发大洪水。必须立刻去避难。"
    ),
    "fear_regular_21": (
        "あの<ruby>恐<rt>おそ</rt></ruby>るべき<ruby>巨大<rt>きょだい</rt></ruby>な<ruby>竜巻<rt>たつまき</rt></ruby>が<ruby>私<rt>わたし</rt></ruby>たちの<ruby>方<rt>ほう</rt></ruby>に<ruby>向<rt>む</rt></ruby>かって<ruby>来<rt>き</rt></ruby>ています！<ruby>早<rt>はや</rt></ruby>く<ruby>避難<rt>ひなん</rt></ruby>しましょう！",
        "那股可怕的巨大龙卷风正朝我们这边袭来！大家快点避难！"
    ),
    "fear_regular_76": (
        "<ruby>今日<rt>きょう</rt></ruby>の<ruby>嵐<rt>あらし</rt></ruby>はとても<ruby>恐<rt>おそ</rt></ruby>ろしいですね。<ruby>家<rt>いえ</rt></ruby>に<ruby>帰<rt>かえ</rt></ruby>って<ruby>避難<rt>ひなん</rt></ruby>しなくては！",
        "今天的暴风雨真吓人啊。必须赶紧回家躲避！"
    ),
    "fear_free_06": (
        "<ruby>火事<rt>かじ</rt></ruby>だ！すぐに<ruby>避難<rt>ひなん</rt></ruby>しましょう！",
        "着火了！请立刻疏散避难！"
    ),
    "disgust_free_07": (
        "<ruby>隣人<rt>りんじん</rt></ruby>たちは<ruby>毎晩<rt>まいばん</rt></ruby><ruby>騒騒<rt>そうぞう</rt></ruby>しいパーティーを<ruby>開<rt>ひら</rt></ruby>いて、<ruby>私<rt>わたし</rt></ruby>たちの<ruby>睡眠<rt>すいみん</rt></ruby>を<ruby>妨<rt>さまた</rt></ruby>げている。<ruby>本当<rt>ほんとう</rt></ruby>にうんざりだ。",
        "邻居们每晚都开吵闹的派对，吵得我们根本睡不着。真是烦透了。"
    ),
    "disgust_regular_57": (
        "この<ruby>音楽<rt>おんがく</rt></ruby>、<ruby>騒<rt>さわ</rt></ruby>がしすぎて<ruby>集中<rt>しゅうちゅう</rt></ruby>できないよ。",
        "这音乐太吵了，根本没法集中精力啊。"
    ),
    "disgust_regular_26": (
        "あんなにたくさんの<ruby>人<rt>ひと</rt></ruby>がいる<ruby>人<rt>ひと</rt></ruby>ごみに<ruby>入<rt>はい</rt></ruby>るなんて<ruby>嫌<rt>いや</rt></ruby>です。<ruby>息苦<rt>いきぐる</rt></ruby>しくて<ruby>動<rt>うご</rt></ruby>けないし、<ruby>汗<rt>あせ</rt></ruby>でベタベタして<ruby>不快感<rt>ふかいかん</rt></ruby>しかありません。",
        "我可不想挤进那么多人的大队伍里。既憋闷得动弹不得，又浑身黏糊糊的，只觉得难受。"
    ),
    "disgust_regular_58": (
        "<ruby>何<rt>なん</rt></ruby>でこんなに<ruby>人<rt>ひと</rt></ruby>が<ruby>多<rt>おお</rt></ruby>いんだよ！もう<ruby>一歩<rt>いっぽ</rt></ruby>も<ruby>動<rt>うご</rt></ruby>けないじゃないか！",
        "为什么人这么多啊！简直寸步难行了！"
    ),
    "anger_regular_46": (
        "<ruby>最低<rt>さいてい</rt></ruby>な<ruby>態度<rt>たいど</rt></ruby>だよ。もう<ruby>少<rt>すこ</rt></ruby>しマナーを<ruby>守<rt>まも</rt></ruby>れよ。",
        "这态度太差劲了。稍微讲点礼貌规矩吧。"
    ),
    "anger_regular_40": (
        "<ruby>私<rt>わたし</rt></ruby>のプライバシーを<ruby>侵害<rt>しんがい</rt></ruby>するなんて、どういうつもりだ？",
        "侵犯我的隐私，你到底是什么意思？"
    ),
    "fleurs_1617": (
        "クルーガー<ruby>国立公園<rt>こくりつこうえん</rt></ruby>（KNP）は、<ruby>南<rt>みなみ</rt></ruby>アフリカの<ruby>北東部<rt>ほくとうぶ</rt></ruby>に<ruby>位置<rt>いち</rt></ruby>し、<ruby>東<rt>ひがし</rt></ruby>はモザンビーク、<ruby>北<rt>きた</rt></ruby>はジンバブエとの<ruby>国境<rt>こっきょう</rt></ruby>に<ruby>沿<rt>そ</rt></ruby>って<ruby>走<rt>はし</rt></ruby>り、<ruby>南<rt>みなみ</rt></ruby>の<ruby>国境<rt>こっきょう</rt></ruby>はクロコダイル<ruby>川<rt>がわ</rt></ruby>になっています。",
        "克鲁格国家公园（KNP）位于南非东北部，东接莫桑比克、北邻津巴布韦边境，南界为鳄鱼河。"
    ),
    "fleurs_1824": (
        "エジプトの<ruby>死者<rt>ししゃ</rt></ruby>の<ruby>谷<rt>たに</rt></ruby>に<ruby>広<rt>ひろ</rt></ruby>がるギザ<ruby>高原<rt>こうげん</rt></ruby>（ギザの<ruby>墓地遺跡<rt>ぼちいせき</rt></ruby>）には、<ruby>何基<rt>なんき</rt></ruby>ものピラミッド（その<ruby>最大<rt>さいだい</rt></ruby>がギザの<ruby>大<rt>だい</rt></ruby>ピラミッド）、いくつもの<ruby>小<rt>ちい</rt></ruby>さい<ruby>墓<rt>はか</rt></ruby>、<ruby>神殿<rt>しんでん</rt></ruby>、そして<ruby>偉大<rt>いだい</rt></ruby>なスフィンクスがあります。",
        "延伸在埃及谷地的吉萨高原（吉萨墓葬遗址）上，矗立着多座金字塔（其中最大的是吉萨大金字塔）、众多小型墓葬、神庙以及宏伟的狮身人面像。"
    ),
    "fleurs_1892": (
        "ここはイギリスの<ruby>植民地<rt>しょくみんち</rt></ruby><ruby>支配者<rt>しはいしゃ</rt></ruby>が<ruby>自分<rt>じぶん</rt></ruby>たちの<ruby>領土<rt>りょうど</rt></ruby>とした<ruby>場所<rt>ばしょ</rt></ruby>なので、<ruby>植民地時代<rt>しょくみんちじだい</rt></ruby>の<ruby>証拠<rt>しょうこ</rt></ruby>を<ruby>探<rt>さが</rt></ruby>そうとする<ruby>方<rt>かた</rt></ruby>は、ここから<ruby>始<rt>はじ</rt></ruby>めるのが<ruby>良<rt>よ</rt></ruby>いでしょう。",
        "这里曾是英国殖民统治者划为领土的区域，因此想探寻殖民时期历史印记的游客，最好从这里开始游览。"
    ),
    "fleurs_1813": (
        "バルセロナの<ruby>公用語<rt>こうようご</rt></ruby>はカタルーニャ<ruby>語<rt>ご</rt></ruby>とスペイン<ruby>語<rt>ご</rt></ruby>です。<ruby>約半数<rt>やくはんすう</rt></ruby>がカタルーニャ<ruby>語<rt>ご</rt></ruby>を<ruby>好<rt>この</rt></ruby>み、<ruby>大多数<rt>だいたすう</rt></ruby>がカタルーニャ<ruby>語<rt>ご</rt></ruby>を<ruby>理解<rt>りかい</rt></ruby>し、ほぼ<ruby>全員<rt>ぜんいん</rt></ruby>がスペイン<ruby>語<rt>ご</rt></ruby>を<ruby>知<rt>し</rt></ruby>っています。",
        "巴塞罗那的官方语言是加泰罗尼亚语和西班牙语。约半数居民偏好使用加泰罗尼亚语，大多数人能听懂它，且几乎人人都会西班牙语。"
    ),
    "fleurs_1715": (
        "メトロの<ruby>構内<rt>こうない</rt></ruby>や<ruby>車内<rt>しゃない</rt></ruby>の<ruby>定期<rt>ていき</rt></ruby>アナウンスはカタルーニャ<ruby>語<rt>ご</rt></ruby>のみですが、<ruby>事故<rt>じこ</rt></ruby>による<ruby>遅延<rt>ちえん</rt></ruby>などの<ruby>際<rt>さい</rt></ruby>には<ruby>自動<rt>じどう</rt></ruby>システムによってスペイン<ruby>語<rt>ご</rt></ruby>、<ruby>英語<rt>えいご</rt></ruby>、フランス<ruby>語<rt>ご</rt></ruby>、アラビア<ruby>語<rt>ご</rt></ruby>、<ruby>日本語<rt>にほんご</rt></ruby>といった<ruby>各言語<rt>かくげんご</rt></ruby>でアナウンスされます。",
        "地铁站内和车厢里的常规广播只用加泰罗尼亚语，但在发生事故延误等情况时，自动系统会用西班牙语、英语、法语、阿拉伯语、日语等多种语言播报。"
    ),
    "fleurs_1911": (
        "<ruby>同<rt>おな</rt></ruby>じように、シェンゲンビザさえ<ruby>取得<rt>しゅとく</rt></ruby>すれば、シェンゲン<ruby>加盟国<rt>かめいこく</rt></ruby>のビザを<ruby>個別<rt>こべつ</rt></ruby>に<ruby>申請<rt>しんせい</rt></ruby>する<ruby>必要<rt>ひつよう</rt></ruby>がなくなり、<ruby>時間<rt>じかん</rt></ruby>、<ruby>費用<rt>ひよう</rt></ruby>、<ruby>事務処理<rt>じむしょり</rt></ruby>の<ruby>手間<rt>てま</rt></ruby>が<ruby>相当<rt>そうとう</rt></ruby>に<ruby>省<rt>はぶ</rt></ruby>けます。",
        "同样，只要办好申根签证，就无需逐个申请各申根成员国签证，能省下大量时间、费用和手续。"
    ),
    "fleurs_1865": (
        "サンクトペテルブルクのクルーズには<ruby>街<rt>まち</rt></ruby>での<ruby>滞在時間<rt>たいざいじかん</rt></ruby>が<ruby>含<rt>ふく</rt></ruby>まれています。クルーズの<ruby>乗客<rt>じょうきゃく</rt></ruby>はビザが<ruby>免除<rt>めんじょ</rt></ruby>されます（<ruby>条件<rt>じょうけん</rt></ruby>を<ruby>確認<rt>かくにん</rt></ruby>してください）。",
        "圣彼得堡邮轮行程包含市区停留时间。邮轮乘客可享受免签入境（请提前确认适用条件）。"
    ),
    "fleurs_1968": (
        "クルーズによっては<ruby>案内書<rt>あんないしょ</rt></ruby>にドイツのベルリンが<ruby>載<rt>の</rt></ruby>っています。<ruby>上<rt>うえ</rt></ruby>の<ruby>地図<rt>ちず</rt></ruby>からおわかりのように、ベルリンは<ruby>海<rt>うみ</rt></ruby>から<ruby>離<rt>はな</rt></ruby>れており、<ruby>市街観光<rt>しがいかんこう</rt></ruby>はクルーズ<ruby>料金<rt>りょうきん</rt></ruby>とは<ruby>別<rt>べつ</rt></ruby>になります。",
        "部分邮轮手册里会写到德国柏林。但从上方地图可以看出，柏林离海很远，市区观光费用通常不包含在船票内。"
    ),
    "fleurs_1888": (
        "<ruby>再入国<rt>さいにゅうこく</rt></ruby>ショックは（<ruby>新婚旅行<rt>しんこんりょこう</rt></ruby>の<ruby>時期<rt>じき</rt></ruby>が<ruby>少<rt>すく</rt></ruby>ない）カルチャーショックよりも<ruby>早<rt>はや</rt></ruby>く<ruby>訪<rt>おとず</rt></ruby>れ、<ruby>長引<rt>ながび</rt></ruby>き、より<ruby>症状<rt>しょうじょう</rt></ruby>が<ruby>悪化<rt>あっか</rt></ruby>することがあります。",
        "归国后的“逆文化冲击”往往比出国时的文化冲击来得更快（蜜月期很短）、持续更久，且不适感可能更强烈。"
    ),
    "fleurs_2000": (
        "<ruby>冬<rt>ふゆ</rt></ruby>に<ruby>北<rt>きた</rt></ruby>バルト<ruby>海<rt>かい</rt></ruby>を<ruby>横断<rt>おうだん</rt></ruby>する<ruby>場合<rt>ばあい</rt></ruby>は、<ruby>船室<rt>せんしつ</rt></ruby>の<ruby>位置<rt>いち</rt></ruby>を<ruby>確認<rt>かくにん</rt></ruby>してください。<ruby>氷<rt>こおり</rt></ruby>の<ruby>中<rt>なか</rt></ruby>を<ruby>突<rt>つ</rt></ruby>き<ruby>進<rt>すす</rt></ruby>む<ruby>際<rt>さい</rt></ruby>に<ruby>最<rt>もっと</rt></ruby>も<ruby>影響<rt>えいきょう</rt></ruby>を<ruby>受<rt>う</rt></ruby>ける<ruby>船室<rt>せんしつ</rt></ruby>では<ruby>恐<rt>おそ</rt></ruby>ろしいほどの<ruby>騒音<rt>そうおん</rt></ruby>が<ruby>鳴<rt>な</rt></ruby>り<ruby>響<rt>ひび</rt></ruby>きます。",
        "冬季乘船横渡北波罗的海时，请务必确认船舱位置。在破冰前行时，受冲击最明显的船舱会响起极其刺耳的轰鸣声。"
    ),
    "fleurs_1774": (
        "<ruby>離島<rt>りとう</rt></ruby>では、<ruby>英国<rt>えいこく</rt></ruby>と<ruby>米国<rt>べいこく</rt></ruby>の<ruby>通貨<rt>つうか</rt></ruby>を<ruby>使<rt>つか</rt></ruby>えますが、おそらくクレジットカードは<ruby>使<rt>つか</rt></ruby>えません。<ruby>可能<rt>かのう</rt></ruby>な<ruby>支払<rt>しはら</rt></ruby>い<ruby>方法<rt>ほうほう</rt></ruby>を<ruby>前<rt>まえ</rt></ruby>もって<ruby>所有者<rt>しょゆうしゃ</rt></ruby>に<ruby>確認<rt>かくにん</rt></ruby>しておきましょう。",
        "在离岛可以使用英镑和美元，但大概率无法刷信用卡。请务必提前向店主确认可用的支付方式。"
    ),
    "fleurs_1855": (
        "ライオンのプライドは、<ruby>狼<rt>おおかみ</rt></ruby>や<ruby>犬<rt>いぬ</rt></ruby>の<ruby>群<rt>む</rt></ruby>れに<ruby>似<rt>に</rt></ruby>た<ruby>行動<rt>こうどう</rt></ruby>を<ruby>示<rt>しめ</rt></ruby>し、<ruby>動物<rt>どうぶつ</rt></ruby>は<ruby>驚<rt>おどろ</rt></ruby>くほど<ruby>行動<rt>こうどう</rt></ruby>のライオン（が、<ruby>他<rt>ほか</rt></ruby>の<ruby>大<rt>おお</rt></ruby>きな<ruby>猫<rt>ねこ</rt></ruby>）に<ruby>似<rt>に</rt></ruby>ていて、<ruby>獲物<rt>えもの</rt></ruby>を<ruby>逃<rt>のが</rt></ruby>さずに<ruby>仕留<rt>しと</rt></ruby>めます。",
        "狮群的协作行为与狼群或犬群颇为相似，它们配合默契，能稳准狠地将猎物收入囊中。"
    ),
    "fleurs_1680": (
        "<ruby>実<rt>じつ</rt></ruby>に<ruby>均整<rt>きんせい</rt></ruby>の<ruby>取<rt>と</rt></ruby>れた<ruby>体<rt>からだ</rt></ruby>で<ruby>運動能力<rt>うんどうのうりょく</rt></ruby>の<ruby>高<rt>たか</rt></ruby>い<ruby>虎<rt>とら</rt></ruby>は、（うまくはないものの）<ruby>登<rt>のぼ</rt></ruby>ったり、<ruby>泳<rt>およ</rt></ruby>いだり、<ruby>長<rt>なが</rt></ruby>い<ruby>距離<rt>きょり</rt></ruby>を<ruby>跳<rt>と</rt></ruby>んだり、たくましい<ruby>人間<rt>にんげん</rt></ruby>の5<ruby>倍<rt>ばい</rt></ruby>の<ruby>力<rt>ちから</rt></ruby>で<ruby>引<rt>ひ</rt></ruby>っ<ruby>張<rt>ぱ</rt></ruby>ったりできます。",
        "体态匀称、运动能力极强的老虎不仅能攀爬、游泳、远跳，拖拽力量更是强壮成年人的五倍。"
    ),
    "fleurs_1942": (
        "<ruby>私<rt>わたし</rt></ruby>たちは<ruby>植物<rt>しょくぶつ</rt></ruby>で<ruby>家<rt>いえ</rt></ruby>を<ruby>造<rt>つく</rt></ruby>り、<ruby>植物<rt>しょくぶつ</rt></ruby>から<ruby>衣類<rt>いるい</rt></ruby>を<ruby>作<rt>つく</rt></ruby>ります。<ruby>日々<rt>ひび</rt></ruby><ruby>食<rt>た</rt></ruby>べる<ruby>食材<rt>しょくざい</rt></ruby>の<ruby>多<rt>おお</rt></ruby>くが<ruby>植物<rt>しょくぶつ</rt></ruby>です。<ruby>植物<rt>しょくぶつ</rt></ruby>がなければ<ruby>動物<rt>どうぶつ</rt></ruby>は<ruby>生<rt>い</rt></ruby>きていけません。",
        "我们用植物建造房屋、制作衣物，日常所吃的许多食材也来自植物。没有植物，动物就无法生存。"
    ),
    "fleurs_1719": (
        "<ruby>悪天候<rt>あくてんこう</rt></ruby>とは、<ruby>物理的<rt>ぶつりてき</rt></ruby><ruby>被害<rt>ひがい</rt></ruby>、<ruby>深刻<rt>しんこく</rt></ruby>な<ruby>社会的<rt>しゃかいてき</rt></ruby><ruby>混乱<rt>こんらん</rt></ruby>、<ruby>人命<rt>じんめい</rt></ruby>に<ruby>関<rt>かか</rt></ruby>わる<ruby>被害<rt>ひがい</rt></ruby>につながりうる<ruby>危険<rt>きけん</rt></ruby>な<ruby>気象現象<rt>きしょうげんしょう</rt></ruby>の<ruby>総称<rt>そうしょう</rt></ruby>です。",
        "极端恶劣天气是指可能造成财产损毁、严重社会秩序混乱乃至危及生命安全的危险气象现象总称。"
    ),
    "fleurs_1971": (
        "<ruby>強風<rt>きょうふう</rt></ruby>、ひょう、<ruby>過度<rt>かど</rt></ruby>の<ruby>降水量<rt>こうすいりょう</rt></ruby>、および<ruby>山火事<rt>やまかじ</rt></ruby>は、<ruby>雷雨<rt>らいう</rt></ruby>、<ruby>竜巻<rt>たつまき</rt></ruby>、<ruby>水噴<rt>みずふ</rt></ruby>き、およびサイクロンなどの<ruby>厳<rt>きび</rt></ruby>しい<ruby>気象形態<rt>きしょうけいたい</rt></ruby>やその<ruby>影響<rt>えいきょう</rt></ruby>によるものです。",
        "大风、冰雹、强降水及山火，均由雷暴、龙卷风、水龙卷和气旋等剧烈天气系统及其连锁影响所引发。"
    ),
    "fleurs_2001": (
        "<ruby>旅行計画<rt>りょこうけいかく</rt></ruby>に<ruby>影響<rt>えいきょう</rt></ruby>を<ruby>及<rt>およ</rt></ruby>ぼすことがあるので、<ruby>旅行者<rt>りょこうしゃ</rt></ruby>の<ruby>方々<rt>かたがた</rt></ruby>には、<ruby>旅先<rt>たびさき</rt></ruby>の<ruby>地域<rt>ちいき</rt></ruby>に<ruby>影響<rt>えいきょう</rt></ruby>を<ruby>及<rt>およ</rt></ruby>ぼしうる<ruby>悪天候<rt>あくてんこう</rt></ruby>のリスクを<ruby>認識<rt>にんしき</rt></ruby>することを<ruby>強<rt>つよ</rt></ruby>くお<ruby>勧<rt>すす</rt></ruby>めします。",
        "由于恶劣天气可能打乱行程，强烈建议出行游客提前了解目的地可能面临的极端天气风险。"
    ),
    "fleurs_1685": (
        "<ruby>例<rt>たと</rt></ruby>えば、<ruby>世界<rt>せかい</rt></ruby>で<ruby>最<rt>もっと</rt></ruby>も<ruby>普及<rt>ふきゅう</rt></ruby>している<ruby>静止画写真<rt>せいしがしゃしん</rt></ruby>のフィルム<ruby>形式<rt>けいしき</rt></ruby>は35mmで、これはアナログフィルム<ruby>時代<rt>じだい</rt></ruby>の<ruby>終<rt>お</rt></ruby>わり<ruby>頃<rt>ごろ</rt></ruby>には<ruby>主流<rt>しゅりゅう</rt></ruby>のフィルムサイズでした。",
        "例如，全球最普及的静态摄影胶片规格是 35 毫米，在模拟胶片时代末期它是绝对的主流画幅。"
    ),
    "fleurs_1969": (
        "<ruby>主<rt>おも</rt></ruby>な<ruby>被写体<rt>ひしゃたい</rt></ruby>を<ruby>配置<rt>はいち</rt></ruby>すべき<ruby>最<rt>もっと</rt></ruby>も<ruby>効果的<rt>こうかてき</rt></ruby>な<ruby>位置<rt>いち</rt></ruby>は、<ruby>画像<rt>がぞう</rt></ruby>を<ruby>縦横<rt>たてよこ</rt></ruby>3<ruby>分<rt>ぶん</rt></ruby>の1ずつに<ruby>分割<rt>ぶんかつ</rt></ruby>した<ruby>線<rt>せん</rt></ruby>の<ruby>交点<rt>こうてん</rt></ruby>に<ruby>囲<rt>かこ</rt></ruby>まれた<ruby>部分<rt>ぶぶん</rt></ruby>（<ruby>例<rt>れい</rt></ruby>を<ruby>参照<rt>さんしょう</rt></ruby>）とされます。",
        "摆放主体的最佳构图位置，通常是将画面横纵各三等分后，几条分割线交点所围成的区域（即三分法构图）。"
    ),
    "fleurs_1850": (
        "これにより、<ruby>基地局<rt>きちきょく</rt></ruby>がデュアルバンド<ruby>無線<rt>むせん</rt></ruby>を<ruby>搭載<rt>とうさい</rt></ruby>していれば、802.11a、802.11b、802.11gとの<ruby>下位互換性<rt>かいごかんせい</rt></ruby>を<ruby>確保<rt>かくほ</rt></ruby>することができます。",
        "只要路由器配备了双频无线模块，就能确保向下兼容 802.11a、802.11b 和 802.11g 协议。"
    ),
    "fleurs_1529": (
        "RingのCEOであるジェイミー・スミノフは<ruby>以前<rt>いぜん</rt></ruby>に、<ruby>玄関<rt>げんかん</rt></ruby>の<ruby>呼<rt>よ</rt></ruby>び<ruby>出<rt>だ</rt></ruby>し<ruby>音<rt>おん</rt></ruby>がガレージにある<ruby>自分店<rt>じぶんみせ</rt></ruby>から<ruby>聞<rt>き</rt></ruby>こえなかったことから<ruby>事業<rt>じぎょう</rt></ruby>を<ruby>始<rt>はじ</rt></ruby>めたと<ruby>述<rt>の</rt></ruby>べました。",
        "Ring 首席执行官杰米·西米诺夫曾表示，自己创业的契机是在车库工作室里听不到大门口的门铃声。"
    ),
    "fleurs_1546": (
        "<ruby>羽毛<rt>うもう</rt></ruby>の<ruby>構造<rt>こうぞう</rt></ruby>から、<ruby>飛行<rt>ひこう</rt></ruby>の<ruby>目的<rt>もくてき</rt></ruby>ではなく、<ruby>体温調節<rt>たいおんちょうせつ</rt></ruby>や<ruby>視覚的<rt>しかくてき</rt></ruby><ruby>効果<rt>こうか</rt></ruby>に<ruby>使用<rt>しよう</rt></ruby>されていたと<ruby>推測<rt>すいそく</rt></ruby>されます。<ruby>研究者<rt>けんきゅうしゃ</rt></ruby>らは、これが<ruby>若<rt>わか</rt></ruby>い<ruby>恐竜<rt>きょうりゅう</rt></ruby>の<ruby>尾<rt>お</rt></ruby>であるにもかかわらず、<ruby>標本<rt>ひょうほん</rt></ruby>は<ruby>大人<rt>おとな</rt></ruby>の<ruby>羽毛<rt>うもう</rt></ruby>を<ruby>示<rt>しめ</rt></ruby>しており、ヒヨコの<ruby>羽毛<rt>うもう</rt></ruby>ではないことを<ruby>示唆<rt>しさ</rt></ruby>しました。",
        "从羽毛结构推测，它并非用于飞行，而是用于调节体温或视觉展示。研究者指出，尽管标本来自幼年恐龙尾巴，其羽毛形态却属于成年羽毛而非雏鸟绒羽。"
    ),
    "fleurs_1842": (
        "<ruby>恐竜<rt>きょうりゅう</rt></ruby>の<ruby>羽毛<rt>うもう</rt></ruby>には<ruby>羽軸<rt>うじく</rt></ruby>と<ruby>呼<rt>よ</rt></ruby>ばれる<ruby>十分<rt>じゅうぶん</rt></ruby>に<ruby>発達<rt>はったつ</rt></ruby>した<ruby>軸<rt>じく</rt></ruby>がないものの、<ruby>他<rt>ほか</rt></ruby>の<ruby>羽毛<rt>うもう</rt></ruby>の<ruby>特徴<rt>とくちょう</rt></ruby>である<ruby>綿羽<rt>めんう</rt></ruby>や<ruby>小羽枝<rt>しょううし</rt></ruby>があることから、<ruby>研究者<rt>けんきゅうしゃ</rt></ruby>らは<ruby>羽軸<rt>うじく</rt></ruby>はこうした<ruby>他<rt>ほか</rt></ruby>の<ruby>特徴<rt>とくちょう</rt></ruby>よりも<ruby>後<rt>あと</rt></ruby>に<ruby>起<rt>お</rt></ruby>きた<ruby>進化<rt>しんか</rt></ruby>であった<ruby>可能性<rt>かのうせい</rt></ruby>が<ruby>高<rt>たか</rt></ruby>いと<ruby>推測<rt>すいそく</rt></ruby>しています。",
        "恐龙羽毛虽尚未长出成熟的羽轴，但已具备羽枝和小羽枝结构，研究者因此推断羽轴很可能是晚于这些特征才演化出来的。"
    ),
    "fleurs_1714": (
        "<ruby>衛星<rt>えいせい</rt></ruby>はロケットで<ruby>宇宙<rt>うちゅう</rt></ruby>に<ruby>送<rt>おく</rt></ruby>られました。<ruby>科学者<rt>かがくしゃ</rt></ruby>が<ruby>宇宙<rt>うちゅう</rt></ruby>で<ruby>望遠鏡<rt>ぼうえんきょう</rt></ruby>を<ruby>使<rt>つか</rt></ruby>う<ruby>理由<rt>りゆう</rt></ruby>は、<ruby>地球<rt>ちきゅう</rt></ruby>の<ruby>大気<rt>たいき</rt></ruby>によって<ruby>人間<rt>にんげん</rt></ruby>の<ruby>視界<rt>しかい</rt></ruby>に<ruby>入<rt>はい</rt></ruby>る<ruby>光<rt>ひかり</rt></ruby>や<ruby>景色<rt>けしき</rt></ruby>の<ruby>一部<rt>いちぶ</rt></ruby>が<ruby>歪<rt>ゆが</rt></ruby>むからです。",
        "卫星由火箭送入太空。科学家之所以要在太空架设望远镜，是因为地球大气层会扭曲进入人眼的部分光线与影像。"
    ),
    "fleurs_1890": (
        "<ruby>最新式<rt>さいしんしき</rt></ruby>の<ruby>研究用<rt>けんきゅうよう</rt></ruby><ruby>望遠鏡<rt>ぼうえんきょう</rt></ruby>の<ruby>多<rt>おお</rt></ruby>くは、<ruby>良好<rt>りょうこう</rt></ruby>な<ruby>大気条件<rt>たいきじょうけん</rt></ruby><ruby>下<rt>か</rt></ruby>で<ruby>観測<rt>かんそく</rt></ruby>できるように<ruby>遠隔地<rt>えんかくち</rt></ruby>の<ruby>巨大<rt>きょだい</rt></ruby>な<ruby>施設<rt>しせつ</rt></ruby>に<ruby>設置<rt>せっち</rt></ruby>されています。",
        "许多最先进的科研望远镜都建造在远离城市的大型天文台内，以期在更清澈的大气条件下进行观测。"
    ),
    "fleurs_1901": (
        "AIはSF<ruby>的<rt>てき</rt></ruby>な<ruby>意味合<rt>いみあ</rt></ruby>いが<ruby>強<rt>つよ</rt></ruby>いものの、コンピュータサイエンスにおける<ruby>非常<rt>ひじょう</rt></ruby>に<ruby>重要<rt>じゅうよう</rt></ruby>な<ruby>分野<rt>ぶんや</rt></ruby>を<ruby>形成<rt>けいせい</rt></ruby>しており、<ruby>行動<rt>こうどう</rt></ruby>、<ruby>学習<rt>がくしゅう</rt></ruby>、<ruby>知的適応<rt>ちてきてきおう</rt></ruby>を<ruby>機械<rt>きかい</rt></ruby>で<ruby>処理<rt>しょり</rt></ruby>します。",
        "人工智能听起来虽充满科幻色彩，却已成为计算机科学中极其核心的领域，致力于用机器实现行动、学习与智能适应。"
    ),
    "fleurs_1522": (
        "<ruby>技術<rt>ぎじゅつ</rt></ruby>は、<ruby>仮想<rt>かそう</rt></ruby><ruby>社会科見学<rt>しゃかいかがくけんがく</rt></ruby>による<ruby>学習方法<rt>がくしゅうほうほう</rt></ruby>を<ruby>提供<rt>ていきょう</rt></ruby>します。<ruby>生徒<rt>せいと</rt></ruby>たちは、<ruby>教室<rt>きょうしつ</rt></ruby>に<ruby>居<rt>い</rt></ruby>ながらにして、<ruby>博物館<rt>はくぶつかん</rt></ruby>の<ruby>工芸品<rt>こうげいひん</rt></ruby>を<ruby>見<rt>み</rt></ruby>たり、<ruby>水族館<rt>すいぞくかん</rt></ruby>を<ruby>訪<rt>おとず</rt></ruby>れたり、<ruby>美<rt>うつく</rt></ruby>しい<ruby>芸術<rt>げいじゅつ</rt></ruby>を<ruby>鑑賞<rt>かんしょう</rt></ruby>したりできます。",
        "现代科技带来了“虚拟社会实践”的新学习方式。学生们足不出教室，就能参观博物馆藏品、游览水族馆并欣赏精美艺术。"
    ),
    "fleurs_1881": (
        "また、<ruby>校外学習<rt>こうがいがくしゅう</rt></ruby>を<ruby>仮想的<rt>かそうてき</rt></ruby>に<ruby>共有<rt>きょうゆう</rt></ruby>することは、<ruby>旅行<rt>りょこう</rt></ruby>を<ruby>振<rt>ふ</rt></ruby>り<ruby>返<rt>かえ</rt></ruby>るとともに、<ruby>今後<rt>こんご</rt></ruby>の<ruby>授業<rt>じゅぎょう</rt></ruby>で<ruby>経験<rt>けいけん</rt></ruby>を<ruby>共有<rt>きょうゆう</rt></ruby>するうえですばらしい<ruby>方法<rt>ほうほう</rt></ruby>です。",
        "此外，通过线上虚拟方式分享校外实践经历，既能复盘旅程收获，也是今后课堂共享见闻的绝佳途径。"
    ),
    "fleurs_1990": (
        "ブログは<ruby>生徒<rt>せいと</rt></ruby>の<ruby>文章力<rt>ぶんしょうりょく</rt></ruby>を<ruby>向上<rt>こうじょう</rt></ruby>させるのにも<ruby>役立<rt>やくだ</rt></ruby>ちます。ブログを<ruby>書<rt>か</rt></ruby>き<ruby>始<rt>はじ</rt></ruby>めたばかりの<ruby>学生<rt>がくせい</rt></ruby>は<ruby>文法<rt>ぶんぽう</rt></ruby>もつづりもいい<ruby>加減<rt>かげん</rt></ruby>になりがちですが、<ruby>読<rt>よ</rt></ruby>み<ruby>手<rt>て</rt></ruby>がいることでそこに<ruby>変化<rt>へんか</rt></ruby>が<ruby>生<rt>う</rt></ruby>まれます。",
        "写博客也有助于提升学生的写作能力。刚开始写博客的学生常常疏忽语法和拼写，但一旦有了真实读者，这种习惯就会明显改善。"
    ),
    "fleurs_1852": (
        "ブログを<ruby>適切<rt>てきせつ</rt></ruby>に<ruby>使用<rt>しよう</rt></ruby>することで、「<ruby>学生<rt>がくせい</rt></ruby>たちの<ruby>分析力<rt>ぶんせきりょく</rt></ruby>や<ruby>批判力<rt>ひはんりょく</rt></ruby>が<ruby>向上<rt>こうじょう</rt></ruby>する。インターネット<ruby>素材<rt>そざい</rt></ruby>に<ruby>積極的<rt>せっきょくてき</rt></ruby>に<ruby>対応<rt>たいおう</rt></ruby>することで、<ruby>学生<rt>がくせい</rt></ruby>たちは<ruby>他者<rt>たしゃ</rt></ruby>が<ruby>書<rt>か</rt></ruby>いた<ruby>文脈<rt>ぶんみゃく</rt></ruby>で<ruby>自己<rt>じこ</rt></ruby>の<ruby>立場<rt>たちば</rt></ruby>を<ruby>定義<rt>ていぎ</rt></ruby>し、<ruby>具体的<rt>ぐたいてき</rt></ruby>な<ruby>問題<rt>もんだい</rt></ruby>について<ruby>自己<rt>じこ</rt></ruby>の<ruby>見解<rt>けんかい</rt></ruby>を<ruby>示<rt>しめ</rt></ruby>すことができる」（Oravec,2002）。",
        "善用博客能提升学生的分析与批判能力：积极接触网络资料能帮助他们在他人论述的语境中确立立场，并针对具体议题表达独立见解（Oravec, 2002）。"
    ),
    "fleurs_1964": (
        "<ruby>現存<rt>げんそん</rt></ruby>することが<ruby>知<rt>し</rt></ruby>られている25<ruby>枚<rt>まい</rt></ruby>のダンラップ・ブロードサイドは、<ruby>現存<rt>げんそん</rt></ruby>する<ruby>当該文献<rt>とうがいぶんけん</rt></ruby>の<ruby>最古<rt>さいこ</rt></ruby>の<ruby>写<rt>うつ</rt></ruby>しです。<ruby>手書<rt>てが</rt></ruby>きによる<ruby>原本<rt>げんぽん</rt></ruby>は<ruby>現存<rt>げんそん</rt></ruby>していません。",
        "已知存世的 25 份“邓拉普单页印刷版”是《独立宣言》现存最古老的文本副本，最初的手写原稿已不复存在。"
    ),
    "fleurs_1637": (
        "1789<ruby>年<rt>ねん</rt></ruby>10<ruby>月<rt>がつ</rt></ruby>6<ruby>日<rt>にち</rt></ruby>、<ruby>恐怖<rt>きょうふ</rt></ruby>におびえた<ruby>国王<rt>こくおう</rt></ruby>ルイ16<ruby>世<rt>せい</rt></ruby>、<ruby>王妃<rt>おうひ</rt></ruby>マリー・アントワネットと2<ruby>人<rt>にん</rt></ruby>の<ruby>幼<rt>おさな</rt></ruby>い<ruby>子供<rt>こども</rt></ruby>たち（11<ruby>歳<rt>さい</rt></ruby>のマリー・テレーズと4<ruby>歳<rt>さい</rt></ruby>のルイ＝シャルル）、そして<ruby>国王<rt>こくおう</rt></ruby>の<ruby>妹<rt>いもうと</rt></ruby>であるエリザベス<ruby>王女<rt>おうじょ</rt></ruby>は、<ruby>暴徒<rt>ぼうと</rt></ruby>と<ruby>化<rt>か</rt></ruby>した<ruby>市場<rt>いちば</rt></ruby>の<ruby>女性<rt>じょせい</rt></ruby>たちによってヴェルサイユ<ruby>宮殿<rt>きゅうでん</rt></ruby>からパリへと<ruby>強制的<rt>きょうせいてき</rt></ruby>に<ruby>戻<rt>もど</rt></ruby>されました。",
        "1789年10月6日，惊恐不安的路易十六国王、玛丽·安托瓦内特王后及两名年幼子女与国王之妹伊丽莎白公主，被冲进凡尔赛宫的巴黎市场妇女强行押回巴黎。"
    ),
    "fleurs_1524": (
        "メートル<ruby>法<rt>ほう</rt></ruby>の<ruby>採用<rt>さいよう</rt></ruby>、<ruby>絶対主義<rt>ぜったいしゅぎ</rt></ruby>から<ruby>共和主義<rt>きょうわしゅぎ</rt></ruby>への<ruby>移行<rt>いこう</rt></ruby>、<ruby>愛国心<rt>あいこくしん</rt></ruby>、そして<ruby>国<rt>くに</rt></ruby>は<ruby>単独<rt>たんどく</rt></ruby><ruby>支配者<rt>しはいしゃ</rt></ruby>ではなく<ruby>国民<rt>こくみん</rt></ruby>のものであるという<ruby>信念<rt>しんねん</rt></ruby>など、<ruby>多<rt>おお</rt></ruby>くの<ruby>社会的<rt>しゃかいてき</rt></ruby><ruby>政治的<rt>せいじてき</rt></ruby><ruby>影響<rt>えいきょう</rt></ruby>がありました。",
        "法国大革命带来了深远的社会政治影响，包括推行公制、从君主专制转向共和制、激发爱国热情，以及确立“国家属于全体国民而非独裁者”的理念。"
    ),
    "fleurs_1939": (
        "<ruby>革命後<rt>かくめいご</rt></ruby>は<ruby>職業<rt>しょくぎょう</rt></ruby>も<ruby>公募制<rt>こうぼせい</rt></ruby>になって<ruby>男性<rt>だんせい</rt></ruby><ruby>全員<rt>ぜんいん</rt></ruby>に<ruby>応募資格<rt>おうぼしかく</rt></ruby>があり、<ruby>最<rt>もっと</rt></ruby>も<ruby>意欲<rt>いよく</rt></ruby>があって<ruby>勝<rt>か</rt></ruby>ち<ruby>抜<rt>ぬ</rt></ruby>いた<ruby>者<rt>もの</rt></ruby>が<ruby>職<rt>しょく</rt></ruby>に<ruby>就<rt>つ</rt></ruby>けるようになりました。",
        "革命后许多公职改为公开招考，所有男性公民皆有资格竞争，最有进取心并脱颖而出者得以任职。"
    ),
    "fleurs_1809": (
        "<ruby>枕木<rt>まくらぎ</rt></ruby>は、<ruby>線路<rt>せんろ</rt></ruby>を<ruby>所定<rt>しょてい</rt></ruby>の<ruby>位置<rt>いち</rt></ruby>に<ruby>固定<rt>こてい</rt></ruby>するためにかなり<ruby>早<rt>はや</rt></ruby>い<ruby>段階<rt>だんかい</rt></ruby>で<ruby>導入<rt>どうにゅう</rt></ruby>されました。やがて、<ruby>上部<rt>じょうぶ</rt></ruby>に<ruby>鉄製<rt>てっせい</rt></ruby>の<ruby>先端部<rt>せんたんぶ</rt></ruby>を<ruby>設<rt>もう</rt></ruby>けると<ruby>効率<rt>こうりつ</rt></ruby>がよいことが<ruby>徐々<rt>じょじょ</rt></ruby>にわかってきました。",
        "为了将轨道牢牢固定在原位，枕木很早就被引入使用。随后人们逐渐发现，在轨道顶部加装铁条能大幅提高运输效率。"
    ),
    "fleurs_1780": (
        "クンダリーニヨガは、ヨガのポーズ、<ruby>呼吸<rt>こきゅう</rt></ruby>、マントラ、ムードラなどを<ruby>組<rt>く</rt></ruby>み<ruby>合<rt>あ</rt></ruby>わせてクンダリーニ（<ruby>自己<rt>じこ</rt></ruby>の<ruby>魂<rt>たましい</rt></ruby>）の<ruby>覚醒<rt>かくせい</rt></ruby>を<ruby>目指<rt>めざ</rt></ruby>すものです。",
        "昆达里尼瑜伽结合体式、呼吸法、真言与手印，旨在唤醒内在的精神能量（昆达里尼）。"
    ),
    "fleurs_1863": (
        "チベット<ruby>瞑想<rt>めいそう</rt></ruby>の<ruby>中心<rt>ちゅうしん</rt></ruby>は<ruby>神性<rt>しんせい</rt></ruby>ヨガです。さまざまな<ruby>神々<rt>かみがみ</rt></ruby>を<ruby>視覚化<rt>しかくか</rt></ruby>することで、エネルギーチャネルが<ruby>浄化<rt>じょうか</rt></ruby>され、チャクラが<ruby>活性化<rt>かっせいか</rt></ruby>され、<ruby>悟<rt>さと</rt></ruby>りの<ruby>意識<rt>いしき</rt></ruby>が<ruby>生<rt>う</rt></ruby>まれます。",
        "藏传冥想的核心是本尊观想瑜伽：通过观想诸佛圣像，净化内在脉轮能量，从而生起觉悟的意识。"
    ),
    "fleurs_1807": (
        "バチカン<ruby>市国<rt>しこく</rt></ruby>で<ruby>働<rt>はたら</rt></ruby>く<ruby>人々<rt>ひとびと</rt></ruby>のほとんどが<ruby>日常的<rt>にちじょうてき</rt></ruby>に<ruby>使用<rt>しよう</rt></ruby>する<ruby>言語<rt>げんご</rt></ruby>はイタリア<ruby>語<rt>ご</rt></ruby>であり、<ruby>宗教的<rt>しゅうきょうてき</rt></ruby>な<ruby>儀式<rt>ぎしき</rt></ruby>ではラテン<ruby>語<rt>ご</rt></ruby>がよく<ruby>使用<rt>しよう</rt></ruby>されています。",
        "在梵蒂冈城国工作的人日常大多使用意大利语，而在正式宗教仪式中则常使用拉丁语。"
    ),
}

# Fix 1 small reading typo check: 社会科見学 is しゃかいかけんがく (not しゃかいかがくけんがく)
NEW_TRANSLATIONS["fleurs_1522"] = (
    "<ruby>技術<rt>ぎじゅつ</rt></ruby>は、<ruby>仮想<rt>かそう</rt></ruby><ruby>社会科見学<rt>しゃかいかけんがく</rt></ruby>による<ruby>学習方法<rt>がくしゅうほうほう</rt></ruby>を<ruby>提供<rt>ていきょう</rt></ruby>します。<ruby>生徒<rt>せいと</rt></ruby>たちは、<ruby>教室<rt>きょうしつ</rt></ruby>に<ruby>居<rt>い</rt></ruby>ながらにして、<ruby>博物館<rt>はくぶつかん</rt></ruby>の<ruby>工芸品<rt>こうげいひん</rt></ruby>を<ruby>見<rt>み</rt></ruby>たり、<ruby>水族館<rt>すいぞくかん</rt></ruby>を<ruby>訪<rt>おとず</rt></ruby>れたり、<ruby>美<rt>うつく</rt></ruby>しい<ruby>芸術<rt>げいじゅつ</rt></ruby>を<ruby>鑑賞<rt>かんしょう</rt></ruby>したりできます。",
    "现代科技带来了“虚拟社会实践”的新学习方式。学生们足不出教室，就能参观博物馆藏品、游览水族馆并欣赏精美艺术。"
)

JVNV_META = [
    {
        "id": "n5_03_scene_food_dinner", "level": "N5", "category": "生活场景口语",
        "tags": ["美食晚餐", "做饭点评", "声优原声"],
        "titleJa": "おいしい食事と晩ごはんの時間",
        "titleTranslated": "N5 场景：美食与晚餐时光",
        "summary": "围绕晚餐聚餐、手工披萨、牛排大餐与解锁新菜谱的 6 句真人声优口语，连贯练透美食评价表达。",
        "clips": ["happy_regular_05", "happy_regular_14", "happy_regular_45", "happy_regular_72", "happy_regular_74", "happy_free_09"],
        "vocab": [
            {"word": "手頃", "reading": "てごろ", "meaning": "实惠、适中", "level": "N4"},
            {"word": "手作り", "reading": "てづくり", "meaning": "手工制作", "level": "N5"},
            {"word": "満足", "reading": "まんぞく", "meaning": "满足", "level": "N4"},
            {"word": "晩御飯", "reading": "ばんごはん", "meaning": "晚饭", "level": "N5"},
            {"word": "贅沢", "reading": "ぜいたく", "meaning": "奢侈、豪华享受", "level": "N3"},
        ],
    },
    {
        "id": "n5_04_scene_home_walk", "level": "N5", "category": "生活场景口语",
        "tags": ["居家整理", "天气散步", "声优原声"],
        "titleJa": "部屋の片付けから夕方の散歩まで",
        "titleTranslated": "N5 场景：居家整理与好天气散步",
        "summary": "从催促收拾房间、整理完神清气爽，到傍晚凉风散步看夕阳、夜晚盖暖毛毯，串联完整一天的日常口语。",
        "clips": ["anger_regular_19", "anger_regular_28", "happy_regular_68", "happy_regular_48", "happy_regular_47", "happy_regular_86"],
        "vocab": [
            {"word": "片付ける", "reading": "かたづける", "meaning": "整理、收拾", "level": "N4"},
            {"word": "すっきり", "reading": "すっきり", "meaning": "清爽、痛快", "level": "N4"},
            {"word": "散歩", "reading": "さんぽ", "meaning": "散步", "level": "N5"},
            {"word": "夕陽", "reading": "ゆうひ", "meaning": "夕阳", "level": "N4"},
            {"word": "毛布", "reading": "もうふ", "meaning": "毛毯", "level": "N4"},
        ],
    },
    {
        "id": "n5_05_scene_outdoor_beach", "level": "N5", "category": "生活场景口语",
        "tags": ["登山徒步", "海边度假", "声优原声"],
        "titleJa": "週末のハイキングと海辺の休日",
        "titleTranslated": "N5 场景：周末户外登山与海边",
        "summary": "从出发前期待周末旅行，到登山顶看绝景、海边初体验冲浪、海泳吹风与烧烤，尽情感受轻快声优语调。",
        "clips": ["happy_regular_50", "happy_regular_01", "happy_regular_55", "happy_regular_06", "happy_regular_09", "happy_free_06"],
        "vocab": [
            {"word": "週末", "reading": "しゅうまつ", "meaning": "周末", "level": "N5"},
            {"word": "山頂", "reading": "さんちょう", "meaning": "山顶", "level": "N3"},
            {"word": "景色", "reading": "けしき", "meaning": "风景", "level": "N4"},
            {"word": "体験", "reading": "たいけん", "meaning": "体验", "level": "N4"},
            {"word": "涼しい", "reading": "すずしい", "meaning": "凉爽的", "level": "N5"},
        ],
    },
    {
        "id": "n5_06_scene_vacation_concert", "level": "N5", "category": "生活场景口语",
        "tags": ["休假旅行", "演唱会", "声优原声"],
        "titleJa": "有休リゾートと大好きなコンサート",
        "titleTranslated": "N5 场景：假期度假与演唱会追星",
        "summary": "请年假去夏威夷度假、泳池放松、发现宝藏露营地，再到演唱会抢票、沉浸现场与偶像合影的假日体验。",
        "clips": ["happy_regular_82", "happy_regular_15", "surprise_regular_64", "surprise_regular_15", "happy_regular_84", "happy_regular_37"],
        "vocab": [
            {"word": "有休", "reading": "ゆうきゅう", "meaning": "带薪年假", "level": "N3"},
            {"word": "心地よい", "reading": "ここちよい", "meaning": "舒适惬意的", "level": "N3"},
            {"word": "売り切れる", "reading": "うりきれる", "meaning": "售罄、卖完", "level": "N4"},
            {"word": "才能", "reading": "さいのう", "meaning": "才能、天赋", "level": "N3"},
            {"word": "有名人", "reading": "ゆうめいじん", "meaning": "名人", "level": "N4"},
        ],
    },
    {
        "id": "n4_01_scene_shopping_bonus", "level": "N4", "category": "生活场景口语",
        "tags": ["购物捡漏", "工资奖金", "声优原声"],
        "titleJa": "ボーナスとお得なショッピング",
        "titleTranslated": "N4 场景：发奖金、购物捡漏与理财",
        "summary": "发奖金、工资超预期、超市意外返现、600日元捡漏好书、买新手机到信用卡里程兑换的消费小确幸。",
        "clips": ["happy_regular_83", "happy_free_05", "happy_regular_29", "surprise_regular_22", "happy_regular_12", "surprise_regular_90"],
        "vocab": [
            {"word": "給料", "reading": "きゅうりょう", "meaning": "工资、薪水", "level": "N4"},
            {"word": "予想外", "reading": "よそうがい", "meaning": "意料之外", "level": "N3"},
            {"word": "お年玉", "reading": "おとしだま", "meaning": "压岁钱", "level": "N4"},
            {"word": "貯まる", "reading": "たまる", "meaning": "积攒、存下", "level": "N4"},
            {"word": "換金", "reading": "かんきん", "meaning": "兑换现金", "level": "N2"},
        ],
    },
    {
        "id": "n4_02_scene_shopping_trouble", "level": "N4", "category": "生活场景口语",
        "tags": ["消费踩雷", "退货维权", "声优原声"],
        "titleJa": "無駄遣い注意と買い物トラブル",
        "titleTranslated": "N4 场景：购物踩雷与消费吐槽",
        "summary": "从劝告少乱花钱、质疑黑心商家、怒怼假冒伪劣商品要求退钱，到感慨物价上涨的真实消费维权语气。",
        "clips": ["anger_regular_34", "anger_regular_35", "anger_regular_51", "disgust_regular_59", "fear_regular_48"],
        "vocab": [
            {"word": "無駄遣い", "reading": "むだづかい", "meaning": "乱花钱、浪费", "level": "N3"},
            {"word": "商売", "reading": "しょうばい", "meaning": "生意、买卖", "level": "N3"},
            {"word": "商品", "reading": "しょうひん", "meaning": "商品", "level": "N4"},
            {"word": "偽者", "reading": "にせもの", "meaning": "假货、冒牌货", "level": "N3"},
            {"word": "物価", "reading": "ぶっか", "meaning": "物价", "level": "N3"},
        ],
    },
    {
        "id": "n4_03_scene_sports_win", "level": "N4", "category": "生活场景口语",
        "tags": ["运动健身", "球赛逆转", "声优原声"],
        "titleJa": "トレーニングと劇的な逆転勝利",
        "titleTranslated": "N4 场景：运动健身与球赛逆转（热血篇）",
        "summary": "从开始慢跑和力量训练、马拉松夺冠，到球场先拔头筹、换投手逆转、决赛绝杀欢呼的热血体育时刻。",
        "clips": ["happy_regular_71", "happy_regular_89", "happy_regular_79", "happy_regular_78", "happy_regular_36", "happy_regular_07"],
        "vocab": [
            {"word": "活力", "reading": "かつりょく", "meaning": "活力", "level": "N2"},
            {"word": "筋肉痛", "reading": "きんにくつう", "meaning": "肌肉酸痛", "level": "N3"},
            {"word": "全力", "reading": "ぜんりょく", "meaning": "全力", "level": "N3"},
            {"word": "逆転勝利", "reading": "ぎゃくてんしょうり", "meaning": "逆转取胜", "level": "N3"},
            {"word": "決勝", "reading": "けっしょう", "meaning": "决赛", "level": "N3"},
        ],
    },
    {
        "id": "n4_04_scene_sports_loss", "level": "N4", "category": "生活场景口语",
        "tags": ["比赛遗憾", "社团青春", "声优原声"],
        "titleJa": "悔しい敗戦と部活動の思い出",
        "titleTranslated": "N4 场景：比赛失利与社团青春（低谷篇）",
        "summary": "马拉松中途放弃、被逆转失利、惨败不甘、自责拖后腿到决心加练，以及面对社团废部的青春不舍。",
        "clips": ["sad_regular_25", "sad_regular_02", "sad_regular_17", "sad_regular_39", "sad_regular_53", "sad_free_03"],
        "vocab": [
            {"word": "体力不足", "reading": "たいりょくぶそく", "meaning": "体力不足", "level": "N3"},
            {"word": "悔しい", "reading": "くやしい", "meaning": "不甘心、懊悔", "level": "N3"},
            {"word": "足を引っ張る", "reading": "あしをひっぱる", "meaning": "拖后腿", "level": "N2"},
            {"word": "落胆", "reading": "らくたん", "meaning": "沮丧、失望", "level": "N2"},
            {"word": "部活動", "reading": "ぶかつどう", "meaning": "社团活动", "level": "N4"},
        ],
    },
    {
        "id": "n4_05_scene_study_exam", "level": "N4", "category": "生活场景口语",
        "tags": ["校园学习", "备考合格", "声优原声"],
        "titleJa": "受験勉強と合格通知の瞬間",
        "titleTranslated": "N4 场景：校园备考、考证与升学",
        "summary": "埋头学习一整天的充实感、测验进步、英语资格合格、收到大学录取通知书的狂喜，以及考砸后的焦虑心声。",
        "clips": ["happy_regular_81", "happy_regular_87", "happy_regular_21", "happy_regular_16", "happy_regular_34", "sad_regular_42"],
        "vocab": [
            {"word": "充実感", "reading": "じゅうじつかん", "meaning": "充实感", "level": "N3"},
            {"word": "学力", "reading": "がくりょく", "meaning": "学业水平", "level": "N3"},
            {"word": "資格試験", "reading": "しかくしけん", "meaning": "资格考试", "level": "N3"},
            {"word": "合格通知", "reading": "ごうかくつうち", "meaning": "录取通知书", "level": "N3"},
            {"word": "報われる", "reading": "むくわれる", "meaning": "得到回报", "level": "N2"},
        ],
    },
    {
        "id": "n4_06_scene_romance_friends", "level": "N4", "category": "生活场景口语",
        "tags": ["恋爱约会", "好友重逢", "声优原声"],
        "titleJa": "ロマンティックなデートと友人との再会",
        "titleTranslated": "N4 场景：约会浪漫与老友温情",
        "summary": "挑到完美生日礼物、浪漫夜景牵手约会、被温柔微笑治愈，以及和久违老友畅聊、感谢帮忙并相约下周再聚。",
        "clips": ["happy_regular_30", "happy_regular_27", "happy_regular_25", "happy_regular_08", "happy_regular_17", "happy_regular_35"],
        "vocab": [
            {"word": "ぴったり", "reading": "ぴったり", "meaning": "正合适、恰如其分", "level": "N4"},
            {"word": "夜景", "reading": "やけい", "meaning": "夜景", "level": "N3"},
            {"word": "ほほ笑み", "reading": "ほほえみ", "meaning": "微笑", "level": "N3"},
            {"word": "盛り上がる", "reading": "もりあがる", "meaning": "气氛热烈、聊得起劲", "level": "N3"},
            {"word": "感謝", "reading": "かんしゃ", "meaning": "感谢", "level": "N4"},
        ],
    },
    {
        "id": "n3_01_scene_relationship_rift", "level": "N3", "category": "生活场景口语",
        "tags": ["情感摩擦", "分手挽留", "声优原声"],
        "titleJa": "すれ違い・別れと後悔の気持ち",
        "titleTranslated": "N3 场景：恋爱分手与情感摩擦",
        "summary": "从争吵不断、决定分居、临别伤感，到失恋不甘、分手后的留恋与后悔当初口不择言，体味真实情感语气。",
        "clips": ["anger_regular_43", "sad_regular_37", "sad_regular_20", "sad_regular_19", "sad_regular_63", "sad_regular_60"],
        "vocab": [
            {"word": "夫婦喧嘩", "reading": "ふうふげんか", "meaning": "夫妻吵架", "level": "N3"},
            {"word": "別居", "reading": "べっきょ", "meaning": "分居", "level": "N2"},
            {"word": "切ない", "reading": "せつない", "meaning": "苦闷、伤感", "level": "N3"},
            {"word": "未練", "reading": "みれん", "meaning": "留恋、恋恋不舍", "level": "N2"},
            {"word": "後悔", "reading": "こうかい", "meaning": "后悔", "level": "N3"},
        ],
    },
    {
        "id": "n3_02_scene_work_onboarding", "level": "N3", "category": "生活场景口语",
        "tags": ["新入职", "职场高光", "声优原声"],
        "titleJa": "新しい職場となじんだ仲間・昇進の喜び",
        "titleTranslated": "N3 场景：新入职与职场高光时刻",
        "summary": "入职第一天虽紧张但很快融入友善团队，遇到诚实同事，到 PPT 演讲获赞、成功升职、项目收官收获成就感。",
        "clips": ["happy_regular_77", "happy_regular_44", "happy_regular_62", "happy_regular_46", "surprise_regular_04", "happy_regular_42"],
        "vocab": [
            {"word": "なじむ", "reading": "なじむ", "meaning": "融入、适应", "level": "N3"},
            {"word": "同僚", "reading": "どうりょう", "meaning": "同事", "level": "N3"},
            {"word": "誠実", "reading": "せいじつ", "meaning": "诚实、真诚", "level": "N2"},
            {"word": "昇進", "reading": "しょうしん", "meaning": "升职、晋升", "level": "N2"},
            {"word": "やりがい", "reading": "やりがい", "meaning": "干劲、成就感", "level": "N3"},
        ],
    },
    {
        "id": "n3_03_scene_work_stress", "level": "N3", "category": "生活场景口语",
        "tags": ["职场加班", "上下级沟通", "声优原声"],
        "titleJa": "遅刻・残業・上司とのすれ違いとミス",
        "titleTranslated": "N3 场景：职场高压、加班与失误崩盘",
        "summary": "从早上睡过头迟到、天天加班难陪家人、面对专横上司不敢发声、提案被驳回，到误删关键数据的职场高压写照。",
        "clips": ["sad_regular_43", "sad_regular_06", "sad_regular_18", "disgust_regular_10", "anger_regular_59", "sad_regular_49"],
        "vocab": [
            {"word": "寝坊", "reading": "ねぼう", "meaning": "睡过头", "level": "N4"},
            {"word": "残業", "reading": "ざんぎょう", "meaning": "加班", "level": "N3"},
            {"word": "逆らう", "reading": "さからう", "meaning": "违抗、顶撞", "level": "N2"},
            {"word": "却下", "reading": "きゃっか", "meaning": "驳回、否决", "level": "N1"},
            {"word": "修復", "reading": "しゅうふく", "meaning": "修复、恢复", "level": "N2"},
        ],
    },
    {
        "id": "n3_04_scene_business_growth", "level": "N3", "category": "生活场景口语",
        "tags": ["商务业绩", "团队合作", "声优原声"],
        "titleJa": "新製品のヒットとチームの躍進",
        "titleTranslated": "N3 场景：团队业绩与公司成长",
        "summary": "新产品走红、月销售额环比大涨 20%、营收翻倍启动新项目、凭借出色领导力获客户致谢并迈向全球市场。",
        "clips": ["happy_regular_04", "happy_regular_67", "happy_regular_59", "happy_regular_80", "happy_regular_40", "happy_regular_31"],
        "vocab": [
            {"word": "知名度", "reading": "ちめいど", "meaning": "知名度", "level": "N2"},
            {"word": "前月比", "reading": "ぜんげつひ", "meaning": "环比上月", "level": "N2"},
            {"word": "倍増", "reading": "ばいぞう", "meaning": "翻倍增长", "level": "N2"},
            {"word": "顧客", "reading": "こきゃく", "meaning": "客户、顾客", "level": "N2"},
            {"word": "世界進出", "reading": "せかいしんしゅつ", "meaning": "进军国际市场", "level": "N2"},
        ],
    },
    {
        "id": "n2_01_scene_health_recovery", "level": "N2", "category": "生活场景口语",
        "tags": ["健康体检", "就医康复", "声优原声"],
        "titleJa": "健康不安・通院治療から快復まで",
        "titleTranslated": "N2 场景：身体健康、就医与康复",
        "summary": "从缺乏运动查出高血脂、担心细菌感染赶紧就医、术后住院熬过低谷，到药效显现疼痛缓解、家人彻底康复。",
        "clips": ["sad_regular_50", "fear_regular_10", "fear_regular_23", "sad_regular_54", "happy_regular_85", "happy_regular_20"],
        "vocab": [
            {"word": "食生活", "reading": "しょくせいかつ", "meaning": "饮食生活", "level": "N3"},
            {"word": "感染", "reading": "かんせん", "meaning": "感染", "level": "N2"},
            {"word": "合併症", "reading": "がっぺいしょう", "meaning": "并发症", "level": "N1"},
            {"word": "和らぐ", "reading": "やわらぐ", "meaning": "缓和、减轻", "level": "N2"},
            {"word": "治癒", "reading": "ちゆ", "meaning": "痊愈、治愈", "level": "N1"},
        ],
    },
    {
        "id": "n2_02_scene_disaster_safety", "level": "N2", "category": "生活场景口语",
        "tags": ["地震避难", "日本防灾", "声优原声"],
        "titleJa": "地震・豪雨・火災の緊急避難フレーズ",
        "titleTranslated": "N2 场景：日本防灾避险与极端天气",
        "summary": "旅日与在日生活必备防灾应急句：地震疏散、震后危楼警示、暴雨洪水避难、龙卷风、暴风雨与火灾逃生。",
        "clips": ["fear_regular_03", "fear_regular_34", "fear_regular_25", "fear_regular_21", "fear_regular_76", "fear_free_06"],
        "vocab": [
            {"word": "避難", "reading": "ひなん", "meaning": "避难、疏散", "level": "N3"},
            {"word": "不安定", "reading": "ふあんてい", "meaning": "不稳定", "level": "N3"},
            {"word": "大洪水", "reading": "だいこうずい", "meaning": "大洪水", "level": "N2"},
            {"word": "竜巻", "reading": "たつまき", "meaning": "龙卷风", "level": "N2"},
            {"word": "嵐", "reading": "あらし", "meaning": "暴风雨", "level": "N3"},
        ],
    },
    {
        "id": "n2_03_scene_entertainment_tech", "level": "N2", "category": "生活场景口语",
        "tags": ["影视动漫", "游戏科技", "声优原声"],
        "titleJa": "新作映画・アニメ・ゲームと最新アプリ",
        "titleTranslated": "N2 场景：影视、游戏与科技新品聊不停",
        "summary": "聊新片豪华阵容与名家配乐、惊叹动画声优阵容、讨论游戏攻略，以及夸赞 App 极速更新与一键生成图表。",
        "clips": ["happy_free_04", "surprise_regular_60", "surprise_regular_70", "surprise_regular_51", "surprise_regular_20", "surprise_regular_39"],
        "vocab": [
            {"word": "豪華", "reading": "ごうか", "meaning": "豪华的", "level": "N2"},
            {"word": "作曲家", "reading": "さっきょくか", "meaning": "作曲家", "level": "N3"},
            {"word": "声優", "reading": "せいゆう", "meaning": "配音演员、声优", "level": "N3"},
            {"word": "攻略法", "reading": "こうりゃくほう", "meaning": "攻略方法", "level": "N2"},
            {"word": "生成", "reading": "せいせい", "meaning": "生成", "level": "N2"},
        ],
    },
    {
        "id": "n2_04_scene_neighbors_manners", "level": "N2", "category": "生活场景口语",
        "tags": ["邻里噪音", "公共礼仪", "声优原声"],
        "titleJa": "騒音トラブル・人ごみと公共マナー",
        "titleTranslated": "N2 场景：邻里生活与公共礼仪吐槽",
        "summary": "邻居深夜开吵闹派对影响睡眠、音乐太吵难集中、拥挤人群寸步难行，以及维护公共礼仪与个人隐私边界。",
        "clips": ["disgust_free_07", "disgust_regular_57", "disgust_regular_26", "disgust_regular_58", "anger_regular_46", "anger_regular_40"],
        "vocab": [
            {"word": "隣人", "reading": "りんじん", "meaning": "邻居", "level": "N2"},
            {"word": "妨げる", "reading": "さまたげる", "meaning": "妨碍、阻碍", "level": "N2"},
            {"word": "息苦しい", "reading": "いきぐるしい", "meaning": "憋闷、透不过气", "level": "N2"},
            {"word": "マナー", "reading": "まなー", "meaning": "礼仪、规矩", "level": "N3"},
            {"word": "侵害", "reading": "しんがい", "meaning": "侵害、侵犯", "level": "N1"},
        ],
    },
]

FLEURS_META = [
    {
        "id": "n3_05_fleurs_kruger_safari", "level": "N3", "category": "连贯游记短篇",
        "tags": ["南非游猎", "国家公园", "同源连贯"],
        "titleJa": "南アフリカ・クルーガー国立公園サファリ案内",
        "titleTranslated": "N3 游记：南非克鲁格国家公园游猎指南",
        "summary": "8 句同源非洲游记：从非洲游猎的定义、近距离观赏大象长颈鹿，到克鲁格公园地理、14 个生态圈与 Wild Card 通票攻略。",
        "clips": [1638, 1992, 1594, 1617, 1643, 1707, 1676, 1668],
        "vocab": [
            {"word": "観光名所", "reading": "かんこうめいしょ", "meaning": "旅游胜地", "level": "N3"},
            {"word": "野生動物", "reading": "やせいどうぶつ", "meaning": "野生动物", "level": "N3"},
            {"word": "観察", "reading": "かんさつ", "meaning": "观察", "level": "N3"},
            {"word": "国境", "reading": "こっきょう", "meaning": "国境、边界", "level": "N3"},
            {"word": "入園料", "reading": "にゅうえんりょう", "meaning": "入园门票费", "level": "N3"},
        ],
    },
    {
        "id": "n3_06_fleurs_giza_pyramids", "level": "N3", "category": "连贯游记短篇",
        "tags": ["埃及金字塔", "世界奇迹", "同源连贯"],
        "titleJa": "ギザの大ピラミッドと夜の音と光のショー",
        "titleTranslated": "N3 游记：埃及吉萨金字塔与夜间声光秀",
        "summary": "6 句同源埃及游记：走近世界七大奇迹中唯一现存的吉萨大金字塔，体验夜幕下如绘本般梦幻的声光秀。",
        "clips": [1824, 1838, 1740, 1537, 1870, 1934],
        "vocab": [
            {"word": "遺跡", "reading": "いせき", "meaning": "遗迹", "level": "N2"},
            {"word": "現存", "reading": "げんそん", "meaning": "现存", "level": "N1"},
            {"word": "催し", "reading": "もよおし", "meaning": "活动、演出", "level": "N2"},
            {"word": "沈黙", "reading": "ちんもく", "meaning": "沉默、寂静", "level": "N2"},
            {"word": "織りなす", "reading": "おりなす", "meaning": "交织而成", "level": "N1"},
        ],
    },
    {
        "id": "n3_11_fleurs_hongkong_harbour", "level": "N3", "category": "连贯游记短篇",
        "tags": ["香港观光", "维多利亚港", "同源连贯"],
        "titleJa": "香港島とビクトリア・ハーバーの絶景",
        "titleTranslated": "N3 游记：香港岛与维多利亚港观光",
        "summary": "4 句同源香港旅行短篇：探访香港岛的历史印记，远眺维多利亚港璀璨摩天楼天际线与九龙海滨全景。",
        "clips": [1742, 1892, 1801, 2003],
        "vocab": [
            {"word": "領土", "reading": "りょうど", "meaning": "领土", "level": "N2"},
            {"word": "目玉", "reading": "めだま", "meaning": "最大亮点、招牌", "level": "N2"},
            {"word": "地平線", "reading": "ちへいせん", "meaning": "地平线", "level": "N2"},
            {"word": "立ち並ぶ", "reading": "たちならぶ", "meaning": "林立、并排矗立", "level": "N2"},
        ],
    },
    {
        "id": "n3_12_fleurs_auckland_beaches", "level": "N3", "category": "连贯游记短篇",
        "tags": ["新西兰海滩", "游泳安全", "同源连贯"],
        "titleJa": "オークランドのビーチと離岸流の注意点",
        "titleTranslated": "N3 游记：新西兰奥克兰海滩与离岸流安全",
        "summary": "5 句同源新西兰海滨指南：介绍奥克兰家庭沙滩与树荫遮阳，同时科普什么是离岸流及脱险游回方法。",
        "clips": [1646, 1944, 1965, 1851, 1560],
        "vocab": [
            {"word": "恵まれる", "reading": "めぐまれる", "meaning": "得天独厚、享有", "level": "N3"},
            {"word": "砂浜", "reading": "すなはま", "meaning": "沙滩", "level": "N3"},
            {"word": "日除け", "reading": "ひよけ", "meaning": "遮阳", "level": "N2"},
            {"word": "離岸流", "reading": "りがんりゅう", "meaning": "离岸流、裂流", "level": "N1"},
            {"word": "抜け出る", "reading": "ぬけでる", "meaning": "摆脱、脱身", "level": "N2"},
        ],
    },
    {
        "id": "n3_13_fleurs_cooking_chemistry", "level": "N3", "category": "连贯生活科普",
        "tags": ["烘焙烹饪", "厨房化学", "同源连贯"],
        "titleJa": "生地づくり・カレーと紫キャベツの科学",
        "titleTranslated": "N3 科普：厨房烘焙、咖喱分类与化学 pH 实验",
        "summary": "7 句生活美食与厨房科学：揉面团控温防焦技巧、干湿咖喱分类，以及用紫甘蓝汁测试溶液酸碱度的趣味实验。",
        "clips": [1664, 1803, 1672, 1545, 1894, 1728, 1792],
        "vocab": [
            {"word": "生地", "reading": "きじ", "meaning": "面团；布料", "level": "N3"},
            {"word": "焦げ付き", "reading": "こげつき", "meaning": "烧焦、粘锅", "level": "N2"},
            {"word": "煮込む", "reading": "にこむ", "meaning": "慢炖、熬煮", "level": "N3"},
            {"word": "反応", "reading": "はんのう", "meaning": "反应", "level": "N3"},
            {"word": "絞り汁", "reading": "しぼりじる", "meaning": "榨出的汁液", "level": "N2"},
        ],
    },
    {
        "id": "n3_14_fleurs_winter_driving", "level": "N3", "category": "连贯生活指南",
        "tags": ["安全驾驶", "冬季雪路", "同源连贯"],
        "titleJa": "雪道と田舎道での安全運転ガイド",
        "titleTranslated": "N3 指南：冬季冰雪与乡村山路安全驾驶",
        "summary": "5 句实用自驾安全指南：冰雪路面防滑常识、高纬度山口行车准备，以及乡村陡坡窄道急弯的驾驶警示。",
        "clips": [1640, 1952, 1921, 1793, 1959],
        "vocab": [
            {"word": "摩擦", "reading": "まさつ", "meaning": "摩擦", "level": "N2"},
            {"word": "氷点下", "reading": "ひょうてんか", "meaning": "零下温度", "level": "N2"},
            {"word": "急勾配", "reading": "きゅうこうばい", "meaning": "陡坡", "level": "N1"},
            {"word": "車線", "reading": "しゃせん", "meaning": "车道", "level": "N2"},
            {"word": "標識", "reading": "ひょうしき", "meaning": "交通标志", "level": "N2"},
        ],
    },
    {
        "id": "n2_05_fleurs_barcelona_mediterranean", "level": "N2", "category": "连贯游记短篇",
        "tags": ["巴塞罗那", "地中海美食", "同源连贯"],
        "titleJa": "バルセロナの言語事情と地中海料理",
        "titleTranslated": "N2 游记：巴塞罗那双语城市与地中海美食",
        "summary": "5 句同源西班牙游记：了解加泰罗尼亚语与西班牙语的双语招牌、地铁多语应急播报，以及马略卡岛橄榄油面包美食。",
        "clips": [1813, 1619, 1715, 1602, 1695],
        "vocab": [
            {"word": "公用語", "reading": "こうようご", "meaning": "官方语言", "level": "N2"},
            {"word": "遅延", "reading": "ちえん", "meaning": "延误、晚点", "level": "N2"},
            {"word": "食材", "reading": "しょくざい", "meaning": "食材", "level": "N3"},
            {"word": "調味料", "reading": "ちょうみりょう", "meaning": "调味料", "level": "N3"},
        ],
    },
    {
        "id": "n2_06_fleurs_europe_schengen_cruise", "level": "N2", "category": "连贯游记短篇",
        "tags": ["欧洲签证", "邮轮攻略", "同源连贯"],
        "titleJa": "シェンゲンビザ・欧州クルーズと海外旅行の心得",
        "titleTranslated": "N2 游记：欧洲申根签证、邮轮与文化休克",
        "summary": "6 句同源欧洲出行攻略：申根签证一签通行优势、圣彼得堡免签邮轮与柏林港口距离提醒，以及归国逆文化休克。",
        "clips": [1817, 1911, 1865, 1968, 1592, 1888],
        "vocab": [
            {"word": "加盟国", "reading": "かめいこく", "meaning": "成员国", "level": "N2"},
            {"word": "手間", "reading": "てま", "meaning": "工夫、手续麻烦", "level": "N2"},
            {"word": "免除", "reading": "めんじょ", "meaning": "免除、豁免", "level": "N1"},
            {"word": "辛抱強い", "reading": "しんぼうづよい", "meaning": "有耐心的", "level": "N2"},
            {"word": "長引く", "reading": "ながびく", "meaning": "拖延、持续很久", "level": "N2"},
        ],
    },
    {
        "id": "n2_09_fleurs_nordic_aurora", "level": "N2", "category": "连贯游记短篇",
        "tags": ["北欧旅行", "极夜极光", "同源连贯"],
        "titleJa": "フィンランドの湖水地方と極夜のオーロラ",
        "titleTranslated": "N2 游记：北欧千湖泛舟与极地极光",
        "summary": "5 句同源北欧极地游记：千湖之国芬兰泛舟、冬季极夜 24 小时暗空赏极光，以及冬季破冰渡海船舱避噪贴士。",
        "clips": [1856, 1731, 1526, 1767, 2000],
        "vocab": [
            {"word": "群島", "reading": "ぐんとう", "meaning": "群岛", "level": "N2"},
            {"word": "極夜", "reading": "きょくや", "meaning": "极夜", "level": "N1"},
            {"word": "横断", "reading": "おうだん", "meaning": "横渡、横穿", "level": "N2"},
            {"word": "騒音", "reading": "そうおん", "meaning": "噪音", "level": "N2"},
        ],
    },
    {
        "id": "n2_10_fleurs_travel_money_tips", "level": "N2", "category": "连贯旅行攻略",
        "tags": ["海外换汇", "旅行实用", "同源连贯"],
        "titleJa": "海外の両替・免税とホテルの豆知識",
        "titleTranslated": "N2 攻略：海外换汇、离岛支付与酒店贴士",
        "summary": "5 句实用海外旅行知识：福克兰货币与岛上银行换汇、离岛刷卡限制、高税国免税省钱，以及向酒店借熨斗烘干衣物。",
        "clips": [1979, 1597, 1774, 1829, 1963],
        "vocab": [
            {"word": "通貨", "reading": "つうか", "meaning": "货币", "level": "N2"},
            {"word": "両替", "reading": "りょうがえ", "meaning": "换钱、兑换货币", "level": "N3"},
            {"word": "離島", "reading": "りとう", "meaning": "离岛", "level": "N2"},
            {"word": "節約", "reading": "せつやく", "meaning": "节约、省钱", "level": "N3"},
            {"word": "貸し出す", "reading": "かしだす", "meaning": "借出、出借", "level": "N3"},
        ],
    },
    {
        "id": "n2_11_fleurs_lions_tigers", "level": "N2", "category": "连贯自然科普",
        "tags": ["野生动物", "狮虎习性", "同源连贯"],
        "titleJa": "ライオンの群れと虎の驚くべき運動能力",
        "titleTranslated": "N2 科普：非洲狮群与猛虎的狩猎习性",
        "summary": "5 句同源大型猫科动物纪录片解说：剖析狮群（Pride）的社会结构与协作捕猎，对比老虎的攀爬力量与低沉威慑咆哮。",
        "clips": [1737, 1977, 1855, 1680, 1913],
        "vocab": [
            {"word": "社交的", "reading": "しゃこうてき", "meaning": "群居的、善交际的", "level": "N2"},
            {"word": "血縁", "reading": "けつえん", "meaning": "血缘", "level": "N1"},
            {"word": "獲物", "reading": "えもの", "meaning": "猎物", "level": "N2"},
            {"word": "均整", "reading": "きんせい", "meaning": "匀称、均衡", "level": "N1"},
            {"word": "咆哮", "reading": "ほうこう", "meaning": "咆哮、怒吼", "level": "N1"},
        ],
    },
    {
        "id": "n2_12_fleurs_plants_ecology", "level": "N2", "category": "连贯自然科普",
        "tags": ["植物生态", "环境保护", "同源连贯"],
        "titleJa": "植物の光合成と私たちの暮らし・環境保護",
        "titleTranslated": "N2 科普：植物光合作用与生态保护",
        "summary": "5 句同源自然生态短篇：植物如何通过光合作用供氧吸碳、支撑人类衣食住行，以及保护野生植物与低碳行动倡议。",
        "clips": [1746, 1867, 1942, 1745, 1635],
        "vocab": [
            {"word": "光合成", "reading": "こうごうせい", "meaning": "光合作用", "level": "N2"},
            {"word": "二酸化炭素", "reading": "にさんかたんそ", "meaning": "二氧化碳", "level": "N2"},
            {"word": "標本", "reading": "ひょうほん", "meaning": "标本", "level": "N2"},
            {"word": "誘惑", "reading": "ゆうわく", "meaning": "诱惑", "level": "N2"},
            {"word": "軽減", "reading": "けいげん", "meaning": "减轻、缓解", "level": "N1"},
        ],
    },
    {
        "id": "n2_13_fleurs_severe_weather", "level": "N2", "category": "连贯自然科普",
        "tags": ["极端天气", "气象防灾", "同源连贯"],
        "titleJa": "悪天候の定義と激しい気象現象への備え",
        "titleTranslated": "N2 科普：极端天气与防灾气象常识",
        "summary": "4 句同源气象科普：准确定义极端恶劣天气，列举暴风雪、冰雹、龙卷风与山火成因，并提醒出行关注气象风险。",
        "clips": [1719, 1783, 1971, 2001],
        "vocab": [
            {"word": "悪天候", "reading": "あくてんこう", "meaning": "恶劣天气", "level": "N2"},
            {"word": "総称", "reading": "そうしょう", "meaning": "总称", "level": "N1"},
            {"word": "降水量", "reading": "こうすいりょう", "meaning": "降水量", "level": "N2"},
            {"word": "及ぼす", "reading": "およぼす", "meaning": "施加、带来（影响）", "level": "N2"},
        ],
    },
    {
        "id": "n2_14_fleurs_photo_wifi_tech", "level": "N2", "category": "连贯科技短篇",
        "tags": ["摄影构图", "Wi-Fi科技", "同源连贯"],
        "titleJa": "写真のフィルム形式・構図とWi-Fi機器の誕生",
        "titleTranslated": "N2 科技：摄影画幅构图与 Wi-Fi 智能门铃",
        "summary": "8 句实用科技知识：从 35mm 胶片、3:2 画幅与三分法构图，到 Wi-Fi 802.11n 双频兼容及 Ring 智能门铃的车库创业故事。",
        "clips": [1685, 1846, 1533, 1969, 1811, 1850, 1529, 1554],
        "vocab": [
            {"word": "普及", "reading": "ふきゅう", "meaning": "普及", "level": "N2"},
            {"word": "被写体", "reading": "ひしゃたい", "meaning": "拍摄对象、主体", "level": "N1"},
            {"word": "周波数", "reading": "しゅうはすう", "meaning": "频率", "level": "N2"},
            {"word": "下位互換性", "reading": "かいごかんせい", "meaning": "向下兼容性", "level": "N1"},
            {"word": "事業", "reading": "じぎょう", "meaning": "事业、创业项目", "level": "N2"},
        ],
    },
    {
        "id": "n1_01_fleurs_dinosaur_feathers", "level": "N1", "category": "连贯科学短篇",
        "tags": ["古生物学", "恐龙演化", "同源连贯"],
        "titleJa": "恐竜の羽毛の発見と鳥類への進化",
        "titleTranslated": "N1 科学：恐龙羽毛与现代鸟类的演化",
        "summary": "6 句同源古生物研究报道：从鸟类与恐龙的相似形态切入，解读琥珀/化石标本中的羽毛结构与羽轴演化历程。",
        "clips": [1972, 1998, 2005, 1546, 1842, 1750],
        "vocab": [
            {"word": "外観", "reading": "がいかん", "meaning": "外观", "level": "N2"},
            {"word": "体温調節", "reading": "たいおんちょうせつ", "meaning": "体温调节", "level": "N2"},
            {"word": "示唆", "reading": "しさ", "meaning": "暗示、表明", "level": "N1"},
            {"word": "推測", "reading": "すいそく", "meaning": "推测", "level": "N2"},
            {"word": "手がかり", "reading": "てがかり", "meaning": "线索", "level": "N2"},
        ],
    },
    {
        "id": "n1_02_fleurs_moon_telescopes", "level": "N1", "category": "连贯科学短篇",
        "tags": ["天文宇宙", "月球地质", "同源连贯"],
        "titleJa": "月の地殻構造と宇宙望遠鏡の役割",
        "titleTranslated": "N1 科学：月球地壳构造与太空望远镜",
        "summary": "6 句同源天文学科普：揭示月球正背面地壳厚度之谜与月海形成原因，以及科学家将望远镜送入太空规避大气干扰的原理。",
        "clips": [1844, 1827, 1700, 1754, 1714, 1890],
        "vocab": [
            {"word": "地殻", "reading": "ちかく", "meaning": "地壳", "level": "N1"},
            {"word": "溶岩", "reading": "ようがん", "meaning": "岩浆、熔岩", "level": "N1"},
            {"word": "望遠鏡", "reading": "ぼうえんきょう", "meaning": "望远镜", "level": "N3"},
            {"word": "歪む", "reading": "ゆがむ", "meaning": "扭曲、变形", "level": "N1"},
            {"word": "観測", "reading": "かんそく", "meaning": "观测", "level": "N2"},
        ],
    },
    {
        "id": "n1_03_fleurs_ai_edu_blogs", "level": "N1", "category": "连贯科技教育",
        "tags": ["人工智能", "数字教育", "同源连贯"],
        "titleJa": "AI研究・仮想見学と学生ブログの学習効果",
        "titleTranslated": "N1 科技教育：人工智能与数字化校园学习",
        "summary": "7 句同源科技与教育论述：人工智能的学科定位、教室虚拟社会实践，以及学生写博客如何倒逼写作规范与批判性思维。",
        "clips": [1517, 1901, 1522, 1881, 1990, 1639, 1852],
        "vocab": [
            {"word": "自動化", "reading": "じどうか", "meaning": "自动化", "level": "N2"},
            {"word": "知的適応", "reading": "ちてきてきおう", "meaning": "智能适应", "level": "N1"},
            {"word": "仮想", "reading": "かそう", "meaning": "虚拟的", "level": "N2"},
            {"word": "批判的", "reading": "ひはんてき", "meaning": "批判性的", "level": "N1"},
            {"word": "文脈", "reading": "ぶんみゃく", "meaning": "语境、上下文", "level": "N1"},
        ],
    },
    {
        "id": "n1_04_fleurs_independence_doc", "level": "N1", "category": "连贯历史人文",
        "tags": ["美国历史", "文献揭秘", "同源连贯"],
        "titleJa": "アメリカ独立宣言書の裏面とダンラップ版",
        "titleTranslated": "N1 历史：美国《独立宣言》与电影彩蛋揭秘",
        "summary": "4 句同源趣闻历史：揭秘电影《国家宝藏》里“独立宣言背面藏宝图”的真相，以及连夜赶印、如今仅存 25 份的邓拉普初版。",
        "clips": [1849, 1935, 1776, 1964],
        "vocab": [
            {"word": "独立宣言", "reading": "どくりつせんげん", "meaning": "独立宣言", "level": "N2"},
            {"word": "裏面", "reading": "りめん", "meaning": "背面", "level": "N2"},
            {"word": "複製", "reading": "ふくせい", "meaning": "复制、印制", "level": "N2"},
            {"word": "原本", "reading": "げんぽん", "meaning": "原稿、原本", "level": "N2"},
        ],
    },
    {
        "id": "n1_05_fleurs_french_revolution", "level": "N1", "category": "连贯历史人文",
        "tags": ["法国大革命", "世界史", "同源连贯"],
        "titleJa": "フランス革命の転換点と社会への影響",
        "titleTranslated": "N1 历史：法国大革命的转折与历史影响",
        "summary": "4 句同源近代史短篇：重温 1789 年路易十六一家被押回巴黎的瞬间，剖析公制普及、共和理念与职业公募制的历史变局。",
        "clips": [1637, 1845, 1524, 1939],
        "vocab": [
            {"word": "絶対主義", "reading": "ぜったいしゅぎ", "meaning": "专制主义", "level": "N1"},
            {"word": "移行", "reading": "いこう", "meaning": "过渡、转变", "level": "N1"},
            {"word": "信念", "reading": "しんねん", "meaning": "信念", "level": "N1"},
            {"word": "公募制", "reading": "こうぼせい", "meaning": "公开招考制", "level": "N1"},
        ],
    },
    {
        "id": "n1_06_fleurs_railway_history", "level": "N1", "category": "连贯历史人文",
        "tags": ["工业革命", "铁路演化", "同源连贯"],
        "titleJa": "枕木から鉄製レールへ・鉄道交通の誕生",
        "titleTranslated": "N1 历史：从木轮到铁轨的铁路演化史",
        "summary": "4 句同源交通工业史：从早期铺设枕木固定轨道、铁条加剧木轮磨损，到 1767 年全铁车轮与铁轨问世并催生现代列车。",
        "clips": [1809, 1562, 1593, 1889],
        "vocab": [
            {"word": "枕木", "reading": "まくらぎ", "meaning": "枕木", "level": "N1"},
            {"word": "摩耗", "reading": "まもう", "meaning": "磨损", "level": "N1"},
            {"word": "取って代わる", "reading": "とってかわる", "meaning": "取而代之", "level": "N1"},
            {"word": "導入", "reading": "どうにゅう", "meaning": "引入、采用", "level": "N2"},
        ],
    },
    {
        "id": "n1_07_fleurs_tibetan_yoga", "level": "N1", "category": "连贯文化思想",
        "tags": ["宗教文化", "瑜伽冥想", "同源连贯"],
        "titleJa": "チベット仏教とクンダリーニヨガ・瞑想",
        "titleTranslated": "N1 文化：藏传佛教与瑜伽冥想体系",
        "summary": "4 句同源东方文化短篇：梳理藏传佛教融合大乘慈悲与印度瑜伽的思想脉络，以及昆达里尼瑜伽与观想冥想的核心修法。",
        "clips": [1595, 1540, 1780, 1863],
        "vocab": [
            {"word": "慈悲", "reading": "じひ", "meaning": "慈悲", "level": "N1"},
            {"word": "瞑想", "reading": "めいそう", "meaning": "冥想", "level": "N1"},
            {"word": "覚醒", "reading": "かくせい", "meaning": "觉醒", "level": "N1"},
            {"word": "浄化", "reading": "じょうか", "meaning": "净化", "level": "N1"},
        ],
    },
    {
        "id": "n1_08_fleurs_vatican_city", "level": "N1", "category": "连贯世界人文",
        "tags": ["梵蒂冈", "欧洲文化", "同源连贯"],
        "titleJa": "世界最小の独立国バチカン市国と言語・儀式",
        "titleTranslated": "N1 人文：世界最小国梵蒂冈与宗教盛典",
        "summary": "4 句同源欧洲人文短篇：走进人口约 800 人的世界最小独立国梵蒂冈，了解其日常意语与仪式拉丁语及圣彼得广场盛典。",
        "clips": [1975, 1807, 1764, 1917],
        "vocab": [
            {"word": "独立国", "reading": "どくりつこく", "meaning": "独立国家", "level": "N2"},
            {"word": "儀式", "reading": "ぎしき", "meaning": "仪式、典礼", "level": "N2"},
            {"word": "参列者", "reading": "さんれつしゃ", "meaning": "出席者、参加者", "level": "N1"},
            {"word": "設置", "reading": "せっち", "meaning": "设置、安装", "level": "N2"},
        ],
    },
]


def verify_ruby(key: str, ja: str, ruby: str) -> None:
    assert ruby.count("<ruby>") == ruby.count("</ruby>") == ruby.count("<rt>") == ruby.count("</rt>"), f"Unbalanced ruby on {key}"
    stripped = re.sub(r"<ruby>(.*?)<rt>.*?</rt></ruby>", r"\1", ruby)
    stripped = re.sub(r"<[^>]+>", "", stripped)
    if stripped != ja:
        raise AssertionError(f"Ruby mismatch on {key}:\n  stripped: {stripped}\n  ja      : {ja}")


def main():
    catalog = json.load(open(os.path.join(CACHE, "scene_refactor_clips.json"), encoding="utf-8"))
    reused = json.load(open(os.path.join(CACHE, "scene_verified_reuse.json"), encoding="utf-8"))

    # Merge reused + new and verify 100% ruby exactness
    full_rt = {}
    for k, v in reused.items():
        full_rt[k] = tuple(v)
    for k, v in NEW_TRANSLATIONS.items():
        full_rt[k] = v

    for k, clip in catalog.items():
        assert k in full_rt, f"Missing translation for {k}"
        ruby, trans = full_rt[k]
        verify_ruby(k, clip["ja"], ruby)
    print(f"Verified 100% character-exact rubyHtml on all {len(catalog)} clips!")

    # 1. Build scene_basics_2.json from existing curated_n5_n4.json (first 2 Tatoeba items, clearly labeled warm-up)
    old_n5 = json.load(open(os.path.join(CURATED, "curated_n5_n4.json"), encoding="utf-8"))
    basics_2 = [c for c in old_n5 if c["id"] in ("n5_01_tatoeba_phrases", "n5_02_tatoeba_reactions")]
    assert len(basics_2) == 2
    basics_2[0]["category"] = "单句语调热身"
    basics_2[0]["titleTranslated"] = "N5 热身：母语者高频极短句（8 句）"
    basics_2[0]["summary"] = "独立极短句热身训练：母语者真实发音的 8 句日常高频短句，专注掌握疑问升调与自然停顿。"
    basics_2[1]["category"] = "单句语调热身"
    basics_2[1]["titleTranslated"] = "N5 热身：简短反问与情绪回应（8 句）"
    basics_2[1]["summary"] = "独立短句语调对比：听辨「行くの？／行くのか。／行くか？」等真实尾音差别，建立母语语感。"
    with open(os.path.join(CURATED, "scene_basics_2.json"), "w", encoding="utf-8") as f:
        json.dump(basics_2, f, ensure_ascii=False, indent=2)

    # 2. Build scene_jvnv_18.json
    jvnv_courses = []
    for meta in JVNV_META:
        items = []
        for sid in meta["clips"]:
            ruby, trans = full_rt[sid]
            items.append([sid, ruby, trans])
        jvnv_courses.append({
            "id": meta["id"],
            "level": meta["level"],
            "track": "conversational",
            "voiceType": "native_human",
            "speakerInfo": "专业日本声优 · JVNV",
            "category": meta["category"],
            "tags": meta["tags"],
            "titleJa": meta["titleJa"],
            "titleTranslated": meta["titleTranslated"],
            "summary": meta["summary"],
            "items": items,
            "vocab": meta["vocab"],
        })
    with open(os.path.join(CURATED, "scene_jvnv_18.json"), "w", encoding="utf-8") as f:
        json.dump(jvnv_courses, f, ensure_ascii=False, indent=2)

    # 3. Build scene_fleurs_22.json
    fleurs_courses = []
    for meta in FLEURS_META:
        items = []
        for fid in meta["clips"]:
            uid = f"fleurs_{fid}"
            ruby, trans = full_rt[uid]
            items.append([uid, ruby, trans])
        fleurs_courses.append({
            "id": meta["id"],
            "level": meta["level"],
            "track": "news_wiki",
            "voiceType": "native_human",
            "speakerInfo": "日本母语朗读 · Google FLEURS",
            "category": meta["category"],
            "tags": meta["tags"],
            "titleJa": meta["titleJa"],
            "titleTranslated": meta["titleTranslated"],
            "summary": meta["summary"],
            "items": items,
            "vocab": meta["vocab"],
        })
    with open(os.path.join(CURATED, "scene_fleurs_22.json"), "w", encoding="utf-8") as f:
        json.dump(fleurs_courses, f, ensure_ascii=False, indent=2)

    print(f"Wrote scene_basics_2.json (2), scene_jvnv_18.json ({len(jvnv_courses)}), scene_fleurs_22.json ({len(fleurs_courses)})!")


if __name__ == "__main__":
    main()
