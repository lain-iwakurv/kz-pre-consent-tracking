# Pre-consent third-party tracking on popular Kazakhstani websites — data and code

Replication package for the paper *"Pre-Consent Transfer of Visitor Data to Third-Party Trackers on
Kazakhstani Websites: A Replicated Passive Measurement of Popular .kz Sites"* (2026).

## Contents

| Path | Description |
|---|---|
| `code/domains.txt` | 260 eligible .kz domains, Tranco list PY22J (26 Nov 2026), rank order |
| `code/crawl_playwright.py` | Crawler: fresh browser context per visit, 10 s window, no interaction, robots.txt check |
| `code/retry_domains.txt` | 93 domains re-measured in headed mode |
| `code/analysis_pw.py` | Exclusion rules, eTLD+1 reduction (Public Suffix List), Tracker Radar classification |
| `code/stats_pw.py` | Statistics reported in the paper (Wilson CIs, binomial test, κ, permutation χ², Fisher) |
| `code/figures_pw.py` | Figures |
| `data/main/run1.jsonl`, `run2.jsonl` | Raw records, headless mode, 28 Nov 2026 14:12–14:50 (UTC+5) |
| `data/retry_headed/run1.jsonl`, `run2.jsonl` | Raw records, headed mode, 28 Nov 2026 15:01–15:19 (UTC+5) |
| `data/*/meta.json` | Software versions and timing (Playwright 1.65.2, Chromium 159.0.8154.6, macOS 14.4) |
| `output/` | Per-site results (`sites_pw.csv`), all statistics (`stats_pw.json`), manual-review sample, figures |

Each JSONL record contains: domain, run, start time, robots.txt result, final URL and host, HTTP status,
page title, banner flag, and the list of requests issued in the first 10 s
(host, resource type, time offset in ms, failure flag). No personal data are included.

## Reproducing the analysis

```bash
pip install -r code/requirements.txt
# Tracker Radar (CC BY-NC-SA 4.0) is not redistributed here; fetch the same commit:
git clone https://github.com/duckduckgo/tracker-radar.git && git -C tracker-radar checkout a358dac
cd output
python ../code/analysis_pw.py ../data/main ../tracker-radar/domains/US ../data/retry_headed
TRACKER_RADAR=../tracker-radar/domains/US python ../code/stats_pw.py
```

## Re-running the measurement

```bash
pip install -r code/requirements.txt && python -m playwright install chromium
cd code && python crawl_playwright.py                     # 2 runs, headless
python crawl_playwright.py --headful --domains retry_domains.txt --out results_retry
```

## Licences and ethics

Code: MIT. Data: CC BY 4.0. Tracker Radar is © DuckDuckGo, used for non-commercial research under
CC BY-NC-SA 4.0. Only public homepages were visited, once per run, after a robots.txt check; the data
describe the technical fact of network requests and imply no legal assessment of any website.
