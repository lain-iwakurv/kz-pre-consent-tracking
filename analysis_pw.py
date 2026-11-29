"""Analysis of Playwright crawl results (results/run1.jsonl, run2.jsonl).
Usage: python analysis_pw.py <results_dir> <tracker-radar domains/US dir>
Writes results_pw.json, sites_pw.csv and prints a summary.
"""
import json, os, sys, re, math, csv, collections, statistics as st
import tldextract
from scipy.stats import fisher_exact, chi2_contingency, binomtest

RES, TR = sys.argv[1], sys.argv[2]
RETRY = sys.argv[3] if len(sys.argv) > 3 else None
EX = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)
def reg(h):
    r = EX(h or '')
    return getattr(r, 'top_domain_under_public_suffix', None) or r.registered_domain or (h or '')

TRACK = {'Ad Motivated Tracking', 'Advertising', 'Analytics', 'Audience Measurement',
         'Third-Party Analytics Marketing', 'Action Pixels', 'Session Replay', 'Ad Fraud'}
MULTI = {'google.com', 'google.kz', 'gstatic.com', 'yastatic.net', 'yandex.net', 'youtube.com', 'cloudflare.com'}
SITE_OWNER = {'google.kz': 'Google LLC', 'yandex.kz': 'Yandex LLC'}
GAMBLING = re.compile(r'casino|казино|mostbet|мостбет|pin-?up|pinco|пинко|1win|vavada|\bставк', re.I)
BLOCK = re.compile(r'captcha|страница заблокирована|секундочку|url you requested has been blocked|один момент|attention required|just a moment|нет соединения|checking (your|device)', re.I)
PARKED = re.compile(r'страница по умолчанию|default page|domain (is )?for sale|домен продается|parked|index of /|welcome to nginx|apache2 .*default', re.I)

_c = {}
def tr(d):
    if d not in _c:
        f = os.path.join(TR, d + '.json')
        _c[d] = json.load(open(f)) if os.path.exists(f) else None
    return _c[d]

def wilson(k, n, z=1.959964):
    if n == 0: return (float('nan'),) * 2
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(100 * (c - h), 1), round(100 * (c + h), 1)

def good(r):
    return r and r.get('ok') and (r.get('status') or 0) < 400 and not BLOCK.search(r.get('title') or '') and r.get('n_requests', 0) >= 2

def load(run):
    out = {}
    for base, mode in ((RES, 'headless'), (RETRY, 'headed')):
        if not base: continue
        p = os.path.join(base, f'run{run}.jsonl')
        if not os.path.exists(p): continue
        for l in open(p, encoding='utf-8'):
            r = json.loads(l); r['mode'] = mode
            prev = out.get(r['domain'])
            if prev is None or (not good(prev) and (good(r) or mode == 'headed')):
                out[r['domain']] = r
    return out

def outcome(r, seen_final):
    """Return (status, detail). status in OK / FAIL / DUP / EXCL"""
    if not r.get('ok'):
        return 'FAIL', (r.get('error') or 'error').split(':')[0]
    st_ = r.get('status')
    if BLOCK.search(r.get('title') or ''):
        return 'FAIL', 'bot-block'
    if st_ and st_ >= 400:
        return 'FAIL', f'http-{st_}'
    title = r.get('title') or ''
    if GAMBLING.search(title): return 'EXCL', 'gambling'
    if PARKED.search(title): return 'EXCL', 'parked'
    fh = r.get('final_host') or ''
    if not fh.endswith('.kz') and r['domain'] not in ('google.kz',):
        return 'EXCL', 'redirect-non-kz'
    fr = reg(fh)
    if fr in seen_final and seen_final[fr] != r['domain']:
        return 'DUP', seen_final[fr]
    seen_final.setdefault(fr, r['domain'])
    if r.get('n_requests', 0) < 2:
        return 'FAIL', 'incomplete-load'
    return 'OK', ''

def classify(r):
    fp = reg(r['final_host'])
    own = SITE_OWNER.get(r['domain']) or ((tr(fp) or {}).get('owner') or {}).get('name')
    third = sorted({reg(q['host']) for q in r['requests'] if q['host'] and reg(q['host']) != fp})
    trk, cons, owners = [], [], set()
    for d in third:
        t = tr(d)
        if not t: continue
        o = (t.get('owner') or {}).get('name')
        if own and o == own: continue
        if TRACK & set(t.get('categories', [])):
            trk.append(d)
            if d not in MULTI:
                cons.append(d)
                if o: owners.add(o)
    return third, trk, cons, owners

domains = [l.strip() for l in open(os.path.join(os.path.dirname(__file__), 'domains.txt'), encoding='utf-8') if l.strip() and not l.startswith('#')]
runs = {k: load(k) for k in (1, 2)}
R = {'runs': {}}
per = {}
for k, data in runs.items():
    seen = {}; oc = collections.Counter(); rows = {}
    for d in domains:
        if d not in data: continue
        s, det = outcome(data[d], seen); oc[f'{s} {det}'.strip()] += 1
        if s == 'OK':
            third, trk, cons, owners = classify(data[d])
            rows[d] = dict(mode=data[d]['mode'], title=data[d].get('title'), final=data[d].get('final_host'), third=third, trk=trk, cons=cons, owners=owners, banner=bool(data[d].get('banner')),
                           nres=data[d]['n_requests'])
    per[k] = rows
    n = len(rows); kc = sum(1 for v in rows.values() if v['cons']); kb = sum(1 for v in rows.values() if v['trk'])
    ka = sum(1 for v in rows.values() if v['third'])
    R['runs'][k] = dict(attempted=len(data), outcomes=dict(oc), n=n,
                        any_third=(ka, wilson(ka, n)), broad=(kb, wilson(kb, n)), cons=(kc, wilson(kc, n)),
                        p_H1=binomtest(kc, n, 0.5, alternative='greater').pvalue if n else None)
# agreement between runs on sites OK in both
both = sorted(set(per[1]) & set(per.get(2, {})))
if both:
    a = sum(1 for d in both if bool(per[1][d]['cons']) and bool(per[2][d]['cons']))
    b = sum(1 for d in both if bool(per[1][d]['cons']) and not per[2][d]['cons'])
    c = sum(1 for d in both if not per[1][d]['cons'] and bool(per[2][d]['cons']))
    dd = len(both) - a - b - c
    po = (a + dd) / len(both); p1 = (a + b) / len(both); p2 = (a + c) / len(both)
    pe = p1 * p2 + (1 - p1) * (1 - p2)
    R['agreement'] = dict(n_both=len(both), table=[[a, b], [c, dd]], percent=round(100 * po, 1),
                          kappa=round((po - pe) / (1 - pe), 3) if pe < 1 else None,
                          jaccard_domains_median=st.median([
                              len(set(per[1][d]['cons']) & set(per[2][d]['cons'])) / max(1, len(set(per[1][d]['cons']) | set(per[2][d]['cons'])))
                              for d in both]))
    # primary: sites OK in both runs, positive if positive in either run (union) and in both (intersection)
    ku = sum(1 for d in both if per[1][d]['cons'] or per[2][d]['cons'])
    R['union_both'] = (ku, len(both), wilson(ku, len(both)))
    R['intersection_both'] = (a, len(both), wilson(a, len(both)))
json.dump({k: {d: {**v, 'owners': sorted(v['owners'])} for d, v in rows.items()} for k, rows in per.items()}, open('rows_pw.json', 'w'), ensure_ascii=False)
json.dump(R, open('results_pw.json', 'w'), indent=1, ensure_ascii=False, default=list)
with open('sites_pw.csv', 'w', newline='', encoding='utf-8') as fh:
    w = csv.writer(fh); w.writerow(['run', 'site', 'nres', 'banner', 'n_third', 'n_trk', 'n_cons', 'cons_domains', 'owners'])
    for k, rows in per.items():
        for d, v in rows.items():
            w.writerow([k, d, v['nres'], int(v['banner']), len(v['third']), len(v['trk']), len(v['cons']), ' '.join(v['cons']), '; '.join(sorted(v['owners']))])
print(json.dumps(R, indent=1, ensure_ascii=False, default=list))
