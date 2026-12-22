# AIトレンド朝刊 投稿済みの記録の自動補完 ver1.0 (2026-12-22) 自動投稿の実行に push の権限が無く、記録だけ抜けるため、下書きを作るとき（build_posts.py）に note の公開記事一覧から埋める
# 使い方: python3 tools/sync_posted.py --repo <リポジトリのdir> [--days 14]
#   記録の無い下書きのうち、公開日とタイトルが両方一致する note があるものだけに note_url を書く。Facebook に出したかは分からないので書かない
import argparse, glob, json, os, re, unicodedata, urllib.request
from datetime import datetime, timezone, timedelta

API = "https://note.com/api/v2/creators/infosuccess_jp/contents?kind=note&page={}"
JST = timezone(timedelta(hours=9))


def norm(s):
    return re.sub(r"\s+", "", unicodedata.normalize("NFKC", s or ""))


def fetch(pages=3):
    out = []
    for p in range(1, pages + 1):
        req = urllib.request.Request(API.format(p), headers={"User-Agent": "Mozilla/5.0"})
        d = json.load(urllib.request.urlopen(req, timeout=20))["data"]
        out += d["contents"]
        if d.get("isLastPage"):
            break
    return out


def sync(repo, days=14, notes=None):
    since = (datetime.now(JST) - timedelta(days=days)).strftime("%Y-%m-%d")
    todo = []
    for f in sorted(glob.glob(os.path.join(repo, "data", "posts", "????-??-??.json"))):
        D = os.path.basename(f)[:10]
        P = json.load(open(f, encoding="utf-8"))
        if D >= since and (P.get("note") or {}).get("title") and not (P.get("posted") or {}).get("note_url"):
            todo.append((D, f, P))
    if not todo:
        return []
    notes = fetch() if notes is None else notes
    done = []
    for D, f, P in todo:
        hit = [n for n in notes if n["publishAt"][:10] == D and norm(n["name"]) == norm(P["note"]["title"])]
        if len(hit) != 1:
            continue
        posted = dict(P.get("posted") or {})
        posted["note_url"] = "https://note.com/infosuccess_jp/n/" + hit[0]["key"]
        posted["at"] = hit[0]["publishAt"][:16] + "+09:00"
        P["posted"] = posted
        json.dump(P, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        done.append(D)
    return done


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--days", type=int, default=14)
    a = ap.parse_args()
    print("補完:", "、".join(sync(a.repo, a.days)) or "なし")
