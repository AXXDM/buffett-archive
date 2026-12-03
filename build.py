#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
巴菲特档案 · 静态站生成器
参考 elon.qiaomu.ai 的信息架构：首页 / 语录 / 时间线 / 语料索引 / 案例 / 数据说明
数据全部来自可核查来源，不生成虚构内容。
"""
import os, html, json, shutil, glob, re

BASE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(BASE, "site")
CORPUS_DIR = os.path.join(BASE, "corpus", "letters")
PARTNER_DIR = os.path.join(BASE, "corpus", "partner")


def load_corpus():
    """读 corpus/letters/*.json —— 由 corpus/fetch.py 生成的全文段落库。"""
    docs = {}
    if not os.path.isdir(CORPUS_DIR):
        return docs
    for f in sorted(glob.glob(os.path.join(CORPUS_DIR, "*.json"))):
        try:
            d = json.load(open(f, encoding="utf-8"))
            if d.get("paragraphs"):
                docs[d["year"]] = d
        except Exception as e:
            print(f"  !! 读取失败 {f}: {e}")
    return docs


def load_partner():
    """读 corpus/partner/*.json —— 1957—1970 合伙事业信件。"""
    docs = {}
    if not os.path.isdir(PARTNER_DIR):
        return docs
    for f in sorted(glob.glob(os.path.join(PARTNER_DIR, "*.json"))):
        try:
            d = json.load(open(f, encoding="utf-8"))
            if d.get("paragraphs"):
                docs[d["id"]] = d
        except Exception as e:
            print(f"  !! 读取失败 {f}: {e}")
    return docs

# ---------------------------------------------------------------- 数据

QUOTES = [
    # (中文, 英文, 出处, 等级, 主题)
    ("价格是你付出的，价值是你得到的。", "Price is what you pay; value is what you get.", "2008 年致股东信", "A", "invest"),
    ("股市是个没有三振出局的游戏。你不必对每个球挥棒，可以一直等你想打的那一球。", "The stock market is a no-called-strike game. You don't have to swing at everything — you can wait for your pitch.", "《福布斯》1974-11-01 专访", "A", "invest"),
    ("我从不去预测大盘——我的精力全放在寻找被低估的证券上。", "I make no attempt to forecast the general market — my efforts are devoted to finding undervalued securities.", "1957 年致合伙人信", "A", "invest"),
    ("如果你不愿意持有一只股票十年，那就连十分钟都不要持有。", "If you aren't willing to own a stock for ten years, don't even think about owning it for ten minutes.", "1996 年致股东信", "A", "invest"),
    ("当我们持有优秀企业的一部分、且由优秀管理层经营时，我们最喜欢的持有期是永远。", "When we own portions of outstanding businesses with outstanding managements, our favorite holding period is forever.", "1988 年致股东信", "A", "invest"),
    ("用合理的价格买一家伟大的公司，远胜于用极好的价格买一家普通的公司。", "It's far better to buy a wonderful company at a fair price than a fair company at a wonderful price.", "1989 年致股东信", "A", "invest"),
    ("先画一个圈，把你看得懂的生意圈进去；再把圈里那些在价值、管理层和抗周期能力上不合格的剔掉。", "Draw a circle around the businesses you understand and then eliminate those that fail to qualify on the basis of value, good management and limited exposure to hard times.", "《福布斯》1974-11-01", "A", "invest"),
    ("今天有人坐在树荫下，是因为很久以前有人种了那棵树。", "Someone's sitting in the shade today because someone planted a tree a long time ago.", "1991 年 1 月，见 Kilpatrick《Of Permanent Value》", "A", "invest"),

    ("别人贪婪时你该恐惧，别人恐惧时你该贪婪。就这么简单。", "You want to be greedy when others are fearful. You want to be fearful when others are greedy. It's that simple.", "1986 年致股东信（原文最早）；2008-10-01 Charlie Rose 访谈复述", "A", "market"),
    ("低价最常见的原因是悲观。我们要在这种环境里做生意，不是因为我们喜欢悲观，而是喜欢它带来的价格。乐观，才是理性买家的敌人。", "The most common cause of low prices is pessimism ... It's optimism that is the enemy of the rational buyer.", "1990 年致股东信", "A", "market"),
    ("我们的「按兵不动」源于一个看法：股市是一个中转站，把钱从没耐心的人手里，转移到有耐心的人手里。", "The stock market serves as a relocation center at which money is moved from the active to the patient.", "1991 年致股东信", "A", "market"),
    ("我们不为「动作」付钱，只为「做对」付钱。至于要等多久，我们可以无限期地等。", "We don't get paid for activity, just for being right. As to how long we'll wait, we'll wait indefinitely.", "1998 年伯克希尔股东大会", "A", "market"),
    ("只有当潮水退去，你才知道谁在裸泳。", "After all, you only find out who is swimming naked when the tide goes out.", "1992 年致股东信（全库最早）；2001、2004、2007 年复用", "A", "market"),
    ("时间是好生意的朋友，是平庸生意的敌人。", "Time is the friend of the wonderful business, the enemy of the mediocre.", "1989 年致股东信", "A", "market"),

    ("如果你开一辆 9800 磅的车，过一座标着承重 1 万磅的桥，桥下只有 6 英寸深的裂缝，你可能觉得没问题；但如果下面是科罗拉多大峡谷，你会想要更大的安全边际。", "If you're driving a truck across a bridge that says it holds 10,000 pounds and you've got a 9,800 pound vehicle ... if it's over the Grand Canyon, you may feel you want a little larger margin of safety.", "1997 年伯克希尔股东大会", "A", "risk"),
    ("别指望能卖个好价。要让买入价便宜到即便卖得很平庸，结果也不错。", "Never count on making a good sale. Have the purchase price be so attractive that even a mediocre sale gives good results.", "洛温斯坦《巴菲特传》(1995) p.77", "B", "risk"),
    ("最好的机会，是伟大的公司遇上暂时的麻烦。我们想在他们躺在手术台上的时候买。", "The best thing that happens to us is when a great company gets into temporary trouble ... We want to buy them when they're on the operating table.", "《商业周刊》1999", "A", "risk"),
    ("靠投资变富两次的人是蠢的。你为什么要拿自己需要的东西，去赌自己不需要的东西？", "Anyone who has become rich twice is dumb. Why would you risk what you need and have for what you don't need?", "2016-11-18 马里兰大学演讲", "A", "risk"),
    ("投资成功与智商无关——过了 125 这条线之后。你需要的不是更聪明，而是能控制住那些把别人拖进坑里的冲动的性情。", "Success in investing doesn't correlate with I.Q. once you're above the level of 125 ... what you need is the temperament to control the urges.", "《商业周刊》1999-06-05", "A", "risk"),

    ("衡量管理层经营绩效的首要标准，是在不滥用杠杆、不做会计花招的前提下，投入资本能获得多高的回报率——而不是每股收益是否年年增长。", "The primary test of managerial economic performance is the achievement of a high earnings rate on equity capital employed ...", "1979 年致股东信", "A", "business"),
    ("管理者和投资者都必须明白：会计数字是企业估值的起点，不是终点。", "Accounting numbers is the beginning, not the end, of business valuation.", "1982 年致股东信", "A", "business"),
    ("做了 25 年收购和管理，查理和我没学会怎么解决困难的商业问题。我们学会的是避开它们。", "Charlie and I have not learned how to solve difficult business problems. What we have learned is to avoid them.", "1989 年致股东信", "A", "business"),
    ("我们偶尔也试过用便宜价格买癞蛤蟆。结果很清楚：我们的吻白亲了。", "We have tried occasionally to buy toads at bargain prices ... Clearly our kisses fell flat.", "1981 年致股东信", "A", "business"),
    ("用笔偷一大笔钱，比用枪偷一小笔钱安全得多。", "It has been far safer to steal large sums with pen than small sums with a gun.", "1988 年致股东信（谈会计造假）", "A", "business"),
    ("大多数重大并购都呈现一种惊人的失衡：对被收购方股东是横财，对收购方管理层是收入和地位，对两边投行是蜜罐——而收购方股东的财富通常被削减。", "Most major acquisitions display an egregious imbalance ... they usually reduce the wealth of the acquirer's shareholders.", "1995 年致股东信", "A", "business"),
    ("按类别批评，按名字表扬。", "Criticize by category — praise by name.", "2019-02-25 CNBC 访谈", "A", "business"),
    ("如果你在一局牌里坐了 30 分钟还不知道谁是冤大头，那你就是那个冤大头。", "If you've been in the game 30 minutes and you don't know who the patsy is, you're the patsy.", "1987 年致股东信", "A", "business"),

    ("我对钱没有负罪感。我的钱是社会开给我的一堆「提货单」——我大可以雇一万人天天给我画像，GNP 会上去，但产品毫无用处。", "My money represents an enormous number of claim checks on society ... I don't use very many of those claim checks.", "Janet Lowe《Warren Buffett Speaks》(1997)", "A", "life"),
    ("我的财富来自三样东西：生在美国、运气好的基因、以及复利。", "My wealth has come from a combination of living in America, some lucky genes, and compound interest.", "《我的慈善承诺》Giving Pledge (2010)", "A", "life"),
    ("除了健康，我最珍视的资产是有趣、多样、交往多年的朋友。", "The asset I most value, aside from health, is interesting, diverse, and long-standing friends.", "《我的慈善承诺》(2010)", "A", "life"),
    ("爱，是父母能给孩子最大的优势。", "Love is the greatest advantage a parent can give.", "《财富》1986-09-29", "A", "life"),
    ("我想给孩子足够的钱，让他们觉得什么都能做；但不要多到让他们觉得什么都不用做。", "Enough money so that they would feel they could do anything, but not so much that they would feel like doing nothing.", "《财富》1986-09-29", "A", "life"),
    ("我 99% 以上的财富，会在生前或身后进入慈善。按美元算这很多；但很多人每天给出的比这更多。", "More than 99% of my wealth will go to philanthropy during my lifetime or at death ...", "《我的慈善承诺》(2010)", "A", "life"),
    ("是有阶级战争，没错。但开战的是我这个阶级，富人阶级，而且我们正在赢。", "There's class warfare, all right, but it's my class, the rich class, that's making war, and we're winning.", "《纽约时报》2006-11-26 转引", "A", "life"),
    ("如果做的事不合常规，人们总会想办法拦住你。", "People will always try to stop you doing the right thing if it is unconventional.", "《时代》2008-06-30", "A", "life"),
    ("如果你身处人类最幸运的 1%，你就欠其余 99% 一份思考。", "If you're in the luckiest 1 percent of humanity, you owe it to the rest of humanity to think about the other 99 percent.", "2007-06-27 筹款会，Bloomberg 报道", "A", "life"),
    ("要是有三个会打桥牌的狱友，我不介意去坐牢。", "I wouldn't mind going to jail if I had three cellmates who played bridge.", "2000 年前后多次表述", "A", "humor"),
    ("黄金从地里挖出来，熔掉，再挖个洞埋回去，然后雇人守着。从火星上看，谁都摸不着头脑。", "It gets dug out of the ground ... Then we melt it down, dig another hole, bury it again and pay people to stand around guarding it.", "1998 年哈佛演讲", "A", "humor"),
    ("华尔街是唯一一个地方：人们开着劳斯莱斯去上班，然后向坐地铁的人请教投资建议。", "Wall Street is the only place that people ride to work in a Rolls Royce to get advice from those who take the subway.", "Sukop《The Money Adventure》(1998) 转引", "B", "humor"),
]

THEMES = {
    "invest": "投资的本质", "market": "市场与情绪", "risk": "风险与安全边际",
    "business": "企业与管理者", "life": "财富与人生", "humor": "幽默与自嘲",
}

DOUBTS = [
    ("「复利是世界第八个奇迹」", "通常归于爱因斯坦，且爱因斯坦本人是否说过亦无确证。巴菲特谈复利很多次，但这句不是他说的。"),
    ("「宁要模糊的正确，不要精确的错误」", "出自凯恩斯。常被误挂在巴菲特或芒格名下。"),
    ("「如果你没找到一个睡觉时还能赚钱的方法，你将工作到死」", "中文世界传播极广，英文语料里找不到对应原句。典型伪托。"),
    ("「买一家好到连傻瓜都能经营的公司」", "他爱引用，但维基语录把它列在 Misattributed：他自己常把出处归给彼得·林奇。"),
    ("「风险来自于你不知道自己在做什么」", "英文确有其语，但多出现在二手汇编与访谈转述，原始场合与年份待考。"),
    ("「一生只要富一次」", "他表达过同类意思，但这个中文定式找不到对应英文原句，可能是二次创作。"),
    ("「第一条规则：永远不要亏钱；第二条：别忘了第一条」", "话是他的，多次公开讲过；但最早出自哪一年、哪个场合至今无法定位。可引用，别写具体年份。"),
    ("「花 20 年建立声誉，5 分钟就能毁掉」", "可追溯到 2005 年一本商业书的转引，找不到他本人的一次文献。"),
]

TIMELINE = [
    ("1930", "8 月 30 日生于内布拉斯加州奥马哈。父亲 Howard 是当地证券经纪人，后当选国会众议员。", True),
    ("1936", "约 7 岁，从奥马哈公共图书馆借到《One Thousand Ways to Make $1000》，自述的商业启蒙。", False),
    ("1941", "11 岁买入人生第一只股票：Cities Service 优先股 3 股，同时替姐姐 Doris 买了 3 股。", True),
    ("1942", "父亲当选国会议员，全家迁往华盛顿。", False),
    ("1944", "第一次申报个人所得税，把自行车和手表作为送报业务费用，抵扣 35 美元。", False),
    ("1945", "与同学花 25 美元买下二手弹珠机放进理发店，几个月铺到三家店；1947 年以 1200 美元卖出。", False),
    ("1947", "高中毕业，年鉴留言「喜欢数学，未来股票经纪人」。入宾大沃顿商学院。", False),
    ("1949", "转学内布拉斯加大学。读到《聪明的投资者》第一版。", False),
    ("1950", "被哈佛商学院拒绝；得知格雷厄姆在哥大任教，转而入读哥伦比亚商学院。", True),
    ("1951", "哥大经济学硕士。独自坐火车去华盛顿，敲开 GEICO 总部大门，与副总裁 Davidson 长谈，买入 GEICO 股票。", False),
    ("1952", "与 Susan Thompson 结婚。三个孩子：Susan（1953）、Howard（1954）、Peter（1958）。", False),
    ("1954", "加入格雷厄姆-纽曼公司，年薪 1.2 万美元。", False),
    ("1956", "格雷厄姆退休解散合伙基金。巴菲特回奥马哈创立 Buffett Partnership，起步资金来自亲友。", True),
    ("1959", "在奥马哈俱乐部经人介绍认识查理·芒格，此后成为一生搭档。", False),
    ("1962", "合伙基金合并为 Buffett Partnership, Ltd.，个人资产过百万美元。", False),
    ("1965", "取得伯克希尔-哈撒韦控制权（均价 14.86 美元/股）。他后来说这是他最糟的一笔交易。", True),
    ("1967", "伯克希尔发出历史上唯一一次分红：每股 10 美分。", False),
    ("1969", "认为市场已无便宜可捡，解散合伙基金，把资产分给合伙人。", False),
    ("1970", "出任伯克希尔董事长，写下第一封致股东信。", True),
    ("1972", "以 2500 万美元收购喜诗糖果——从「捡烟蒂」转向「为品质付钱」的转折点。", False),
    ("1973", "买入华盛顿邮报股票，与凯瑟琳·格雷厄姆结为至交，进入董事会。", False),
    ("1977", "伯克希尔以 3250 万美元间接买下《布法罗晚间新闻》；在《财富》发表《通胀如何掠夺股票投资者》。同年与妻子分居。", False),
    ("1983", "收购内布拉斯加家具店多数股权，与「B 夫人」罗斯·布鲁金结缘。", False),
    ("1985", "关闭伯克希尔最后一家纺织厂；助资 Capital Cities 收购 ABC，换 25% 股权；个人净资产突破 10 亿美元。", True),
    ("1987", "买入所罗门兄弟 12% 股权，成为最大股东并进入董事会。", False),
    ("1988", "斥资 10.2 亿美元买入可口可乐约 7% 股份，成为伯克希尔最赚钱的投资之一。", True),
    ("1991", "所罗门兄弟国债违规投标丑闻爆发，他临危出任临时董事长，稳住局面后交棒。", True),
    ("1996", "伯克希尔全资收购 GEICO。同年写下「十年」那句名言。", False),
    ("1998", "以约 220 亿美元收购通用再保险（Gen Re）；在佛罗里达大学发表著名演讲。", False),
    ("2002", "首次进入外汇市场，建立约 110 亿美元远期合约；公开称衍生品是「金融大规模杀伤性武器」。", False),
    ("2006", "宣布捐出 85% 伯克希尔股票（主体给盖茨基金会），史上最大单笔慈善承诺；76 岁生日当天与 Astrid Menks 结婚。", True),
    ("2008", "以约 620 亿美元登顶福布斯全球首富，终结盖茨 13 年连霸；危机中买入高盛、GE 优先股；发表「Buy American. I am」。", True),
    ("2009", "以 340 亿美元（含债务约 440 亿）收购伯灵顿北方圣太菲铁路（BNSF），交易 2010 年完成。", False),
    ("2010", "与盖茨、扎克伯格发起 Giving Pledge（承诺捐出至少一半财富）。", True),
    ("2011", "意外建仓 IBM，约 110 亿美元、5.5% 股份，打破「不碰科技」的自我设限；奥巴马授予总统自由勋章。", False),
    ("2012", "确诊一期前列腺癌，完成 44 天放疗，对外称「感觉很好」。", False),
    ("2016", "开始买入苹果股票，最终成为伯克希尔最大持仓之一。", False),
    ("2019", "首次披露持有日本五大商社各约 5%，至 2026 年浮盈近 200 亿美元。", True),
    ("2020", "疫情期间清仓全部航空股；年度股东大会首次线上举行。", False),
    ("2021", "6 月辞去盖茨基金会受托人职务。", False),
    ("2023", "11 月 28 日，查理·芒格去世，享年 99 岁。", True),
    ("2025", "5 月 3 日股东大会宣布年底交棒，提议任命 Greg Abel 为 CEO；12 月 31 日卸任 CEO，保留董事长。", True),
    ("2026", "9 月 18 日卸任董事长，儿子 Howard 接任，他保留董事席位。", False),
    ("2026", "11 月感恩节，最后一封公开信，不谈市场，谈「善良的复利」。", False),
    ("2026", "12 月 1 日，在奥马哈去世，享年 96 岁。死因未公开。", True),
]

CASES = [
    ("GEICO", "1951 / 1996", "1951 年敲开总部大门那次长谈，是他保险认知的起点；1996 年全资收购，成为伯克希尔的核心引擎。", "保险浮存金是伯克希尔模式的底座"),
    ("喜诗糖果 See's", "1972", "2500 万美元买下一家加州糖果公司。第一次为「品牌与定价权」付溢价，而不是为账面便宜付钱。", "方法论转折：从捡烟蒂到买好生意"),
    ("华盛顿邮报", "1973", "在报纸股被市场厌弃时买入，与凯瑟琳·格雷厄姆成为至交并进入董事会。", "「别人恐惧时贪婪」的早年样本"),
    ("CapCities / ABC", "1985", "助资 35 亿美元收购 ABC，换 25% 股权。当时 ABC 是 Capital Cities 的四倍大。", "信任管理层的下注方式"),
    ("可口可乐", "1988", "10.2 亿美元买到约 7%，持有至今，是伯克希尔最赚钱的单一投资之一。", "品牌护城河的教科书案例"),
    ("所罗门兄弟", "1987 / 1991", "1987 年买入 12% 成为最大股东；1991 年国债丑闻后出任临时董事长收拾残局。", "声誉风险的第一现场"),
    ("通用再保险 Gen Re", "1998", "约 220 亿美元收购，承保标准与衍生品账簿后来都出了问题，多年后才出清。", "他最常被引用的失误之一"),
    ("高盛 / 通用电气", "2008", "金融危机中以优先股＋认股权证注资，条件优厚，被批评「趁火打劫」也救了流动性。", "危机中的定价权"),
    ("伯灵顿北方铁路 BNSF", "2009", "340 亿美元现金加股票（含债务约 440 亿），把伯克希尔从金融业向实体基础设施分散。", "「押注美国」的最大一笔"),
    ("比亚迪", "2008–2025", "2008 年买入，2025 年 3 月清仓，17 年约 20 倍。", "少见的亚洲成长股下注"),
    ("日本五大商社", "2019–", "伊藤忠、丸红、三菱、三井、住友各约 5%，至 2026 年浮盈近 200 亿美元，丸红涨幅约 731%。", "低估值＋高股息＋日元负债"),
    ("苹果", "2016–", "打破「不碰科技」的自我设限，最终成为最大持仓；2024 年大幅减持。", "能力圈是可以被扩写的"),
]

# 致股东信：1977—2024，官方索引 48 封；1977–2003 为 .html，2004 起为 ltr.pdf
LETTER_NOTE = {
    1977: "第一封被广泛引用的信，谈通胀与资本回报",
    1984: "《格雷厄姆-多德村的超级投资者》演讲同年",
    1989: "「时间是好生意的朋友」与「错误系列」",
    1996: "「不愿持有十年」那句的出处",
    1992: "「潮水退去才知道谁在裸泳」最早出现在这封，不是 2001 年",
    2001: "9·11 之后谈风险自留，第二次用「裸泳」比喻",
    2008: "「价格是你付出的，价值是你得到的」",
    2014: "五十周年，谈伯克希尔的过去与未来",
    2024: "官网索引中最后一封完整年度信",
}

def letters():
    out = []
    for y in range(1977, 2025):
        url = f"https://www.berkshirehathaway.com/letters/{y}.html" if y <= 2003 \
              else f"https://www.berkshirehathaway.com/letters/{y}ltr.pdf"
        out.append((y, url, LETTER_NOTE.get(y, ""), y <= 2003))
    return out

# ---------------------------------------------------------------- 模板

CSS = """
:root{
  --bg:#faf8f3; --paper:#fffdf9; --ink:#2f3237; --ink2:#5c626a; --muted:#8b8f95;
  --line:#e6e0d4; --rule:#d8d1c3; --accent:#8a5a2b; --accent-soft:#f4ece1;
  --ok:#4c7a56; --ok-soft:#eef4ef; --warm:#a9703f; --warm-soft:#faf3ea;
}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);
  font-family:"PingFang SC","Hiragino Sans GB","Microsoft YaHei",-apple-system,sans-serif;
  font-size:15px;line-height:1.8;-webkit-font-smoothing:antialiased}
a{color:inherit;text-decoration:none}
.wrap{max-width:960px;margin:0 auto;padding:0 26px 90px}

/* 报头 */
.masthead{border-bottom:3px double var(--rule);padding:22px 0 14px;margin-bottom:0}
.mast-row{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap}
.mast-date{font-size:12px;color:var(--muted);letter-spacing:.16em;text-transform:uppercase}
.mast-title{font-family:"Songti SC","STSong",serif;font-size:44px;line-height:1.05;letter-spacing:.04em;margin:6px 0 2px}
.mast-sub{font-size:13px;color:var(--ink2);letter-spacing:.04em}
nav.top{display:flex;gap:22px;flex-wrap:wrap;padding:12px 0;border-bottom:1px solid var(--line);margin-bottom:34px}
nav.top a{font-size:14px;color:var(--ink2);padding-bottom:3px;border-bottom:2px solid transparent}
nav.top a:hover{color:var(--accent)}
nav.top a.on{color:var(--ink);border-bottom-color:var(--accent)}

/* 首页 hero */
.hero{padding:10px 0 34px;border-bottom:1px solid var(--line);margin-bottom:38px}
.hero h2{font-family:"Songti SC",serif;font-size:26px;font-weight:600;margin:0 0 10px;line-height:1.5}
.hero p{margin:0;color:var(--ink2);max-width:62ch}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:0;border-bottom:1px solid var(--line);margin-bottom:42px}
.stat{padding:22px 18px 24px;border-right:1px solid var(--line)}
.stat:last-child{border-right:0}
.stat b{display:block;font-family:"Songti SC",serif;font-size:30px;line-height:1.2;font-weight:600}
.stat span{font-size:12px;color:var(--muted);letter-spacing:.05em}

/* 卡片入口 */
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin:26px 0 44px}
.card{background:var(--paper);border:1px solid var(--line);border-radius:3px;padding:20px 20px 22px;
  transition:border-color .15s,transform .15s;display:block}
.card:hover{border-color:var(--rule);transform:translateY(-1px)}
.card .k{font-size:11px;color:var(--accent);letter-spacing:.12em;text-transform:uppercase}
.card h3{font-family:"Songti SC",serif;font-size:19px;margin:8px 0 6px;font-weight:600}
.card p{margin:0;font-size:13px;color:var(--ink2);line-height:1.7}

/* 区块标题 */
h2.sec{font-family:"Songti SC",serif;font-size:24px;font-weight:600;margin:0 0 6px}
.sec-note{color:var(--muted);font-size:13px;margin:0 0 22px}

/* 语录 */
.filters{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px}
.chip{font-size:12.5px;padding:5px 12px;border:1px solid var(--line);border-radius:20px;
  background:var(--paper);cursor:pointer;color:var(--ink2)}
.chip.on{background:var(--accent-soft);border-color:#e3d3bd;color:var(--accent)}
.searchbox{width:100%;padding:11px 14px;border:1px solid var(--line);border-radius:3px;
  background:var(--paper);font-size:14px;font-family:inherit;margin-bottom:20px;color:var(--ink)}
.searchbox:focus{outline:none;border-color:var(--rule)}
.q{background:var(--paper);border:1px solid var(--line);border-left:3px solid #ddcdb6;
  border-radius:3px;padding:16px 20px;margin-bottom:10px}
.q .cn{font-family:"Songti SC",serif;font-size:16.5px;line-height:1.72}
.q .en{font-size:12.5px;color:var(--muted);font-style:italic;margin-top:7px;line-height:1.6}
.q .src{font-size:12px;color:var(--ink2);margin-top:9px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.lv{font-size:10.5px;padding:1px 6px;border-radius:3px}
.lvA{color:var(--ok);background:var(--ok-soft)}
.lvB{color:var(--warm);background:var(--warm-soft)}

/* 时间线 */
.tl{position:relative;padding-left:26px;margin-top:8px}
.tl:before{content:"";position:absolute;left:6px;top:6px;bottom:6px;width:1px;background:var(--line)}
.tl-item{position:relative;padding:0 0 17px}
.tl-item:before{content:"";position:absolute;left:-24px;top:8px;width:7px;height:7px;border-radius:50%;
  background:var(--paper);border:1.5px solid var(--rule)}
.tl-item.key:before{background:var(--accent);border-color:var(--accent)}
.tl-y{font-family:"Songti SC",serif;font-size:13px;color:var(--accent);letter-spacing:.04em}
.tl-t{font-size:14.5px}

/* 表格 */
table{width:100%;border-collapse:collapse;font-size:13.5px;background:var(--paper);table-layout:fixed}
th{text-align:left;font-size:12px;color:var(--muted);font-weight:600;padding:10px 10px;
  border-bottom:1px solid var(--rule);letter-spacing:.04em}
td{border-bottom:1px solid var(--line);padding:11px 10px;vertical-align:top}
tr:last-child td{border-bottom:0}
td a{color:var(--accent)}

/* 信列表 */
.years{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}
.yr{background:var(--paper);border:1px solid var(--line);border-radius:3px;padding:11px 12px;font-size:13px}
.yr:hover{border-color:var(--rule)}
.yr.hot{background:var(--accent-soft);border-color:#e6d8c3}
.yr.hot b:after{content:"重点";font-size:10px;color:var(--accent);margin-left:6px;letter-spacing:.05em;font-family:inherit}
.yr b{font-family:"Songti SC",serif;font-size:15px;display:block}
.yr span{font-size:11.5px;color:var(--muted)}

.doubt{background:#fdfbf7;border:1px dashed var(--line);border-radius:3px;padding:4px 20px}
.d-item{padding:14px 0;border-bottom:1px dashed var(--line)}
.d-item:last-child{border-bottom:0}
.d-item b{font-size:14.5px}
.d-item .why{font-size:13px;color:var(--ink2);margin-top:3px}

/* 信件全文 */
.lt-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline;justify-content:space-between;
  margin:6px 0 18px;padding-bottom:12px;border-bottom:1px solid var(--line)}
.lt-meta{font-size:12.5px;color:var(--muted)}
.lt-meta a{color:var(--accent)}
.lt-body{font-size:15px;line-height:1.95;max-width:78ch;padding-left:46px}
.lt-body p{margin:0 0 15px;padding:2px 6px 2px 10px;border-left:2px solid transparent;position:relative}
.lt-body p:hover{border-left-color:var(--line);background:#fdfcf9}
.lt-body p:target{border-left-color:var(--accent);background:#fbf6ec}
.pn{font-size:10.5px;color:var(--muted);font-family:ui-monospace,Menlo,monospace;
  position:absolute;left:-46px;top:6px;opacity:.55}
.lt-nav{display:flex;justify-content:space-between;margin:26px 0 0;font-size:13px}
.lt-nav a{color:var(--accent)}
mark{background:#f7e8c8;color:inherit;padding:0 1px;border-radius:2px}

/* 检索 */
.sbox{display:flex;gap:8px;margin:14px 0 6px}
.sbox input{flex:1;padding:12px 14px;font-size:15px;font-family:inherit;
  border:1px solid var(--rule);background:var(--paper);border-radius:3px;color:var(--ink)}
.sbox input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 3px rgba(138,90,43,.08)}
.sbox button{padding:12px 22px;font-size:14px;font-family:inherit;cursor:pointer;
  border:1px solid var(--accent);background:var(--accent);color:#fff;border-radius:3px}
.sbox button:hover{opacity:.9}
.shint{font-size:12.5px;color:var(--muted);margin-bottom:18px}
.shint code{background:#f2ede4;padding:1px 5px;border-radius:2px;font-size:12px}
.sres{padding:13px 0;border-bottom:1px solid var(--line)}
.sres:last-child{border-bottom:0}
.sres .sy{font-family:"Songti SC",serif;font-size:13px;color:var(--accent)}
.sres .sy a{color:inherit;text-decoration:none;border-bottom:1px dotted var(--rule)}
.sres .st{font-size:14px;line-height:1.8;margin-top:3px;color:var(--ink)}
.sempty{font-size:13.5px;color:var(--muted);padding:20px 0}

/* 合伙人信列表 */
.plist{display:grid;gap:7px}
.pl{display:grid;grid-template-columns:190px 1fr;gap:6px 14px;align-items:baseline;
  background:var(--paper);border:1px solid var(--line);border-radius:3px;padding:11px 14px}
.pl:hover{border-color:var(--rule)}
.pl b{font-family:"Songti SC",serif;font-size:14.5px;font-weight:600}
.pl span{font-size:11.5px;color:var(--muted);text-align:right}
.pl .plnote{grid-column:1/-1;font-size:12.5px;color:var(--ink2);text-align:left;
  border-top:1px dashed var(--line);padding-top:7px;margin-top:1px}
@media(max-width:780px){.pl{grid-template-columns:1fr}.pl span{text-align:left}}

/* 导读 */
.cg{margin-top:36px}
.cg-h{border-left:3px solid var(--accent);padding-left:14px;margin-bottom:16px}
.cg-h h3{font-family:"Songti SC",serif;font-size:19px;margin:0 0 6px;font-weight:600}
.cg-h p{font-size:13px;color:var(--ink2);margin:0;line-height:1.85;max-width:76ch}
.ci{background:var(--paper);border:1px solid var(--line);border-radius:3px;padding:16px 19px;margin-bottom:10px}
.ci:hover{border-color:var(--rule)}
.ci-t{font-family:"Songti SC",serif;font-size:16px;font-weight:600;margin-bottom:8px;display:flex;gap:11px;align-items:baseline}
.ci-t .no{font-size:10.5px;color:var(--accent);font-family:ui-monospace,Menlo,monospace;
  letter-spacing:.08em;font-weight:400;flex:none;padding-top:2px}
.ci-w{font-size:14px;line-height:1.88;color:var(--ink)}
.ci-q{margin-top:12px;padding:11px 15px;background:#fbf8f2;border-left:2px solid #ddcdb6;
  font-size:12.8px;line-height:1.78;color:#5f656d;font-family:Georgia,"Times New Roman",serif}
.ci-s{margin-top:10px;font-size:12px;color:var(--muted)}
.ci-s a{color:var(--accent);border-bottom:1px dotted var(--rule);text-decoration:none}

footer{margin-top:56px;padding-top:18px;border-top:3px double var(--rule);
  font-size:12px;color:var(--muted);line-height:1.95}
@media(max-width:780px){
  .mast-title{font-size:32px}
  .stats{grid-template-columns:repeat(2,1fr)}
  .grid{grid-template-columns:1fr}
  .years{grid-template-columns:repeat(2,1fr)}
  .stat:nth-child(2){border-right:0}
}
"""

JS = """
function filterQuotes(){
  var q=document.getElementById('kw').value.trim().toLowerCase();
  var theme=document.querySelector('.chip.on').dataset.theme;
  var n=0;
  document.querySelectorAll('.q').forEach(function(el){
    var t=el.dataset.theme, txt=el.innerText.toLowerCase();
    var ok=(theme==='all'||t===theme)&&(q===''||txt.indexOf(q)>-1);
    el.style.display=ok?'':'none'; if(ok)n++;
  });
  document.getElementById('count').textContent=n+' 条';
}
document.addEventListener('DOMContentLoaded',function(){
  document.querySelectorAll('.chip').forEach(function(c){
    c.addEventListener('click',function(){
      document.querySelectorAll('.chip').forEach(function(x){x.classList.remove('on')});
      c.classList.add('on'); filterQuotes();
    });
  });
  var kw=document.getElementById('kw');
  if(kw){kw.addEventListener('input',filterQuotes); filterQuotes();}
});
"""

NAV = [("index.html","首页"),("quotes.html","语录"),("timeline.html","时间线"),
       ("letters.html","致股东信"),("partner.html","合伙人信"),("curated.html","导读"),("search.html","全文检索"),
       ("cases.html","决策档案"),("about.html","来源说明")]

def page(title, active, body, root=""):
    nav = "".join(
        f'<a href="{root}{h}" class="{"on" if h==active else ""}">{t}</a>' for h,t in NAV)
    return f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · 巴菲特档案</title>
<link rel="stylesheet" href="{root}assets/style.css">
</head><body><div class="wrap">
<header class="masthead">
  <div class="mast-row">
    <div>
      <div class="mast-date">Reference Dossier · 1930—2026</div>
      <div class="mast-title">巴菲特档案</div>
      <div class="mast-sub">一封一封写出来的六十年 · 金句 / 时间线 / 致股东信 / 决策记录</div>
    </div>
  </div>
  <nav class="top">{nav}</nav>
</header>
{body}
<footer>
  <div>本档案只收可核查内容。金句分 A（一次文献）与 B（可靠转述）两级，查不到出处的说法单列在「来源说明」页的存疑区，不混入正文。</div>
  <div>主要来源：伯克希尔-哈撒韦官网致股东信、英文维基百科与维基语录、Forbes / Fortune / BusinessWeek / NYT / TIME 原文转引、CNBC 与路透 2026-12-01 报道。检索日期 2026-12-02。</div>
  <div>信息架构参考乔木的马斯克全访谈站（elon.qiaomu.ai）：以「可按主题检索的语料 + 可追的时间线」组织人物档案。</div>
</footer>
</div><script src="{root}assets/app.js"></script></body></html>"""

# ---------------------------------------------------------------- 页面

def build_index():
    body = """
<section class="hero">
  <h2>他不写书，只写信。<br>六十年，四十八封，一句一句把自己写清楚了。</h2>
  <p>这份档案把三样东西放在一起：他说过的话（标了出处和证据等级）、他做过的决定（从 GEICO 到日本商社）、以及他每年写给股东的那封信。没有解读，只有原文和索引。</p>
</section>

<div class="stats">
  <div class="stat"><b>96</b><span>岁 · 1930.8.30—2026.12.1</span></div>
  <div class="stat"><b>19.7%</b><span>伯克希尔每股年化 · 1965—2025</span></div>
  <div class="stat"><b>71</b><span>封原文入库 · 63.2 万词 · 可检索</span></div>
  <div class="stat"><b>1575 亿</b><span>美元 · 去世时净资产（Forbes）</span></div>
</div>

<div class="grid">
  <a class="card" href="quotes.html">
    <div class="k">Quotes</div><h3>语录 39 条</h3>
    <p>按六个主题分类，每条附英文原文与出处，A / B 分级，可搜索可筛选。</p>
  </a>
  <a class="card" href="timeline.html">
    <div class="k">Timeline</div><h3>时间线 45 个节点</h3>
    <p>从 11 岁买第一只股票，到 2026 年 12 月 1 日。关键节点用实心点标出。</p>
  </a>
  <a class="card" href="letters.html">
    <div class="k">Letters</div><h3>致股东信全文 1977—2024</h3>
    <p>四十八封，55.7 万词已入库，可搜、可定位到段。</p>
  </a>
  <a class="card" href="partner.html">
    <div class="k">Partnership</div><h3>合伙事业信件 1957—1970</h3>
    <p>二十三封，7.5 万词。二十六岁到四十岁写给合伙人的私信，比致股东信更早。</p>
  </a>
  <a class="card" href="curated.html">
    <div class="k">Reading Path</div><h3>导读 32 段</h3>
    <p>63 万词里真正改变判断的那些段。每条定位到年份和段号，摘句直接取自原文。</p>
  </a>
  <a class="card" href="cases.html">
    <div class="k">Decisions</div><h3>决策档案 12 例</h3>
    <p>喜诗、可乐、所罗门、BNSF、比亚迪、日本商社——每一笔背后的判断逻辑。</p>
  </a>
  <a class="card" href="quotes.html">
    <div class="k">Misattributed</div><h3>8 条不是他说的</h3>
    <p>「复利是世界第八大奇迹」不是他，「睡后收入」也不是。在来源说明页。</p>
  </a>
  <a class="card" href="about.html">
    <div class="k">Method</div><h3>证据分级说明</h3>
    <p>为什么同一句话，有的标 A 有的标 B；哪些数字两周内还会变。</p>
  </a>
</div>

<h2 class="sec">今日一条</h2>
<p class="sec-note">随机抽，刷新会换。</p>
<div id="daily"></div>
<script>
document.addEventListener('DOMContentLoaded',function(){
  var pool=["价格是你付出的，价值是你得到的。|2008 年致股东信",
  "只有当潮水退去，你才知道谁在裸泳。|1992 年致股东信",
  "时间是好生意的朋友，是平庸生意的敌人。|1989 年致股东信",
  "我们不为「动作」付钱，只为「做对」付钱。|1998 年股东大会",
  "用合理的价格买一家伟大的公司，远胜于用极好的价格买一家普通的公司。|1989 年致股东信",
  "如果你不愿意持有一只股票十年，那就连十分钟都不要持有。|1996 年致股东信"];
  var pick=pool[Math.floor(Math.random()*pool.length)].split('|');
  document.getElementById('daily').innerHTML='<div class="q"><div class="cn">'+pick[0]+'</div><div class="src"><span class="lv lvA">A</span>'+pick[1]+'</div></div>';
});
</script>
"""
    return page("首页", "index.html", body)

def build_quotes():
    cards = []
    for cn, en, src, lv, th in QUOTES:
        cards.append(f"""<div class="q" data-theme="{th}">
  <div class="cn">{html.escape(cn)}</div>
  <div class="en">{html.escape(en)}</div>
  <div class="src"><span class="lv lv{lv}">{lv} 级</span>{html.escape(src)}</div>
</div>""")
    chips = '<button class="chip on" data-theme="all">全部</button>' + "".join(
        f'<button class="chip" data-theme="{k}">{v}</button>' for k,v in THEMES.items())
    body = f"""
<h2 class="sec">语录 · 39 条</h2>
<p class="sec-note">中文为译述，英文保留原句以便核对。<span id="count" style="color:var(--accent)">39 条</span>　A 级＝有一次文献，B 级＝可靠二手转述。</p>
<div class="filters">{chips}</div>
<input id="kw" class="searchbox" placeholder="搜关键词，比如「安全边际」「潮水」「桥牌」">
{"".join(cards)}

<h2 class="sec" style="margin-top:44px">存疑区 · 8 条不是他的原话</h2>
<p class="sec-note">判断标准很简单：找不到一次文献，就不算他的原话。中文互联网上大量「巴菲特说」属于此类。</p>
<div class="doubt">
{''.join(f'<div class="d-item"><b>{html.escape(a)}</b><div class="why">{html.escape(b)}</div></div>' for a,b in DOUBTS)}
</div>
"""
    return page("语录", "quotes.html", body)

def build_timeline():
    items = []
    for y, t, key in TIMELINE:
        items.append(f'<div class="tl-item{" key" if key else ""}"><div class="tl-y">{y}</div><div class="tl-t">{html.escape(t)}</div></div>')
    body = f"""
<h2 class="sec">时间线 · 1930—2026</h2>
<p class="sec-note">只收可核实节点。实心点＝关键转折。早期金额按当年美元计，不做通胀换算。</p>
<div class="tl">{"".join(items)}</div>
"""
    return page("时间线", "timeline.html", body)

def build_letters():
    docs = load_corpus()
    yrs, have = [], 0
    for y, url, note, is_html in letters():
        cls = "yr hot" if y in LETTER_NOTE else "yr"
        d = docs.get(y)
        if d:
            have += 1
            yrs.append(f'<a class="{cls}" href="letter/{y}.html"><b>{y}</b>'
                       f'<span>站内全文 · {len(d["paragraphs"])} 段</span></a>')
        else:
            yrs.append(f'<a class="{cls}" href="{url}" target="_blank" rel="noopener">'
                       f'<b>{y}</b><span>官网原件</span></a>')
    notes = "".join(f'<div class="d-item"><b>{y}</b><div class="why">{html.escape(n)}</div></div>'
                    for y, n in sorted(LETTER_NOTE.items()))
    paras = sum(len(d["paragraphs"]) for d in docs.values())
    words = sum(sum(len(p["text"].split()) for p in d["paragraphs"]) for d in docs.values())
    body = f"""
<h2 class="sec">致股东信 · 1977—2024</h2>
<p class="sec-note">四十八封，{have} 封已全文入库（{paras:,} 段 / {words:,} 词），可在站内直接读、直接搜、直接定位到段。原件仍是伯克希尔官网。</p>

<div class="sbox">
  <input id="q0" type="search" placeholder="在 55 万词原文里搜一句，例如 swimming naked / circle of competence">
  <button onclick="location.href='search.html?q='+encodeURIComponent(document.getElementById('q0').value)">检索</button>
</div>
<p class="shint">索引为英文原文倒排，按词检索，多个词用空格（同时命中同一段才算）。点年份进站内全文。</p>

<div class="years">{"".join(yrs)}</div>

<h2 class="sec" style="margin-top:44px">几封值得先读</h2>
<p class="sec-note">不是排名，是「读这一封能省下读十封」的几处。</p>
<div class="doubt">{notes}</div>

<h2 class="sec" style="margin-top:44px">说明</h2>
<p class="sec-note">官网索引止于 2024 年。2025 年 11 月的感恩节告别信为单独发布的公开信，不在该索引内，故本页未列。1965—1976 年的早期信件见官方汇编本或坎宁安编《巴菲特致股东的信》。<br>
1977—2003 年原件为 HTML（1998—2002 另有 PDF 版），2004 年起为官方 PDF；本站正文由原件机器抽取后分段编号，保留原句，不改写、不删节。</p>
"""
    return page("致股东信", "letters.html", body)


def build_letter_pages():
    """每封信一页，段落带 id，锚点规范 ?y=1989#p199。"""
    docs = load_corpus()
    os.makedirs(os.path.join(SITE, "letter"), exist_ok=True)
    years = sorted(docs)
    pages = []
    for i, y in enumerate(years):
        d = docs[y]
        prev = years[i - 1] if i > 0 else None
        nxt = years[i + 1] if i + 1 < len(years) else None
        paras = "".join(
            f'<p id="{p["id"]}"><span class="pn">{p["id"]}</span>{html.escape(p["text"])}</p>'
            for p in d["paragraphs"])
        words = sum(len(p["text"].split()) for p in d["paragraphs"])
        navl = (f'<a href="{prev}.html">← {prev}</a>' if prev else '<span></span>')
        navr = (f'<a href="{nxt}.html">{nxt} →</a>' if nxt else '<span></span>')
        body = f"""
<div class="lt-bar">
  <div><span class="lt-meta">{y} 年度致股东信 · {len(d["paragraphs"])} 段 · {words:,} 词 ·
  <a href="{d["url"]}" target="_blank" rel="noopener">官网原件（{d.get("format","html").upper()}）</a>
  · <a href="../letters.html">全部年份</a></span></div>
  <div class="lt-meta"><a href="../search.html">全文检索</a></div>
</div>
<article class="lt-body">
{paras}
</article>
<div class="lt-nav">{navl}<a href="../letters.html">返回年份索引</a>{navr}</div>
"""
        pages.append((f"letter/{y}.html", page(f"{y} 致股东信", "letters.html", body, root="../")))
    return pages


PARTNER_NOTE = {
    "19610700": "第一篇半年度信。解释为什么改成一年写给两次——「一年太短，半年更不可靠」",
    "19620124": "业绩三分类首次系统表述：generals / work-outs / controls，是后来所有分类法的源头",
    "19631106": "短函。谈合伙协议修订与「不要用短期业绩判断我」",
    "19650118": "复利表与「十年视角」。他在这里第一次把「相对道指」写成正式目标",
    "19670125": "「规模是业绩的敌人」最早的系统表述，为后来的合伙解散埋下伏笔",
    "19680124": "最长的一封（12,329 词）。谈控股企业、DRC 与伯克希尔的持股安排",
    "19691226": "最后一封。清算分配方案，以及「我无法承诺未来还能找到足够的机会」",
}


def fmt_pid(i):
    """1957Y → 1957 年；19620124 → 1962-01-24；19610700 → 1961-07。"""
    if i.endswith("Y"):
        return i[:4] + " 年"
    if len(i) >= 8 and i[:8].isdigit():
        y, mo, d = i[:4], i[4:6], i[6:8]
        return f"{y}-{mo}" if d == "00" else f"{y}-{mo}-{d}"
    return i


def build_partner():
    docs = load_partner()
    ids = sorted(docs)
    rows, total_p, total_w = [], 0, 0
    for i in ids:
        d = docs[i]
        w = sum(len(p["text"].split()) for p in d["paragraphs"])
        total_p += len(d["paragraphs"])
        total_w += w
        note = PARTNER_NOTE.get(i)
        note_html = f'<span class="plnote">{html.escape(note)}</span>' if note else ""
        rows.append(
            f'<a class="pl" href="partner/{i}.html"><b>{html.escape(d.get("label") or i)}</b>'
            f'<span>{fmt_pid(i)} · {len(d["paragraphs"])} 段 · {w:,} 词</span>{note_html}</a>')
    body = f"""
<h2 class="sec">合伙事业信件 · 1957—1970</h2>
<p class="sec-note">这批信比致股东信更早、更原始，是二十六岁到四十岁的巴菲特写给有限合伙人的私信。
{len(ids)} 封已全文入库（{total_p:,} 段 / {total_w:,} 词），可与致股东信一起检索。</p>

<div class="sbox">
  <input id="q0" type="search" placeholder="同一套索引里搜，例如 work-out / generals / compounding">
  <button onclick="location.href='search.html?q='+encodeURIComponent(document.getElementById('q0').value)">检索</button>
</div>
<p class="shint">这批信的正文来源不是伯克希尔官网——官网索引从 1977 年开始。见页尾说明。</p>

<div class="plist">{"".join(rows)}</div>

<h2 class="sec" style="margin-top:44px">来源与缺口</h2>
<p class="sec-note">
正文本取自 Internet Archive 藏书 <code>buffett-partnership-letters.pdf</code>（Whitney Tilson 整理本，140 页，2010 年制）。
这批信件当年只寄给有限合伙人，从未由伯克希尔官方汇编出版，因此不存在「官网原件」可比对——这一点与致股东信不同。<br>
此版本缺 1968 年下半年与 1969 年上半年的信（原书即如此），本页也未补写。<b>凡引用请以纸质《巴菲特致股东的信·投资原则篇》或原件影印本复核。</b>
</p>
"""
    return page("合伙人信", "partner.html", body)


def build_partner_pages():
    docs = load_partner()
    os.makedirs(os.path.join(SITE, "partner"), exist_ok=True)
    ids = sorted(docs)
    pages = []
    for i, key in enumerate(ids):
        d = docs[key]
        prev = ids[i - 1] if i > 0 else None
        nxt = ids[i + 1] if i + 1 < len(ids) else None
        paras = "".join(
            f'<p id="{p["id"]}"><span class="pn">{p["id"]}</span>{html.escape(p["text"])}</p>'
            for p in d["paragraphs"])
        words = sum(len(p["text"].split()) for p in d["paragraphs"])
        navl = f'<a href="{prev}.html">← 上一封</a>' if prev else '<span></span>'
        navr = f'<a href="{nxt}.html">下一封 →</a>' if nxt else '<span></span>'
        body = f"""
<div class="lt-bar">
  <div><span class="lt-meta">{html.escape(d.get("label") or key)} · 文中日期 {key} ·
  {len(d["paragraphs"])} 段 · {words:,} 词 · <a href="../partner.html">全部信件</a></span></div>
  <div class="lt-meta"><a href="../search.html">全文检索</a></div>
</div>
<article class="lt-body">
{paras}
</article>
<div class="lt-nav">{navl}<a href="../partner.html">返回列表</a>{navr}</div>
"""
        pages.append((f"partner/{key}.html",
                      page(d.get("label") or key, "partner.html", body, root="../")))
    return pages


CURATED = os.path.join(BASE, "curated.json")


def load_curated():
    if not os.path.exists(CURATED):
        return {"groups": []}
    return json.load(open(CURATED, encoding="utf-8"))


def pick_sentence(text, anchor):
    """从段落里取出含 anchor 的那一句；anchor 必须原样存在，找不到就报错。"""
    low, a = text.lower(), anchor.lower()
    i = low.find(a)
    if i < 0:
        raise ValueError(f"anchor 未命中：{anchor!r}")
    start = low.rfind(". ", 0, i)
    start = 0 if start < 0 else start + 2
    end = low.find(". ", i)
    end = len(text) if end < 0 else end + 1
    s = text[start:end].strip()
    if len(s) > 380:
        pad = (380 - len(anchor)) // 2
        s0 = max(0, i - pad)
        s1 = min(len(text), i + len(anchor) + pad)
        s = ("…" if s0 > 0 else "") + text[s0:s1].strip() + ("…" if s1 < len(text) else "")
    return s


def build_curated():
    cur = load_curated()
    letters = load_corpus()
    partner = load_partner()
    n = 0
    blocks, errors = [], []
    for gi, g in enumerate(cur.get("groups", []), 1):
        items = []
        for it in g["items"]:
            n += 1
            src = letters.get(int(it["key"])) if it["kind"] == "letter" else partner.get(it["key"])
            if not src:
                errors.append(f"{it['kind']}:{it['key']} 语料缺失")
                continue
            para = next((p for p in src["paragraphs"] if p["id"] == it["pid"]), None)
            if not para:
                errors.append(f"{it['kind']}:{it['key']} 无段落 {it['pid']}")
                continue
            try:
                quote = pick_sentence(para["text"], it["anchor"])
            except ValueError as e:
                errors.append(f"{it['kind']}:{it['key']} {it['pid']} {e}")
                continue
            href = (f"letter/{it['key']}.html#{it['pid']}" if it["kind"] == "letter"
                    else f"partner/{it['key']}.html#{it['pid']}")
            if it["kind"] == "letter":
                where = f"{it['key']} 年致股东信 · {it['pid']}"
            else:
                where = f"{partner[it['key']].get('label') or it['key']} · {it['key']} · {it['pid']}"
            items.append(f"""<div class="ci">
  <div class="ci-t"><span class="no">{n:02d}</span>{html.escape(it['title'])}</div>
  <div class="ci-w">{html.escape(it['why'])}</div>
  <div class="ci-q">“{html.escape(quote)}”</div>
  <div class="ci-s"><a href="{href}">→ {html.escape(where)}</a></div>
</div>""")
        if items:
            blocks.append(f"""<section class="cg">
<div class="cg-h"><h3>{html.escape(g['title'])}</h3><p>{html.escape(g['sub'])}</p></div>
{"".join(items)}
</section>""")

    if errors:
        print("  !! 导读条目有 " + str(len(errors)) + " 处问题：")
        for e in errors:
            print("     - " + e)

    body = f"""
<h2 class="sec">导读 · {n} 段，从 63 万词里挑出来的</h2>
<p class="sec-note">语料能搜不等于能读。这一页是路径：每条都定位到具体年份和段号，英文摘句由脚本从原文抓取，不是转述。
选录标准只有一条——这一段里有一个判断，换到别处就不成立；泛泛而谈的段落一律不收。</p>
{"".join(blocks)}
<h2 class="sec" style="margin-top:44px">这一页为什么只有 {n} 段</h2>
<p class="sec-note">六十三万词里，真正改变判断的段落不到百段。做全量摘要没有意义——把每一段都缩写一遍，等于把原文又稀释了一遍。
这里选的是「如果只读三十几段，先读这些」。剩下的用全文检索按需调取，不必通读。</p>
"""
    return page("导读", "curated.html", body)


SEARCH_JS = r"""
const state={meta:null,shards:{},docs:{}};
async function loadMeta(){
  if(state.meta) return state.meta;
  const r=await fetch('corpus/index/meta.json'); state.meta=await r.json(); return state.meta;
}
async function getShard(k){
  if(state.shards[k]) return state.shards[k];
  const r=await fetch('corpus/index/'+k+'.json'); const d=await r.json();
  state.shards[k]=d; return d;
}
async function getDoc(path){
  if(state.docs[path]) return state.docs[path];
  const r=await fetch('corpus/'+path); const d=await r.json();
  state.docs[path]=d; return d;
}
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function hl(text,terms){
  let out=esc(text);
  for(const t of terms){
    if(t.length<2) continue;
    try{ out=out.replace(new RegExp('\\b('+t.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+'\\w*)','gi'),'<mark>$1</mark>'); }catch(e){}
  }
  return out;
}
function snippet(text,terms){
  const low=text.toLowerCase();
  let best=-1,bt=null;
  for(const t of terms){ const i=low.indexOf(t); if(i>=0&&(best<0||i<best)){best=i;bt=t;} }
  if(best<0) return text.slice(0,240)+(text.length>240?'…':'');
  const s=Math.max(0,best-110), e=Math.min(text.length,best+bt.length+170);
  return (s>0?'…':'')+text.slice(s,e)+(e<text.length?'…':'');
}
async function run(){
  const qp=new URLSearchParams(location.search).get('q')||'';
  const box=document.getElementById('q'); box.value=qp;
  const res=document.getElementById('res'), hint=document.getElementById('hint');
  if(!qp.trim()){ res.innerHTML=''; return; }
  await loadMeta();
  const stop=new Set(state.meta.stopwords||[]);
  let terms=qp.toLowerCase().split(/\s+/).filter(t=>t.length>1&&!stop.has(t));
  if(!terms.length) terms=qp.toLowerCase().split(/\s+/).filter(t=>t.length>1);
  if(!terms.length){ res.innerHTML='<div class="sempty">至少输入 2 个字符。</div>'; return; }
  res.innerHTML='<div class="sempty">检索中…</div>';
  const groups=[];
  for(const t of terms){
    const key=/^[a-z]/.test(t)?t[0]:'_';
    let data;
    try{ data=await getShard(key); }catch(e){ continue; }
    let posts=data[t]||[];
    if(!posts.length){  // 精确无果才做前缀扩展
      for(const k in data){ if(k.startsWith(t)){ posts=posts.concat(data[k]); } }
    }
    if(posts.length) groups.push({t,posts});
  }
  if(!groups.length){
    res.innerHTML='<div class="sempty">没有命中。试试单个词，或换个拼写（索引只含英文原文）。</div>'; return;
  }
  const dec=p=>{ const i=p.indexOf(':'); return [state.meta.docs[p.slice(0,i)], p.slice(i+1)]; };
  let sets=groups.map(g=>new Set(g.posts));
  let ids=[...sets[0]];
  for(let i=1;i<sets.length;i++) ids=ids.filter(x=>sets[i].has(x));
  let mode='AND';
  if(!ids.length){ // 降级为 OR
    mode='OR'; const all=new Set();
    sets.forEach(s=>s.forEach(x=>all.add(x)));
    ids=[...all];
  }
  hint.textContent = ids.length
    ? `命中 ${ids.length} 段（${mode} 逻辑）· 查询 ${terms.length} 个词`
    : '';
  if(!ids.length){ res.innerHTML='<div class="sempty">没有命中。试试单个词，或换个拼写（索引只含英文原文）。</div>'; return; }
  const rows=[];
  for(const id of ids.slice(0,120)){
    const [info,pn]=dec(id);
    if(!info) continue;
    let doc;
    try{ doc=await getDoc(info.path); }catch(e){ continue; }
    const p=doc.paragraphs.find(x=>x.id==='p'+pn);
    if(!p) continue;
    const base = info.kind==='letter' ? 'letter/'+info.key : 'partner/'+info.key;
    const tag = info.kind==='letter' ? info.key+' 年信' : info.label+'（'+info.key+'）';
    rows.push(`<div class="sres"><div class="sy"><a href="${base}.html#p${pn}">${tag} · p${pn}</a></div>
      <div class="st">${hl(snippet(p.text,terms),terms)}</div></div>`);
  }
  res.innerHTML=rows.join('')||'<div class="sempty">没有可显示的结果。</div>';
}
document.addEventListener('DOMContentLoaded',()=>{
  document.getElementById('go').addEventListener('click',()=>{
    const v=document.getElementById('q').value;
    history.replaceState(null,'','?q='+encodeURIComponent(v)); run();
  });
  document.getElementById('q').addEventListener('keydown',e=>{ if(e.key==='Enter'){ e.preventDefault();
    const v=e.target.value; history.replaceState(null,'','?q='+encodeURIComponent(v)); run(); }});
  run();
});
"""


def build_search():
    docs = load_corpus()
    part = load_partner()
    paras = sum(len(d["paragraphs"]) for d in docs.values()) + \
            sum(len(d["paragraphs"]) for d in part.values())
    words = sum(sum(len(p["text"].split()) for p in d["paragraphs"]) for d in docs.values()) + \
            sum(sum(len(p["text"].split()) for p in d["paragraphs"]) for d in part.values())
    nd = len(docs) + len(part)
    body = f"""
<h2 class="sec">全文检索 · {nd} 封 / {paras:,} 段 / {words:,} 词</h2>
<p class="sec-note">检索范围是两批原文的全文：1957—1970 合伙事业信件 {len(part)} 封，1977—2024 致股东信 {len(docs)} 封。命中直接跳到那一段。</p>
<div class="sbox">
  <input id="q" type="search" placeholder="swimming naked / circle of competence / float cost">
  <button id="go">检索</button>
</div>
<p class="shint" id="hint">多词用空格，默认取同时命中的段落；若为 0 则自动放宽为「任一命中」。索引只收英文字母词，中文查询无效。</p>
<div id="res"></div>
<script>{SEARCH_JS}</script>
"""
    return page("全文检索", "search.html", body)


def build_cases():
    rows = "".join(
        f"<tr><td><b>{html.escape(n)}</b></td><td>{html.escape(y)}</td><td>{html.escape(d)}</td>"
        f"<td style='color:var(--ink2)'>{html.escape(k)}</td></tr>" for n,y,d,k in CASES)
    body = f"""
<h2 class="sec">决策档案 · 12 例</h2>
<p class="sec-note">按时间排序。每例只写三件事：买了什么、当时看到了什么、这笔交易在方法论上留下了什么。</p>
<table>
<tr><th style="width:17%">标的</th><th style="width:12%">时间</th><th style="width:47%">做了什么</th><th style="width:24%">留下的东西</th></tr>
{rows}
</table>
<p class="sec-note" style="margin-top:22px">注：喜诗、家具店等早期交易的成交价在不同传记中有出入（含债务口径不同），本表取常见口径，未逐笔复核。</p>
"""
    return page("决策档案", "cases.html", body)

def build_about():
    body = """
<h2 class="sec">这份档案是怎么做的</h2>
<p class="sec-note">三条规矩，比收录多少条更重要。</p>

<div class="doubt">
<div class="d-item"><b>一、金句只收能溯源的</b><div class="why">A 级＝他署名的致股东信、署名文章、书籍、录音录像，或同期一手报道；B 级＝经他配合的传记、在场记者的记录、他授权的汇编，原话可能被润色。查不到一次文献的，一律进存疑区。</div></div>
<div class="d-item"><b>二、时间线只收可核实的</b><div class="why">维基条目顶部现在挂着「本人刚去世、内容正被密集编辑」的告示。讣告类事实（死亡时间、继任安排）已稳定；金额类数字两周内仍可能修订，引用请带「截至 2026-12-02」。</div></div>
<div class="d-item"><b>三、不补写</b><div class="why">资料不足处标「待考」，不猜。死因官方未披露，任何具体病名都是推测；「第一条规则不要亏钱」话是真的，但年份不可考，所以不写年份。</div></div>
</div>

<h2 class="sec" style="margin-top:44px">主要来源</h2>
<div class="doubt">
<div class="d-item"><b>一次文献</b><div class="why">伯克希尔-哈撒韦官网致股东信全文（1977—2024，共 48 封）＋1957—1970 合伙事业信件 23 封，两批合计 <b>71 封 / 10,479 段 / 631,976 词</b>，站内可检索至段、可定位到 <code>?y=1989#p199</code> 与 <code>?p=19620124#p030</code>；《我的慈善承诺》（Giving Pledge，2010）；《The Superinvestors of Graham-and-Doddsville》（1984）。</div></div>
<div class="d-item"><b>语料是怎么来的</b><div class="why">用 <code>corpus/fetch.py</code> 逐封抓官网原件：1977—1997 为 HTML、1998—2002 另有 PDF、2003 起为官方 PDF，机器抽取后按空行分段、逐段编号 p001 起，正文不改写不删节。1977 年前（1965—1976）官网无索引，未收。</div></div>
<div class="d-item"><b>检索的边界</b><div class="why">索引只收英文原文的词（17,292 词条 / 252,891 条 posting / 26 个分片），中文查询搜不到；财务表格在抽取时被过滤，只保留叙述正文；PDF 版式复杂处（多栏、图注）可能有断句错位。凡引用请以「官网原件」链接为准。</div></div>
<div class="d-item"><b>二次文献</b><div class="why">英文维基百科「Warren Buffett」（2026-12-02 版，180 余条脚注）；英文维基语录「Warren Buffett」（含 Sourced / Misattributed 分区）；《福布斯》《财富》《商业周刊》《纽约时报》《时代》原文转引。</div></div>
<div class="d-item"><b>2026 年逝世相关</b><div class="why">CNBC、BBC、WSJ、NYT、华盛顿邮报、路透社 2026-12-01 讣告；CNBC 2026-11-07 三季度财报报道（营运利润 127.05 亿美元、单季回购 96 亿）。</div></div>
</div>

<h2 class="sec" style="margin-top:44px">已知的资料缺口</h2>
<div class="doubt">
<div class="d-item"><b>① 1965—1976 年的早期信件</b><div class="why">官网索引从 1977 年开始。此前内容需查汇编本或坎宁安版本。</div></div>
<div class="d-item"><b>② 没有访谈语料库</b><div class="why">这份档案的骨架是「信 + 语录 + 决策」，不是「全访谈」。他公开露面数以千计，但目前没有像马斯克那样成规模的中文转写库，因此不做「每场精读」。</div></div>
<div class="d-item"><b>③ 净资产是每日变动的</b><div class="why">1575 亿美元来自 Forbes 实时榜（2026-12-02），第 7 位的排名会随股价波动改变。</div></div>
<div class="d-item"><b>④ 中文译名不统一</b><div class="why">See's 有「喜诗」/「时思」，Berkshire 有「伯克希尔」/「波克夏」，Gen Re 常译「通用再保险」。检索时需并列。</div></div>
</div>
"""
    return page("来源说明", "about.html", body)

# ---------------------------------------------------------------- 输出

def main():
    os.makedirs(os.path.join(SITE, "assets"), exist_ok=True)
    open(os.path.join(SITE, "assets/style.css"), "w", encoding="utf-8").write(CSS)
    open(os.path.join(SITE, "assets/app.js"), "w", encoding="utf-8").write(JS)

    # 把段落库同步到站内，供检索页按需读取
    for kind, d, src in (("letters", load_corpus(), CORPUS_DIR),
                         ("partner", load_partner(), PARTNER_DIR)):
        dst = os.path.join(SITE, "corpus", kind)
        os.makedirs(dst, exist_ok=True)
        for k in d:
            shutil.copyfile(os.path.join(src, f"{k}.json"), os.path.join(dst, f"{k}.json"))
    pages = {
        "index.html": build_index(), "quotes.html": build_quotes(),
        "timeline.html": build_timeline(), "letters.html": build_letters(),
        "partner.html": build_partner(),
        "curated.html": build_curated(),
        "search.html": build_search(),
        "cases.html": build_cases(), "about.html": build_about(),
    }
    # 信件全文页（site/letter/YYYY.html、site/partner/ID.html）
    letter_pages = build_letter_pages() + build_partner_pages()
    for name, content in letter_pages:
        p = os.path.join(SITE, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf-8").write(content)
    for name, content in pages.items():
        open(os.path.join(SITE, name), "w", encoding="utf-8").write(content)
        print("wrote", name, len(content), "bytes")
    print("\n总金句", len(QUOTES), "｜时间线", len(TIMELINE), "｜案例", len(CASES),
          "｜致股东信", len(letters()), "｜合伙信", len(load_partner()))

if __name__ == "__main__":
    main()
