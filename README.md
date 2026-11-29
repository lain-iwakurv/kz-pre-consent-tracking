# Pre-consent third-party tracking on popular Kazakhstani websites — data and code

Replication package for the paper *"Pre-Consent Transfer of Visitor Data to Third-Party Trackers on
Kazakhstani Websites: A Replicated Passive Measurement of Popular .kz Sites"* (2026).

## Files

| File | Description |
|---|---|
| `domains.txt` | 260 eligible .kz domains, Tranco list PY22J (26 Nov 2026), rank order |
| `retry_domains.txt` | 93 domains re-measured in headed mode |
| `crawl_playwright.py` | Crawler: fresh browser context per visit, 10 s window, no interaction, robots.txt check |
| `analysis_pw.py` | Exclusion rules, eTLD+1 reduction (Public Suffix List), Tracker Radar classification |
| `stats_pw.py` | Statistics reported in the paper (Wilson CIs, binomial test, Cohen's κ, permutation χ², Fisher) |
| `figures_pw.py` | Figures |
| `run1.jsonl`, `run2.jsonl`, `meta.json` | Raw records of the main (headless) measurement, 28 Nov 2026, 14:12–14:50 (UTC+5) |
| `retry_run1.jsonl`, `retry_run2.jsonl`, `retry_meta.json` | Raw records of the headed re-measurement, 28 Nov 2026, 15:01–15:19 (UTC+5) |
| `sites_pw.csv`, `stats_pw.json`, `results_pw.json` | Per-site results and all statistics reported in the paper |
| `manual_sample.json` | The 100 randomly sampled sites (seed 2026) used for the manual review |
| `fig2_top_domains.png`, `fig3_sectors.png` | Figures |

Software: Playwright 1.65.2, Chromium 159.0.8154.6, Python 3.10.11, macOS 14.4 (see `meta.json`).

Each JSONL record contains: domain, run, start time, robots.txt result, final URL and host, HTTP status,
page title, banner flag, and the list of requests issued in the first 10 s (host, resource type,
time offset in ms, failure flag). No personal data are included.

## Reproducing the analysis

```bash
pip install -r requirements.txt
# Tracker Radar (CC BY-NC-SA 4.0) is not redistributed here; fetch the same commit:
git clone https://github.com/duckduckgo/tracker-radar.git && git -C tracker-radar checkout a358dac
mkdir -p data/main data/retry
cp run1.jsonl run2.jsonl meta.json data/main/
cp retry_run1.jsonl data/retry/run1.jsonl && cp retry_run2.jsonl data/retry/run2.jsonl
python analysis_pw.py data/main tracker-radar/domains/US data/retry
TRACKER_RADAR=tracker-radar/domains/US python stats_pw.py
```

## Re-running the measurement

```bash
python -m playwright install chromium
python crawl_playwright.py                                              # 2 runs, headless
python crawl_playwright.py --headful --domains retry_domains.txt --out results_retry
```

## Licences and ethics

Code: MIT. Data: CC BY 4.0. Tracker Radar is © DuckDuckGo and is used for non-commercial research
under CC BY-NC-SA 4.0. Only public homepages were visited, once per run, after a robots.txt check;
the data describe the technical fact of network requests and imply no legal assessment of any website.
