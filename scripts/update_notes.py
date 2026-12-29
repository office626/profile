"""note（note.com/office626）の新着記事を取得し、notes.json とトップページの記事欄を更新する。

取得できなかったときは何も変えずに終わる（前回の内容を残す）。
--local を付けると、取得せずに notes.json の内容だけでトップページを作り直す。
"""
import html
import json
import pathlib
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime

FEED = "https://note.com/office626/rss"
COUNT = 6
DATA = pathlib.Path("notes.json")
PAGE = pathlib.Path("docs/index.html")
START, END = "<!-- NOTE:START -->", "<!-- NOTE:END -->"
MEDIA = "{http://search.yahoo.com/mrss/}thumbnail"


def fetch():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0 (profile site updater)"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=30).read())
    notes = []
    for it in root.iter("item"):
        url = (it.findtext("link") or "").strip()
        thumb = it.find(MEDIA)
        image = ((thumb.text or thumb.get("url") or "") if thumb is not None else "").strip()
        if not url.startswith("https://note.com/office626/n/"):
            continue
        if not image.startswith("https://assets.st-note.com/"):
            image = ""
        day = parsedate_to_datetime(it.findtext("pubDate")).date().isoformat()
        notes.append({"title": it.findtext("title").strip(), "url": url, "date": day, "image": image})
    notes.sort(key=lambda n: n["date"], reverse=True)
    return notes[:COUNT]


def render(notes):
    e = html.escape
    out = ""
    for n in notes:
        y, m, d = (int(v) for v in n["date"].split("-"))
        img = f'<img src="{e(n["image"])}" alt="" loading="lazy" width="800" height="418">' if n["image"] else "<i></i>"
        out += f'<li><a href="{e(n["url"])}" target="_blank" rel="noopener">{img}<span>{y}年{m}月{d}日</span><b>{e(n["title"])}</b></a></li>\n'
    return out


def main():
    if "--local" in sys.argv:
        notes = json.loads(DATA.read_text(encoding="utf-8"))
    else:
        try:
            notes = fetch()
        except Exception as err:  # noqa: BLE001 取得の失敗でサイトの生成を止めない
            print(f"::warning::noteの新着を取得できませんでした: {err}")
            return
        if not notes:
            print("::warning::noteの記事が0件でした。前回の内容を残します。")
            return
        DATA.write_text(json.dumps(notes, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    page = PAGE.read_text(encoding="utf-8")
    block = f"{START}\n{render(notes)}{END}"
    page, n = re.subn(re.escape(START) + ".*?" + re.escape(END), lambda _: block, page, flags=re.S)
    if n != 1:
        sys.exit("トップページに記事欄の目印がありません。")
    PAGE.write_text(page, encoding="utf-8")
    print(f"noteの記事 {len(notes)}件（最新：{notes[0]['date']}）")


if __name__ == "__main__":
    main()
