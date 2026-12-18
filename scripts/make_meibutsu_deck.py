#!/usr/bin/env python3
"""Builds 日本::名物 – Regional Food: two famous dishes per prefecture.
Card 1 (all notes): dish -> prefecture. Card 2 (one flagship dish per prefecture): prefecture -> dish.
Dry run by default; --apply creates the note type, deck and notes."""
import json, sys, urllib.request

def ac(action, **params):
    r = json.load(urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:8765", json.dumps({"action": action, "version": 6, "params": params}).encode()), timeout=60))
    if r["error"]:
        raise SystemExit(f"{action}: {r['error']}")
    return r["result"]

MODEL, DECK, LIKE = "Japan Regional Food", "日本::名物 – Regional Food", "日本::Japanese Prefectures"
REGION = {}
for region, prefs in {
    "北海道": "北海道", "東北": "青森県 岩手県 宮城県 秋田県 山形県 福島県",
    "関東": "茨城県 栃木県 群馬県 埼玉県 千葉県 東京都 神奈川県",
    "中部": "新潟県 富山県 石川県 福井県 山梨県 長野県 岐阜県 静岡県 愛知県",
    "近畿": "三重県 滋賀県 京都府 大阪府 兵庫県 奈良県 和歌山県",
    "中国": "鳥取県 島根県 岡山県 広島県 山口県", "四国": "徳島県 香川県 愛媛県 高知県",
    "九州・沖縄": "福岡県 佐賀県 長崎県 熊本県 大分県 宮崎県 鹿児島県 沖縄県",
}.items():
    for p in prefs.split():
        REGION[p] = region

# prefecture, reading, [(dish, reading, description)]  -- the first dish is the flagship
DATA = [
 ("北海道", "ほっかいどう", [
  ("ジンギスカン", "じんぎすかん", "Mutton or lamb grilled on a domed skillet, named after Genghis Khan."),
  ("スープカレー", "すーぷかれー", "Sapporo soup curry: thin, spicy broth with big pieces of chicken and vegetables.")]),
 ("青森県", "あおもりけん", [
  ("せんべい汁", "せんべいじる", "Hachinohe soup with pieces of a special rice cracker (nanbu senbei) simmered in it."),
  ("いちご煮", "いちごに", "Hachinohe clear soup of sea urchin and abalone; the urchin looks like wild strawberries.")]),
 ("岩手県", "いわてけん", [
  ("わんこそば", "わんこそば", "Morioka: small bowls of soba refilled nonstop until you put the lid on your bowl."),
  ("盛岡冷麺", "もりおかれいめん", "Chewy cold noodles in beef broth, from Korean naengmyeon.")]),
 ("宮城県", "みやぎけん", [
  ("牛たん焼き", "ぎゅうたんやき", "Sendai grilled beef tongue, served with barley rice and oxtail soup."),
  ("ずんだ餅", "ずんだもち", "Mochi covered in sweet mashed edamame paste.")]),
 ("秋田県", "あきたけん", [
  ("きりたんぽ鍋", "きりたんぽなべ", "Hot pot with grilled sticks of pounded rice, chicken and burdock."),
  ("稲庭うどん", "いなにわうどん", "Thin, smooth hand-stretched udon; one of Japan's three great udon.")]),
 ("山形県", "やまがたけん", [
  ("芋煮", "いもに", "Taro and beef stew, cooked outdoors at autumn 芋煮会 gatherings by the river."),
  ("玉こんにゃく", "たまこんにゃく", "Konnyaku balls simmered in soy sauce, sold on skewers.")]),
 ("福島県", "ふくしまけん", [
  ("喜多方ラーメン", "きたかたらーめん", "Thick, flat, curly noodles in soy-sauce pork broth; one of Japan's three great ramen."),
  ("こづゆ", "こづゆ", "Aizu celebration soup of dried scallop, taro and vegetables.")]),
 ("茨城県", "いばらきけん", [
  ("納豆", "なっとう", "Fermented soybeans; Mito is the classic home of natto."),
  ("あんこう鍋", "あんこうなべ", "Monkfish hot pot, a winter specialty of the Ibaraki coast.")]),
 ("栃木県", "とちぎけん", [
  ("宇都宮餃子", "うつのみやぎょうざ", "Utsunomiya competes with Hamamatsu for the title of Japan's gyoza capital."),
  ("湯葉", "ゆば", "Tofu skin; Nikko's version is written 湯波.")]),
 ("群馬県", "ぐんまけん", [
  ("焼きまんじゅう", "やきまんじゅう", "Plain steamed buns on a skewer, grilled with a sweet miso glaze."),
  ("水沢うどん", "みずさわうどん", "Firm, glossy udon from Mizusawa near Ikaho; one of Japan's three great udon.")]),
 ("埼玉県", "さいたまけん", [
  ("草加せんべい", "そうかせんべい", "Crunchy soy-sauce rice crackers from Sōka."),
  ("ゼリーフライ", "ぜりーふらい", "Gyōda fritter of okara and potato, no jelly in it; the name comes from 銭 (zeni, coin), its shape.")]),
 ("千葉県", "ちばけん", [
  ("なめろう", "なめろう", "Fishermen's dish: raw horse mackerel or sardine minced with miso, ginger and green onion."),
  ("落花生", "らっかせい", "Peanuts; Chiba grows most of Japan's.")]),
 ("東京都", "とうきょうと", [
  ("もんじゃ焼き", "もんじゃやき", "Runny batter cooked on a griddle and eaten off it with small spatulas; Tsukishima is famous for it."),
  ("深川めし", "ふかがわめし", "Clams and green onion over rice, Edo-era food of the Fukagawa fishermen.")]),
 ("神奈川県", "かながわけん", [
  ("シウマイ", "しうまい", "Kiyōken's Yokohama shumai, written シウマイ instead of シュウマイ."),
  ("海軍カレー", "かいぐんかれー", "Yokosuka navy curry, from the Japanese navy's Friday curry.")]),
 ("新潟県", "にいがたけん", [
  ("へぎそば", "へぎそば", "Soba made with funori seaweed, served in bite-sized bundles on a wooden tray (hegi)."),
  ("タレカツ丼", "たれかつどん", "Thin pork cutlets dipped in sweet soy sauce, over rice.")]),
 ("富山県", "とやまけん", [
  ("ます寿司", "ますずし", "Pressed trout sushi wrapped in bamboo leaves."),
  ("富山ブラック", "とやまぶらっく", "Ramen with very dark soy-sauce broth and lots of black pepper.")]),
 ("石川県", "いしかわけん", [
  ("治部煮", "じぶに", "Kanazawa: floured duck or chicken simmered in sweet dashi with wheat gluten (fu)."),
  ("金沢おでん", "かなざわおでん", "Kanazawa-style oden, with local items like 車麩 and crab.")]),
 ("福井県", "ふくいけん", [
  ("ソースカツ丼", "そーすかつどん", "Thin cutlets dipped in Worcester-style sauce, over rice."),
  ("越前おろしそば", "えちぜんおろしそば", "Cold soba topped with grated daikon.")]),
 ("山梨県", "やまなしけん", [
  ("ほうとう", "ほうとう", "Flat, thick noodles stewed in miso with pumpkin and vegetables."),
  ("信玄餅", "しんげんもち", "Mochi with kinako and brown sugar syrup, named after Takeda Shingen.")]),
 ("長野県", "ながのけん", [
  ("信州そば", "しんしゅうそば", "Buckwheat soba from Nagano's cool highlands."),
  ("おやき", "おやき", "Dumplings filled with vegetables such as nozawana or eggplant.")]),
 ("岐阜県", "ぎふけん", [
  ("朴葉味噌", "ほおばみそ", "Hida: miso grilled on a dried magnolia leaf with leeks and mushrooms."),
  ("鶏ちゃん", "けいちゃん", "Chicken marinated in miso or soy and stir-fried with cabbage.")]),
 ("静岡県", "しずおかけん", [
  ("静岡おでん", "しずおかおでん", "Oden in dark broth, sprinkled with fish powder (dashiko) and aonori."),
  ("富士宮やきそば", "ふじのみややきそば", "Chewy yakisoba with pork crackling (nikukasu) and sardine powder.")]),
 ("愛知県", "あいちけん", [
  ("味噌カツ", "みそかつ", "Pork cutlet with sweet red hatchō miso sauce."),
  ("ひつまぶし", "ひつまぶし", "Grilled eel over rice, eaten three ways: plain, with condiments, then with dashi.")]),
 ("三重県", "みえけん", [
  ("松阪牛", "まつさかうし", "Matsusaka beef, one of Japan's three great wagyu."),
  ("伊勢うどん", "いせうどん", "Very soft, thick udon in a dark, sweet sauce, near Ise Shrine.")]),
 ("滋賀県", "しがけん", [
  ("鮒寿司", "ふなずし", "Fermented crucian carp from Lake Biwa: a strong-smelling ancestor of sushi."),
  ("近江牛", "おうみぎゅう", "Ōmi beef, one of Japan's three great wagyu.")]),
 ("京都府", "きょうとふ", [
  ("八ツ橋", "やつはし", "Cinnamon rice-flour sweets, baked or soft (nama yatsuhashi) with a filling."),
  ("湯豆腐", "ゆどうふ", "Tofu simmered in kombu broth, a classic around Nanzen-ji.")]),
 ("大阪府", "おおさかふ", [
  ("たこ焼き", "たこやき", "Batter balls with octopus inside."),
  ("串カツ", "くしかつ", "Deep-fried skewers; no double-dipping in the shared sauce (Shinsekai).")]),
 ("兵庫県", "ひょうごけん", [
  ("神戸牛", "こうべぎゅう", "Kobe beef, one of Japan's three great wagyu."),
  ("明石焼き", "あかしやき", "Soft, egg-rich takoyaki-like balls dipped in dashi; locally called 玉子焼.")]),
 ("奈良県", "ならけん", [
  ("柿の葉寿司", "かきのはずし", "Mackerel or salmon sushi wrapped in persimmon leaves."),
  ("奈良漬", "ならづけ", "Vegetables pickled in sake lees.")]),
 ("和歌山県", "わかやまけん", [
  ("梅干し", "うめぼし", "Pickled ume; Kishū Nankō plums are the top brand."),
  ("和歌山ラーメン", "わかやまらーめん", "Pork-bone soy ramen, eaten with mackerel sushi (hayazushi) on the side.")]),
 ("鳥取県", "とっとりけん", [
  ("松葉ガニ", "まつばがに", "Snow crab from the Sea of Japan; the same crab is called 越前ガニ in Fukui."),
  ("牛骨ラーメン", "ぎゅうこつらーめん", "Ramen with beef-bone broth, rare elsewhere in Japan.")]),
 ("島根県", "しまねけん", [
  ("出雲そば", "いずもそば", "Dark whole-buckwheat soba served in stacked round lacquer dishes (warigo)."),
  ("しじみ汁", "しじみじる", "Miso soup with small clams from Lake Shinji.")]),
 ("岡山県", "おかやまけん", [
  ("きびだんご", "きびだんご", "Small soft mochi sweets, linked to the Momotarō story."),
  ("デミカツ丼", "でみかつどん", "Cutlet rice bowl with demi-glace sauce.")]),
 ("広島県", "ひろしまけん", [
  ("広島風お好み焼き", "ひろしまふうおこのみやき", "Layered okonomiyaki with noodles, built up on the griddle rather than mixed."),
  ("もみじ饅頭", "もみじまんじゅう", "Maple-leaf-shaped cakes filled with red bean, from Miyajima.")]),
 ("山口県", "やまぐちけん", [
  ("ふぐ", "ふぐ", "Pufferfish; Shimonoseki is Japan's fugu capital and calls it ふく (good luck)."),
  ("瓦そば", "かわらそば", "Green-tea soba served on a hot roof tile with beef and egg.")]),
 ("徳島県", "とくしまけん", [
  ("徳島ラーメン", "とくしまらーめん", "Dark pork-bone soy broth topped with sweet simmered pork and a raw egg."),
  ("祖谷そば", "いやそば", "Rustic, short, thick soba from the Iya valley.")]),
 ("香川県", "かがわけん", [
  ("讃岐うどん", "さぬきうどん", "Firm, chewy udon; Kagawa calls itself the udon prefecture."),
  ("骨付鳥", "ほねつきどり", "Marugame roast chicken leg, spicy and garlicky.")]),
 ("愛媛県", "えひめけん", [
  ("鯛めし", "たいめし", "Sea bream with rice: cooked in the rice (Matsuyama) or raw slices on rice with egg and soy sauce (Uwajima)."),
  ("じゃこ天", "じゃこてん", "Fried fish cake made from small whole fish, bones and all.")]),
 ("高知県", "こうちけん", [
  ("カツオのたたき", "かつおのたたき", "Bonito seared on the outside, traditionally over a straw fire."),
  ("芋けんぴ", "いもけんぴ", "Sugar-coated fried sweet potato sticks.")]),
 ("福岡県", "ふくおかけん", [
  ("博多ラーメン", "はかたらーめん", "Thin noodles in milky tonkotsu broth; order extra noodles with 替え玉."),
  ("明太子", "めんたいこ", "Spicy pollock roe (karashi mentaiko).")]),
 ("佐賀県", "さがけん", [
  ("呼子のイカ", "よぶこのいか", "Yobuko squid served raw while still translucent (活き造り)."),
  ("佐賀牛", "さがぎゅう", "Saga beef, a top wagyu brand.")]),
 ("長崎県", "ながさきけん", [
  ("ちゃんぽん", "ちゃんぽん", "Noodle soup loaded with seafood, pork and vegetables, first made by Chinese cooks in Nagasaki."),
  ("カステラ", "かすてら", "Sponge cake brought by the Portuguese.")]),
 ("熊本県", "くまもとけん", [
  ("馬刺し", "ばさし", "Raw horse meat sashimi."),
  ("辛子れんこん", "からしれんこん", "Lotus root stuffed with mustard miso, battered and fried.")]),
 ("大分県", "おおいたけん", [
  ("とり天", "とりてん", "Chicken tempura dipped in ponzu with mustard."),
  ("関さば", "せきさば", "Line-caught mackerel from the Bungo Channel, good enough to eat raw.")]),
 ("宮崎県", "みやざきけん", [
  ("チキン南蛮", "ちきんなんばん", "Fried chicken dipped in sweet vinegar, topped with tartar sauce."),
  ("冷や汁", "ひやじる", "Cold miso soup with fish, sesame and cucumber, poured over rice.")]),
 ("鹿児島県", "かごしまけん", [
  ("さつま揚げ", "さつまあげ", "Fried fish cakes, named after Satsuma; locally called つけあげ."),
  ("黒豚", "くろぶた", "Kagoshima black Berkshire pork, often eaten as shabu-shabu or tonkatsu.")]),
 ("沖縄県", "おきなわけん", [
  ("ゴーヤーチャンプルー", "ごーやーちゃんぷるー", "Stir-fry of bitter melon, tofu, egg and pork."),
  ("沖縄そば", "おきなわそば", "Wheat noodles in pork and bonito broth, topped with braised pork (soki).")]),
]

FIELDS = ["Dish", "Dish reading", "Description", "Prefecture", "Prefecture reading", "Region", "Flagship", "Also"]
CSS = """.card { font-family: "Hiragino Sans", "Hiragino Kaku Gothic ProN", sans-serif; text-align: center;
  font-size: 20px; color: #222; background: #fafafa; padding: 24px 16px; }
.card.nightMode { color: #eee; background: #2c2c2c; }
.big { font-size: 40px; margin: 12px 0 4px; }
.reading { font-size: 18px; opacity: .6; }
.ask { font-size: 15px; opacity: .5; margin-top: 18px; }
.desc { font-size: 17px; max-width: 560px; margin: 16px auto 0; line-height: 1.5; opacity: .85; }
.also { font-size: 15px; opacity: .6; margin-top: 12px; }
hr { border: none; border-top: 1px solid rgba(128,128,128,.4); margin: 20px 0; }"""
DISH = '<div class="big">{{Dish}}</div>{{#Dish reading}}<div class="reading">{{Dish reading}}</div>{{/Dish reading}}'
PREF = '<div class="big">{{Prefecture}}</div><div class="reading">{{Prefecture reading}} · {{Region}}</div>'
TEMPLATES = [
    {"Name": "Dish → Prefecture",
     "Front": DISH + '<div class="ask">どこの名物？</div>',
     "Back": DISH + '<hr id="answer">' + PREF + '<div class="desc">{{Description}}</div>'},
    {"Name": "Prefecture → Dish",
     "Front": '{{#Flagship}}' + PREF + '<div class="ask">代表的な名物は？</div>{{/Flagship}}',
     "Back": PREF + '<hr id="answer">' + DISH + '<div class="desc">{{Description}}</div>'
             '{{#Also}}<div class="also">ほかに：{{Also}}</div>{{/Also}}'},
]


def has_kanji(s):
    return any("一" <= c <= "鿿" for c in s)


def notes():
    out = []
    for pref, pread, dishes in DATA:
        assert pref in REGION, pref
        for k, (dish, dread, desc) in enumerate(dishes):
            out.append({"deckName": DECK, "modelName": MODEL, "tags": ["名物", "名物::" + REGION[pref]],
                        "options": {"allowDuplicate": False},
                        "fields": {"Dish": dish, "Dish reading": dread if has_kanji(dish) else "",
                                   "Description": desc, "Prefecture": pref, "Prefecture reading": pread,
                                   "Region": REGION[pref], "Flagship": "y" if k == 0 else "",
                                   "Also": "、".join(d for d, _, _ in dishes[1:]) if k == 0 else ""}})
    return out


def main():
    ns = notes()
    print(f"{len(DATA)} prefectures, {len(ns)} notes -> {len(ns) + len(DATA)} cards")
    assert len(DATA) == 47 and len({n['fields']['Dish'] for n in ns}) == len(ns)
    if "--apply" not in sys.argv:
        print("dry run; --apply to create"); return
    if MODEL in ac("modelNames"):
        raise SystemExit(f"note type {MODEL!r} already exists")
    ac("createModel", modelName=MODEL, inOrderFields=FIELDS, css=CSS, isCloze=False, cardTemplates=TEMPLATES)
    ac("createDeck", deck=DECK)
    conf = ac("getDeckConfig", deck=LIKE)
    ac("setDeckConfigId", decks=[DECK], configId=conf["id"])
    res = ac("addNotes", notes=ns)
    print("added", sum(1 for r in res if r), "notes; failed", sum(1 for r in res if not r),
          "| preset", conf["name"], "| cards", len(ac("findCards", query=f'"deck:{DECK}"')))


if __name__ == "__main__":
    main()
