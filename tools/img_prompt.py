# AIトレンド朝刊 画像の指示文 ver1.5 (2026-11-30) 4コマの見出し画像はロゴを入れず、帯と4コマで全面を使い、文字を大きくした。ver1.4 (2026-11-30) 見出し画像を「ニュースの帯＋4コマ」の型にした（eyecatch の style が "4koma"）。ver1.3 (2026-11-23) note の図解（figs）を縦長にし、文字の大きさを横幅で決めた（スマホで小さすぎたため）。下書きの images から、ChatGPT に送る指示文（見出し画像・図解）を作る
# 使い方:
#   python3 tools/img_prompt.py --date YYYY-MM-DD --repo <リポジトリのdir> --which eyecatch|fig1|fig2|xfig [--json]
#   --json を付けると、JavaScript にそのまま渡せる JSON 文字列で出す
#   --list で、その日に作る画像の一覧（which・置き場所・alt）を出す
# 下書きの images の形（tools/build_posts.py が検査する）:
#   "images": {
#     "eyecatch": {"style": "4koma", "head": "帯の見出し（何が新しく出たか）", "badge": "黄色のバッジ（読者に一番うれしい点）",
#                  "panels": [{"cap": "コマの上の言葉", "scene": "コマの絵（言葉で）"}, ...4つ]},
#     （見出し画像は月〜土・日曜ともこの型。次の古い型は 2026-11-30 より前の下書きを読むためだけに残す）
#     "eyecatch": {"head1": "主見出し1行目", "head2": "主見出し2行目", "blue": "青にする語",
#                  "sub": "サブコピー", "labels": ["右の図のラベル", ...], "struct": "右の図の構成（言葉で）"},
#     "figs": [{"id": "fig1", "after": "## 今週の5本", "title": "図のタイトル", "texts": ["図の中の文言", ...],
#               "note": "図の下の補足1行", "struct": "図の構成（言葉で）", "alt": "図が示す内容"}],
#     （figs は日曜の週1まとめだけ。月〜土は eyecatch（X の朝の1本の画像）と xfig だけ）
#     "xfig": {同じ形（after は不要）。X の昼の1本に付ける図}
#   }
# 共通の決まり（色・書体・文字の大きさ・禁止事項）はこのファイルにまとめて持つ。指示文の型を変えるときはここを直す。
import argparse, json, os, re

PALETTE = "背景 #FCF9F7（生成り）、濃紺 #00243F、青 #0B629E、淡いブルー #E7EDF2、罫線 #E0DDD6 の5色だけ"

RULES = f"""【守ること】
・{{shape}}で1枚だけ作る
・色は {PALETTE}。ほかの色（黄・緑・赤・オレンジ）を使わない
・フラットなビジネス系のインフォグラフィック。グラデーション・影・角丸・3D・写真・人物・手描き風の線・効果線・キラキラした装飾を使わない
・書体は極太のゴシック体だけ。丸ゴシック・明朝体・手書き風の書体を使わない
・上の【文言】に書いた文字だけを一字一句そのまま入れる。それ以外の文字・英語の飾り文字・数字・パーセント・金額・グラフの数値を入れない（指定した文言に含まれる英字と数字は入れてよい）
・実在の企業のロゴやマーク、実在のサービスの画面を描かない。架空のロゴも作らない
・最も小さい文字でも{{minsize}}の大きさにする（スマホで縮めても読めるように）
・アイコンは単色で、線の太さをそろえる
・外側に広い余白を作らない。上下左右の端から画像の5%ほどの余白で、全体を大きく使う
・文字が枠からはみ出さないようにする。入りきらないときは2行にする"""
COMMON = RULES.replace("{shape}", "横長（1536×1024）").replace("{minsize}", "画像の高さの5%以上")
# note の本文の図（figs）。スマホでは横幅に合わせて縮むので、縦長にして文字の大きさを横幅で決める
COMMON_NOTE = RULES.replace("{shape}", "縦長（1024×1536）").replace("{minsize}", "画像の横幅の5%以上")


def q(s):
    return f"「{s}」"


def eyecatch4(e):
    """見出し画像「ニュースの帯＋4コマ」（2026-11-30 高崎さんが了承した見本 note_eyecatch_news4koma_sample_ver1.0 の型）"""
    ps = e["panels"]
    scenes = "\n".join(f"・{i + 1}コマ目：{p['scene']}。言葉{q(p['cap'])}" for i, p in enumerate(ps))
    words = "\n".join(f"・{w}" for w in ["AIニュース解説", e["head"], e["badge"]] + [p["cap"] for p in ps])
    return f"""note記事の見出し画像を作ってください。この記事は「新しく出たAIのニュースの解説」です。ひと目で「新しいニュースの話だ」と分かり、さらに「何ができるのか」が4コマで分かる画像にしたい。スマホの記事一覧で小さく表示されても読めることを一番に考えてください。

【テイスト】4コマ漫画風。白い背景、黒い太めの線。色は紺 #00243F と青 #0B629E を中心に、黄色を少し。ニュースらしさを出すため、上部の帯の札だけ赤 #D62828 を使ってよい。絵はシンプルにし、細かい描き込みや小さな飾りを減らす（1コマに描くものは2〜3個まで）。

【構図（上から順に。上下の余白は少なく、画像全体を使う）】
1. 上部（高さの約3割）：ニュースの見出しの帯。左端に赤い札「AIニュース解説」。その右に一番大きな見出し{q(e['head'])}。右端に黄色の丸いバッジ{q(e['badge'])}。見出しは画像の高さの12%以上の大きさの極太ゴシックで1行に。
2. 下部（高さの約7割）：左から右へ4コマを同じ大きさで並べる。各コマの上に短い言葉（画像の高さの7%以上の太いゴシック。白地か淡い色の上に紺の文字で、くっきり読めるように）。
{scenes}

【入れる文字（この7つだけ。一字一句このとおり）】
{words}

【共通の決まり】
・横長 1280×670（横:縦＝約1.91:1）で1枚だけ
・上の7つ以外の文字・英語・数字・会社のロゴ・実在のアプリのアイコンは描かない
・文字は日本語のゴシック体で太く、大きく。文字の上に絵を重ねない
・写真風にはしない。実在の人物・キャラクターに似せない"""


def eyecatch(e):
    if e.get("style") == "4koma":
        return eyecatch4(e)
    labels = "\n".join(f"・右の図のラベル：{q(x)}" for x in e.get("labels") or [])
    return f"""記事・投稿の見出し画像を1枚作ってください。

【文言】
・左上の小さな札（濃紺の塗りに白文字）：「AIニュース解説」
・主見出し1行目：{q(e['head1'])}
・主見出し2行目：{q(e['head2'])}
・サブコピー：{q(e['sub'])}
{labels}

【構成】
・左半分：上から、札、主見出し（極太ゴシック・2行・濃紺。{q(e['blue'])}の部分だけ青 #0B629E）、サブコピー（濃紺の横長の帯に白文字・1行。文字が帯からはみ出したり、重なって欠けたりしないこと）
・右半分：{e['struct']}。右の図は3〜5個の要素で、ラベルは箱や札の中に大きく入れる
・主見出しが一番大きく、遠くからでも読めること
・左下の角（横幅の35%・高さの13%ほど）には何も置かず、背景色のまま空けておく（あとで社名とロゴを入れるため）

{COMMON}"""


def figure(f):
    note = bool(f.get("after"))  # note の本文の図は縦長
    size = "画像の横幅の7%以上" if note else "画像の高さの6%以上"
    common = COMMON_NOTE if note else COMMON
    texts = "\n".join(f"・{x}" for x in f.get("texts") or [])
    return f"""記事に載せる図解を1枚作ってください。

この図で伝えること：{f['title']}

【文言】
・タイトル：{q(f['title'])}
{texts}
・補足：{q(f['note'])}

【構成】
・左上にタイトル（濃紺・極太ゴシック）
・{f['struct']}
・箱や札の中は文字だけにし、{size}の大きさで入れる。入りきらなければ2行にし、1文字だけが次の行に残らないよう、言葉の切れ目で改行する
・左下に補足を1行（青 #0B629E の極太ゴシックの文字だけ。注意のアイコンや記号を付けない）。下端に画像の高さの5%ほどの余白

{common}"""


def load(repo, date):
    P = json.load(open(os.path.join(repo, "data", "posts", f"{date}.json"), encoding="utf-8"))
    return P.get("images") or {}


def items(img):
    out = []
    if img.get("eyecatch"):
        out.append(("eyecatch", "X の朝の1本（日曜は週1まとめの note の見出し画像も）", "見出し"))
    for f in img.get("figs") or []:
        out.append((f["id"], f"note の「{f['after'][3:]}」の下", f.get("alt", "")))
    if img.get("xfig"):
        out.append(("xfig", "X の昼の1本（12:15）", img["xfig"].get("alt", "")))
    return out


def prompt(img, which):
    if which == "eyecatch":
        return eyecatch(img["eyecatch"])
    if which == "xfig":
        return figure(img["xfig"])
    for f in img.get("figs") or []:
        if f["id"] == which:
            return figure(f)
    raise SystemExit(f"NG: {which} がこの日の images にありません")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--which")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    img = load(a.repo, a.date)
    if a.list or not a.which:
        for w, place, alt in items(img):
            print(f"{w}\t{place}\t{alt}")
    else:
        t = prompt(img, a.which)
        print(json.dumps(t, ensure_ascii=False) if a.json else t)
