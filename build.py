#!/usr/bin/env python3
"""오늘의 특가 줍줍 — 정적 사이트 빌드.

data/deals.json + index.template.html → dist/index.html
매일 08:30 루틴은 data/deals.json 만 고치고 push 하면 된다.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
KST = ZoneInfo("Asia/Seoul")
SITE_URL = "https://bongbong-deals.pages.dev"
CATS = ["전체", "육아·살림", "식품·생필품", "가전·IT"]
PLATFORMS = {
    "coupang": ("쿠팡", "coupang", "쿠팡에서 보기"),
    "toss": ("토스", "toss", "토스에서 보기"),
}


def won(n: int) -> str:
    return f"{n:,}원"


def korean_time(dt: datetime) -> dict[str, str]:
    """08:30 → '오전 8시 반', 09:10 → '오전 9시 10분' 처럼 사람 말투로."""
    h, m = dt.hour, dt.minute
    ampm = "오전" if h < 12 else "오후"
    hh = h if h <= 12 else h - 12
    hh = 12 if hh == 0 else hh
    if m == 0:
        mm = " 정각"
    elif m == 30:
        mm = " 반"
    else:
        mm = f" {m}분"
    return {
        "clock": f"{ampm} {hh}시{mm}",
        "short": f"{dt.month}/{dt.day} {ampm} {hh}시{mm}",
        "day": f"{dt.month}/{dt.day}",
    }


def card_html(d: dict, stamp: str) -> str:
    platform_label, platform_cls, cta_label = PLATFORMS.get(d["platform"], PLATFORMS["coupang"])
    name = escape(d["name"])
    opt = f' <span>{escape(d["opt"])}</span>' if d.get("opt") else ""
    meta_bits = [escape(d.get("unit", ""))] if d.get("unit") else []
    if d.get("ship"):
        meta_bits.append(escape(d["ship"]))
    if d.get("rating"):
        meta_bits.append(f"★ {escape(d['rating'])}")
    if d.get("best"):
        meta_bits.append(escape(d["best"]))
    if d.get("reviews"):
        meta_bits.append(f"상품평 {escape(d['reviews'])}")
    meta_bits.append(stamp)
    meta = " · ".join(b for b in meta_bits if b)

    searchable = " ".join(
        str(d.get(k, "")) for k in ("name", "opt", "cat", "reason", "note")
    ).lower()

    note = f'\n        <p class="note">{escape(d["note"])}</p>' if d.get("note") else ""

    return f"""      <article class="card" data-cat="{escape(d['cat'])}" data-text="{escape(searchable)}">
        <a class="shot" href="{escape(d['url'])}" target="_blank" rel="nofollow sponsored noopener" tabindex="-1" aria-hidden="true">
          <img src="{escape(d['img'])}" alt="{name}" loading="lazy" decoding="async" width="480" height="360" />
        </a>
        <div class="card-body">
          <div class="chips">
            <span class="chip {platform_cls}">{platform_label}</span>
            <span class="chip off">{d['off']}% 할인</span>
            <span class="chip cat">{escape(d['cat'])}</span>
          </div>
          <p class="reason">{escape(d['reason'])}</p>
          <p class="pname">{name}{opt}</p>
          <div class="price">
            <strong>{won(d['now'])}</strong>
            <s>{won(d['was'])}</s>
          </div>
          <p class="meta">{meta}</p>{note}
          <a class="cta" href="{escape(d['url'])}" target="_blank" rel="nofollow sponsored noopener">
            {cta_label}
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h13"></path><path d="m12 5 7 7-7 7"></path></svg>
          </a>
        </div>
      </article>"""


def tabs_html(deals: list[dict]) -> str:
    out = []
    for cat in CATS:
        n = len(deals) if cat == "전체" else sum(1 for d in deals if d["cat"] == cat)
        on = " is-on" if cat == "전체" else ""
        out.append(f'<button class="tab{on}" type="button" data-cat="{cat}">{cat} <b>{n}</b></button>')
    return "\n          ".join(out)


def jsonld(deals: list[dict], updated: datetime) -> str:
    items = []
    for i, d in enumerate(deals, start=1):
        items.append({
            "@type": "ListItem",
            "position": i,
            "item": {
                "@type": "Product",
                "name": d["name"],
                "image": f"{SITE_URL}/{d['img']}",
                "description": d["reason"],
                "offers": {
                    "@type": "Offer",
                    "price": str(d["now"]),
                    "priceCurrency": "KRW",
                    "url": d["url"],
                    "availability": "https://schema.org/InStock",
                },
            },
        })
    data = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "오늘의 특가 줍줍",
        "description": "매일 아침 엄선하는 쿠팡·토스 실속 특가",
        "dateModified": updated.isoformat(),
        "numberOfItems": len(deals),
        "itemListElement": items,
    }
    return json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")


def make_og(path: Path, count: int, day: str) -> None:
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        return
    fonts = [
        "/usr/share/fonts/truetype/nanum/NanumSquareB.otf",
        "/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    bold = next((f for f in fonts if Path(f).exists()), None)

    def font(size: int):
        if bold:
            try:
                return ImageFont.truetype(bold, size)
            except Exception:
                pass
        return ImageFont.load_default()

    img = Image.new("RGB", (1200, 630), "#0c0f14")
    dr = ImageDraw.Draw(img)
    for i in range(630):
        t = i / 630
        dr.line([(0, i), (1200, i)], fill=(int(12 + 18 * (1 - t)), int(15 + 22 * (1 - t)), int(20 + 30 * (1 - t))))
    dr.rounded_rectangle([80, 84, 162, 166], radius=22, fill="#f2c66d")
    dr.text((100, 92), "줍", font=font(52), fill="#1b1200")
    dr.text((186, 92), "오늘의 특가 줍줍", font=font(58), fill="#eef2f7")
    dr.text((82, 210), "매일 아침 엄선하는 쿠팡·토스 실속 특가", font=font(34), fill="#9aa3b2")
    dr.rounded_rectangle([82, 300, 470, 372], radius=14, fill="#151a23", outline="#2a3242")
    dr.text((108, 315), f"오늘 {count}건 · {day} 업데이트", font=font(30), fill="#f2c66d")
    dr.text((82, 430), "값이 실제로 내려간 것만, 하루 몇 건만 골라 올립니다.", font=font(30), fill="#7f8898")
    dr.text((82, 520), "bongbong-deals.pages.dev", font=font(28), fill="#59626f")
    img.save(path, optimize=True)


def main() -> None:
    data = json.loads((ROOT / "data" / "deals.json").read_text(encoding="utf-8"))
    deals = data["deals"]
    updated = datetime.fromisoformat(data["updated"]).astimezone(KST)
    t = korean_time(updated)

    for d in deals:
        if d["cat"] not in CATS[1:]:
            raise SystemExit(f"알 수 없는 카테고리: {d['cat']} ({d['name']})")
        if d["platform"] not in PLATFORMS:
            raise SystemExit(f"알 수 없는 플랫폼: {d['platform']} ({d['name']})")

    html = (ROOT / "index.template.html").read_text(encoding="utf-8")
    default_stamp = f"{t['short']} 기준"

    def stamp_for(d: dict) -> str:
        raw = d.get("added")
        if not raw:
            return default_stamp
        added = datetime.fromisoformat(raw).astimezone(KST)
        return f"{korean_time(added)['short']} 기준"

    replacements = {
        "{{COUNT}}": str(len(deals)),
        "{{CARDS}}": "\n".join(card_html(d, stamp_for(d)) for d in deals),
        "{{TABS}}": tabs_html(deals),
        "{{JSONLD}}": jsonld(deals, updated),
        "{{DISCLOSURE}}": escape(data["disclosure"]),
        "{{UPDATED_ISO}}": updated.isoformat(),
        "{{UPDATED_SHORT}}": f"{t['short']} 업데이트",
        "{{UPDATED_LONG}}": f"{updated.year}년 {updated.month}월 {updated.day}일 {t['clock']}",
        "{{UPDATED_DAY}}": t["day"],
    }
    for key, value in replacements.items():
        html = html.replace(key, value)

    DIST.mkdir(parents=True, exist_ok=True)
    (DIST / "index.html").write_text(html, encoding="utf-8")

    # 정적 자원 복사
    for name in ("img",):
        target = DIST / name
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(ROOT / name, target)
    (DIST / "data").mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "data" / "deals.json", DIST / "data" / "deals.json")
    for name in ("robots.txt", "favicon.svg"):
        src = ROOT / name
        if src.exists():
            shutil.copy2(src, DIST / name)

    og = ROOT / "og.png"
    if og.exists():
        shutil.copy2(og, DIST / "og.png")
    else:
        make_og(DIST / "og.png", len(deals), t["day"])

    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f'  <url>\n    <loc>{SITE_URL}/</loc>\n'
        f'    <lastmod>{updated.date().isoformat()}</lastmod>\n'
        '    <changefreq>daily</changefreq>\n'
        '    <priority>1.0</priority>\n'
        '  </url>\n'
        '</urlset>\n',
        encoding="utf-8",
    )
    (DIST / "_headers").write_text(
        "/\n  Cache-Control: public, max-age=0, must-revalidate\n\n"
        "/data/*\n  Cache-Control: public, max-age=0, must-revalidate\n",
        encoding="utf-8",
    )

    print(f"built dist/index.html · {len(deals)}건 · updated {updated.isoformat()}")


if __name__ == "__main__":
    main()
