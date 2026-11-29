#!/usr/bin/env python3
"""
Pre-consent third-party request crawler (topic 13).

For every domain in domains.txt and for every run:
  * checks robots.txt (the homepage is skipped if robots.txt disallows "/" for "*");
  * opens https://<domain>/ in a NEW, EMPTY browser context (no cookies, no history,
    no stored consent);
  * does NOT click, scroll or type anything (consent banners are left untouched);
  * records every network request (main page, iframes, workers) issued during the
    first WINDOW seconds after navigation start, keeping only host, resource type,
    time offset and whether the request failed;
  * records the final URL, HTTP status, page title and a cookie-banner flag.

Results go to results/run<N>.jsonl (one JSON object per domain) and results/meta.json.
The script can be stopped and restarted: domains already in the output file are skipped.

Usage:
  python crawl_playwright.py                 # 2 runs, 3 parallel workers, 10 s window
  python crawl_playwright.py --runs 1 --workers 2
"""
import argparse, asyncio, json, os, platform, sys, time, datetime
import urllib.robotparser, urllib.request, urllib.parse, ssl

from playwright.async_api import async_playwright, Error as PWError
from importlib.metadata import version as pkg_version

BANNER_JS = r"""
() => {
  const re = /cookie|куки|cookies/i;
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if ((cs.position === 'fixed' || cs.position === 'sticky') && cs.display !== 'none'
        && cs.visibility !== 'hidden' && el.offsetHeight > 0) {
      const tx = (el.innerText || '').slice(0, 3000);
      if (re.test(tx)) return true;
    }
  }
  return false;
}
"""

def robots_allows(domain, scheme, timeout=10):
    """True / False / None (robots.txt missing or unreachable -> None, treated as allowed)."""
    url = f"{scheme}://{domain}/robots.txt"
    try:
        ctx = ssl.create_default_context()
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research crawler)"})
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            if r.status >= 400:
                return None
            text = r.read(500_000).decode("utf-8", "replace")
        rp = urllib.robotparser.RobotFileParser()
        rp.parse(text.splitlines())
        return rp.can_fetch("*", f"{scheme}://{domain}/")
    except Exception:
        return None


async def visit(browser, domain, run, args):
    rec = {"run": run, "domain": domain, "start_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
    allowed = await asyncio.to_thread(robots_allows, domain, args.scheme)
    rec["robots_allowed"] = allowed
    if allowed is False:
        rec.update(ok=False, error="robots-disallow", requests=[])
        return rec

    context = await browser.new_context(
        locale="ru-RU", timezone_id="Asia/Almaty", viewport={"width": 1366, "height": 768},
        ignore_https_errors=False)
    reqs, failed = [], set()
    t0 = None

    def on_request(r):
        if t0 is None:
            return
        try:
            host = urllib.parse.urlsplit(r.url).hostname or ""
        except Exception:
            host = ""
        reqs.append({"t_ms": round((time.monotonic() - t0) * 1000), "host": host,
                     "type": r.resource_type, "id": id(r)})

    def on_failed(r):
        failed.add(id(r))

    context.on("request", on_request)
    context.on("requestfailed", on_failed)
    page = await context.new_page()
    try:
        t0 = time.monotonic()
        resp = await page.goto(f"{args.scheme}://{domain}/", wait_until="commit",
                               timeout=args.nav_timeout * 1000)
        rec["status"] = resp.status if resp else None
        # stay on the page until the observation window has passed, no interaction
        remaining = args.window - (time.monotonic() - t0)
        if remaining > 0:
            await page.wait_for_timeout(remaining * 1000)
        rec["final_url"] = page.url
        rec["final_host"] = urllib.parse.urlsplit(page.url).hostname
        try:
            rec["title"] = (await page.title())[:200]
        except PWError:
            rec["title"] = None
        banner = False
        for fr in page.frames:
            try:
                if await asyncio.wait_for(fr.evaluate(BANNER_JS), timeout=5):
                    banner = True
                    break
            except Exception:
                pass
        rec["banner"] = banner
        rec["ok"] = True
    except Exception as e:
        rec["ok"] = False
        rec["error"] = (type(e).__name__ + ": " + str(e).splitlines()[0])[:300]
    finally:
        window_ms = args.window * 1000
        rec["requests"] = [{"t_ms": q["t_ms"], "host": q["host"], "type": q["type"],
                            "failed": q["id"] in failed} for q in reqs if q["t_ms"] < window_ms]
        rec["n_requests"] = len(rec["requests"])
        try:
            await context.close()
        except Exception:
            pass
    return rec


async def run_all(args):
    domains = [l.strip() for l in open(args.domains, encoding="utf-8")
               if l.strip() and not l.startswith("#")]
    os.makedirs(args.out, exist_ok=True)
    meta = {"started_local": datetime.datetime.now().astimezone().isoformat(timespec="seconds"),
            "python": sys.version.split()[0], "platform": platform.platform(),
            "playwright": pkg_version("playwright"), "window_s": args.window,
            "nav_timeout_s": args.nav_timeout, "runs": args.runs, "workers": args.workers,
            "n_domains": len(domains)}
    async with async_playwright() as p:
        launch = {"headless": not args.headful}
        if args.chrome_path:
            launch["executable_path"] = args.chrome_path
        browser = await p.chromium.launch(**launch)
        meta["browser_version"] = browser.version
        print(f"Browser: Chromium {browser.version}; domains: {len(domains)}; runs: {args.runs}")
        for run in range(1, args.runs + 1):
            path = os.path.join(args.out, f"run{run}.jsonl")
            done = set()
            if os.path.exists(path):
                for l in open(path, encoding="utf-8"):
                    try:
                        done.add(json.loads(l)["domain"])
                    except Exception:
                        pass
            todo = [d for d in domains if d not in done]
            print(f"\n=== Run {run}: {len(todo)} to visit ({len(done)} already done) ===")
            queue = asyncio.Queue()
            for d in todo:
                queue.put_nowait(d)
            lock = asyncio.Lock()
            counter = {"n": len(done)}

            async def worker():
                while True:
                    try:
                        d = queue.get_nowait()
                    except asyncio.QueueEmpty:
                        return
                    rec = await visit(browser, d, run, args)
                    async with lock:
                        with open(path, "a", encoding="utf-8") as fh:
                            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        counter["n"] += 1
                        status = "ok" if rec.get("ok") else rec.get("error", "fail")[:60]
                        print(f"[run {run}] {counter['n']:>3}/{len(domains)} {d:<28} "
                              f"{rec.get('n_requests', 0):>4} req  {status}")
                    await asyncio.sleep(args.pause)

            await asyncio.gather(*[worker() for _ in range(args.workers)])
        await browser.close()
    meta["finished_local"] = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    with open(os.path.join(args.out, "meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print("\nDone. Send the folder", os.path.abspath(args.out))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--domains", default="domains.txt")
    ap.add_argument("--out", default="results")
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--window", type=float, default=10.0, help="observation window, seconds")
    ap.add_argument("--nav-timeout", type=float, default=30.0, help="navigation timeout, seconds")
    ap.add_argument("--pause", type=float, default=1.0, help="pause between visits per worker, s")
    ap.add_argument("--scheme", default="https")
    ap.add_argument("--headful", action="store_true", help="show the browser window")
    ap.add_argument("--chrome-path", default=None, help="use an installed Chrome instead of bundled Chromium")
    asyncio.run(run_all(ap.parse_args()))
