"""Build the reading guides from studies/00-timeline/catalog.tsv. No network needed."""
import argparse
import csv
from dataclasses import dataclass
from datetime import date
import hashlib
from html import escape
from itertools import groupby
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "studies"
TIMELINE = DATA / "00-timeline"
TABLE = TIMELINE / "catalog.tsv"
TOPICS = {
    "01": "極限、長寬與指定回合",
    "02": "構造與下界",
    "03": "上界的局部限制與分支",
    "04": "上界的整數驗證",
    "05": "接縫與倒數幾步",
    "06": "多等一回合",
    "07": "固定斜框與末層分類",
    "08": "研究紀錄",
    "09": "補充構造",
    "10": "固定目標的同步路網與模組",
}
BADGES = {
    "diamond/explore.html": "突破五分之一", "flex/explore.html": "原賽大盤",
    "assembly/acorn/acorn.html": "目前下界", "panes/sieve.html": "目前上界",
    "latch/choices.html": "第 131 顆", "plume/plume.html": "三問找中線",
}


@dataclass(frozen=True)
class Study:
    number: str
    day: str
    slug: str
    topic: str
    prior: list[str]
    summary: str
    title: str

    @property
    def folder(self):
        return DATA / self.slug

    @property
    def label(self):
        return f"{self.number} {self.slug}"

    def link(self, label=None):
        return f"[{label or self.label}](../{self.slug}/README.md)"


def load():
    studies = {}
    last = ""
    with TABLE.open(encoding="utf-8", newline="") as f:
        rows = csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        if next(rows) != "id date slug topic prior summary".split():
            raise ValueError("Unexpected catalog.tsv header")
        for i, (number, day, slug, topic, prior, summary) in enumerate(rows, 1):
            parents = [] if prior == "-" else prior.split(",")
            if not (number == f"{i:03}" and day >= last and day == date.fromisoformat(day).isoformat()
                    and re.fullmatch(r"[a-z][a-z0-9-]*", slug) and slug not in studies
                    and topic in TOPICS and summary.strip() and "|" not in summary
                    and len(set(parents)) == len(parents) and all(p in studies for p in parents)):
                raise ValueError(f"catalog.tsv line {i+1}: check {number} {slug}, date, topic and prior")
            heading = (DATA / slug / "README.md").read_text().splitlines()[0]
            if not heading.startswith("# ") or "|" in heading:
                raise ValueError(f"Invalid heading for {slug}")
            title = heading[2:].removeprefix("糰子大家族｜")
            studies[slug] = Study(number, day, slug, topic, parents, summary, title)
            last = day
    folders = {p.name for p in DATA.iterdir() if p.is_dir() and p != TIMELINE and not p.name.startswith(".")}
    if not studies or folders != studies.keys():
        raise ValueError(f"Unmatched study folders: {folders ^ studies.keys()}")
    return studies


def timeline(studies):
    items = list(studies.values())
    lines = ["# 糰子大家族研究年表", "",
             "[研究首頁](../../README.md) · [選一條路線](../README.md) · [主題索引](../../INDEX.md) · "
             "[待解問題](../../OPEN_PROBLEMS.md) · [參與研究](../../CONTRIBUTING.md)", "",
             f"共 {len(items)} 份紀錄。點編號讀原文，點「建議先讀」回到相關工作。"
             "每篇的左右箭頭按年表排列，跨主題時不表示論證相依。", "",
             "初次公開時，001 至 086 一併匯入。這段年表依早期研究檔、驗證包、工作紀錄與文中引用重建，"
             "日期按臺灣時間歸檔。跨日的 003 按驗證包完成日，036 按首次成果日期。"
             "024–025、055–057、058–059 各為同批工作，先後採編輯順序。", "",
             "編號一經分配就保留。[年表原始資料](catalog.tsv) · [新增一篇的方法](../../CONTRIBUTING.md)"]
    for day, group in groupby(items, key=lambda s: s.day):
        lines += ["", "## " + day, "", "| 編號與文章 | 這一步做了什麼 | 建議先讀 |", "|---|---|---|"]
        for s in group:
            prev = "、".join(studies[p].link(studies[p].number) for p in s.prior) or "—"
            lines.append(f'| <a id="s{s.number}"></a>{s.link()} | {s.summary} | {prev} |')
    return "\n".join(lines) + "\n"


def demos(study):
    """Use the article title for a single demo and each page's own title for a collection."""
    paths = sorted(study.folder.rglob("*.html"))
    for path in paths:
        title = study.title
        if len(paths) > 1:
            match = re.search(r"<title>(.*?)</title>", path.read_text(), re.S)
            if not match:
                raise ValueError(f"Missing demo title in {path}")
            title = re.sub(r"^糰子大家族(?: \d+)?｜|｜糰子大家族 \d+$| · \d+ [a-z]+$", "",
                           match[1].strip())
        yield path, title


def index(items):
    extras = sum(s.topic == "09" for s in items)
    lines = ["# 糰子大家族研究索引", "",
             "[首頁](README.md) · [研究年表](studies/00-timeline/README.md) · [待解問題](OPEN_PROBLEMS.md) · "
             "[重現方式](REPRODUCE.md) · [離線互動圖集](index.html)", "",
             f"共 {len(items)-extras} 篇研究紀錄及 {extras} 份補充構造。各主題內依年表排序。"
             "點編號回到年表，點篇名讀原文，點目錄找程式與資料。文章中的「目前」指該篇寫作時的進度。"]
    for key, name in TOPICS.items():
        lines += ["", f"## {key} {name}", "", "| 編號 | 研究內容 | 目錄 | 附件 |", "|---|---|---|---|"]
        for s in items:
            if s.topic != key:
                continue
            base = f"studies/{s.slug}"
            files = [f"[圖解]({base}/{path.name})" for path in sorted(s.folder.glob("*.pdf"))]
            pages = list(demos(s))
            if len(pages) == 1:
                files.append(f"[互動圖]({pages[0][0].relative_to(ROOT).as_posix()})")
            elif pages:
                files.append(f"[{len(pages)} 張互動圖](index.html#{s.slug})")
            lines.append(f"| [{s.number}](studies/00-timeline/README.md#s{s.number}) | "
                         f"[{s.title}]({base}/README.md) | [{s.slug}]({base}/) | {' · '.join(files) or '—'} |")
    return "\n".join(lines) + "\n"


def article(studies, items, i):
    s = items[i]
    path = s.folder / "README.md"
    text = path.read_text()
    links = [f"[研究年表](../00-timeline/README.md#s{s.number})"]
    if i:
        links.insert(0, items[i-1].link("← " + items[i-1].label))
    if i+1 < len(items):
        links.append(items[i+1].link(items[i+1].label + " →"))
    lines = ["<!-- study-nav -->", f"**{s.number} · {s.slug}**　" + " · ".join(links)]
    if s.prior:
        lines += ["", "建議先讀 " + "、".join(studies[p].link() for p in s.prior)]
    lines.append("<!-- /study-nav -->")
    nav = "\n".join(lines) + "\n\n"
    pattern = r"(?ms)^<!-- study-nav -->\n.*?^<!-- /study-nav -->\n\n"
    if "<!-- study-nav" in text or "<!-- /study-nav" in text:
        if len(re.findall(pattern, text)) != 1:
            raise ValueError(f"Malformed navigation in {path}")
        return re.sub(pattern, lambda m: nav, text)
    heading, sep, rest = text.partition("\n\n")
    if not sep:
        raise ValueError(f"Leave a blank line after the heading of {path}")
    if rest.startswith("[研究首頁]("):
        menu, _, rest = rest.partition("\n\n")
    else:
        menu = "[研究首頁](../../README.md) · [全部文章](../../INDEX.md) · [重現方式](../../REPRODUCE.md)"
    return heading + sep + menu + sep + nav + rest


def gallery(items):
    text = (ROOT / "index.html").read_text()
    before, body = text.split("<main>")
    _, after = body.split("</main>")
    lines = []
    count = 0
    for key, name in TOPICS.items():
        cards = []
        for s in items:
            if s.topic != key:
                continue
            pages = list(demos(s))
            # Reuse the proof headings so the gallery follows the article's order.
            proof = s.folder / "proofs.md"
            parts = {}
            if len(pages) > 1 and proof.exists():
                parts = dict(re.findall(r'<a id="([^"]+)"></a>\s+## ([A-Z])　', proof.read_text()))
                pages.sort(key=lambda item: parts.get(item[0].parent.name, "~"))
            for i, (path, title) in enumerate(pages):
                part = parts.get(path.parent.name, "")
                label = f"{s.number}{part} {s.slug}"
                url = escape(path.relative_to(ROOT).as_posix())
                badge = BADGES.get(path.relative_to(DATA).as_posix(), "")
                anchor = f' id="{s.slug}"' if len(pages) > 1 and i == 0 else ""
                cards.append(f'<a class="card"{anchor} href="{url}"><span class="tag">{label}'
                             f'<span>{badge} ↗</span></span><strong>{escape(title)}</strong></a>')
        if cards:
            lines += [f"<section><h2>{name}</h2>", '<div class="grid">', *cards, "</div></section>"]
            count += len(cards)
    before = re.sub(r"\d+ 份離線互動圖", f"{count} 份離線互動圖", before)
    before = re.sub(r"\d+ / \d+</output>", f"{count} / {count}</output>", before)
    return before + "<main>\n" + "\n".join(lines) + "\n</main>" + after


def render(studies):
    items = list(studies.values())
    pages = {ROOT / "INDEX.md": index(items), TIMELINE / "README.md": timeline(studies),
             ROOT / "index.html": gallery(items)}
    for i, s in enumerate(items):
        pages[s.folder / "README.md"] = article(studies, items, i)
    return pages


def check():
    studies = load()
    for path, expected in render(studies).items():
        if not path.is_file() or path.read_text() != expected:
            raise ValueError(f"Run python3 tools/catalog.py --write to update {path.relative_to(ROOT)}")
    return studies


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write():
    studies = load()
    # Reject accidental renumbering before rewriting any article. The initial import
    # and newly initialized worktrees may not have a previous table yet.
    previous = subprocess.run(["git", "show", "HEAD:studies/00-timeline/catalog.tsv"],
                              cwd=ROOT, capture_output=True, text=True)
    if previous.returncode == 0:
        published = [(row["id"], row["slug"]) for row in
                     csv.DictReader(previous.stdout.splitlines(), delimiter="\t", quoting=csv.QUOTE_NONE)]
        current = [(s.number, s.slug) for s in studies.values()]
        if published != current[:len(published)]:
            raise ValueError("Keep existing study numbers and slugs. Append new studies at the end.")
    pages = render(studies)
    for path, content in pages.items():
        if not path.exists() or path.read_text() != content:
            path.write_text(content)
    # Only these two historical manifests refer to the article itself.
    for slug in ("atlas", "flex"):
        path = DATA / slug / "SHA256SUMS"
        h = digest(path.parent / "README.md")
        path.write_text(re.sub(r"(?m)^[0-9a-f]{64}  README.md$", h + "  README.md", path.read_text()))
    # Include newly staged data and new guide files, never untracked experiment outputs.
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", "studies"], cwd=ROOT)
    names = {x.decode() for x in tracked.split(b"\0") if x}
    names.update(p.relative_to(ROOT).as_posix() for p in [*pages, TABLE, DATA / "README.md"]
                 if p.is_relative_to(DATA))
    path = ROOT / "SHA256SUMS"
    old = {line[66:]: line[:64] for line in path.read_text().splitlines()}
    lines = []
    for name in sorted(names):
        p = ROOT / name
        # Existing research data keep their recorded fingerprints, even if modified locally.
        if name not in old or p.suffix == ".md" or p == TABLE or p.name == "SHA256SUMS":
            old[name] = digest(p)
        lines.append(f"{old[name]}  {name}\n")
    path.write_text("".join(lines))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="update guides and document checksums")
    if parser.parse_args().write:
        write()
    print(f"Catalog verified  {len(check())} studies")
