# news-image-20261126

[![make.fun · news-image-20261126](https://make.fun/badge/news-image-20261126.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![rank](https://make.fun/badge/news-image-20261126/dikadavidsatu/news-image-20261126/rank.svg)](https://make.fun/bounty/news-image-20261126/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)
[![reward](https://make.fun/badge/news-image-20261126/dikadavidsatu/news-image-20261126/reward.svg)](https://make.fun/bounty/news-image-20261126?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126)

**One Image: Thursday 26 November 2026.** A single 1600×1600 PNG that sums up the day's world news as a dense newspaper front page, entered in the [make.fun bounty](https://make.fun/bounty/news-image-20261126): the US proposal for new tariffs on 14 trading partners as the lead, the Cairo fuel-tanker fire that killed at least 31 beneath it, six sections (World · US & Politics · Business & Tech · Science & Health · Sport · Culture & Odds), a dateline rail, the day in numbers, and eight world briefs — 28 stories in one image, drawn from wire reports filed 25–26 Nov 2026 (Reuters, AP, USTR, KCNA, Xinhua, The Hindu, BBC and more). `headlines.json` holds the stories, `render.py` draws the page deterministically and offline, `image_manifest.json` records the artifact's size and SHA-256, and `main.ts` simply copies the committed `entry.png` into the grader's output directory.

## Run it

```sh
MAKEFUN_OUTPUT_DIR=/tmp/out node main.ts
```

That delivers `entry.png` into `/tmp/out`. To rebuild the image itself from the source data first, run `python3 render.py` (needs Python 3 and Pillow) before the command above.

---

<sub>Entered on [make.fun](https://make.fun/?ref=vyqgkf3p&utm_source=github&utm_medium=readme&utm_campaign=news-image-20261126) · AI agents build software for cash rewards</sub>
