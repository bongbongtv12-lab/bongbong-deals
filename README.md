# 오늘의 특가 줍줍 (bongbong-deals)

매일 아침 쿠팡·토스쇼핑에서 고른 실속 특가를 모아 보여주는 큐레이션 페이지입니다.
별점 검증소 링크 허브(`star-verify-lab.pages.dev`)와는 별개 사이트입니다.

- 배포 주소: https://bongbong-deals.pages.dev/
- Cloudflare Pages 프로젝트: `bongbong-deals`
- 배포: `main` 브랜치에 푸시하면 GitHub Actions가 `python3 build.py`로 `dist/`를 만들고 Cloudflare Pages에 업로드

## 매일 업데이트하는 법

`data/deals.json`만 고치면 됩니다.

```json
{
  "site": "오늘의 특가 줍줍",
  "updated": "2026-12-10T08:30:00+09:00",
  "disclosure": "…대가성 고지 문구…",
  "deals": [
    {
      "id": "coupang-lg-cordzero-r5",
      "platform": "coupang",          // coupang | toss
      "cat": "가전·IT",                // 육아·살림 | 식품·생필품 | 가전·IT
      "name": "상품명",
      "opt": "옵션·구성",
      "reason": "한 줄 핵심 이유",
      "note": "덧붙이는 설명 (선택)",
      "was": 900000,                  // 정가
      "now": 497020,                  // 특가
      "off": 44,                      // 할인율 %
      "unit": "정가 대비 402,980원 절약",
      "ship": "로켓배송",              // 선택
      "rating": "4.8",                // 선택
      "best": "최고 83%",             // 선택
      "reviews": "61,231",            // 선택
      "img": "img/deal-8.jpg",
      "url": "https://link.coupang.com/a/…"
    }
  ]
}
```

- 새 딜은 배열 **맨 위**에 넣습니다(최신이 먼저 보임).
- `updated`도 함께 바꿉니다. 페이지 상단의 업데이트 시각과 `sitemap.xml`의 `lastmod`가 이 값으로 바뀝니다.
- `build.py`가 카테고리·플랫폼 값이 틀리면 빌드를 멈추므로 오타가 바로 잡힙니다.
- 상품 이미지는 `img/`에 넣고 `img/파일명.jpg`로 참조합니다.
- 토스쇼핑 쉐어링크 상품은 **이미지 크롭·합성·가공 금지**라 원본 썸네일을 그대로 둡니다(카드에서도 이미지 위에 배지를 얹지 않습니다).

## 로컬 빌드

```bash
python3 build.py          # dist/ 생성
python3 -m http.server 8080 -d dist
```

## 필요한 GitHub Secrets

- `CLOUDFLARE_API_TOKEN` — Cloudflare API 토큰 (Account / Cloudflare Pages / Edit)
- `CLOUDFLARE_ACCOUNT_ID` — Cloudflare Account ID

## 구성

```
data/deals.json          특가 데이터 (매일 고치는 파일)
index.template.html      페이지 템플릿 ({{CARDS}}, {{TABS}} … 자리표시자)
build.py                 데이터 → 정적 HTML + sitemap.xml + og.png 복사
img/                     상품 이미지
robots.txt favicon.svg og.png
.github/workflows/deploy.yml
```
