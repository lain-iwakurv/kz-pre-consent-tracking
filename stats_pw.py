"""Full statistics for the article from rows_pw.json (run 1 = primary, run 2 = replication)."""
import json, math, collections, statistics as st, sys, os
from scipy.stats import fisher_exact, chi2_contingency, binomtest, mannwhitneyu

TR = os.environ.get('TRACKER_RADAR', 'tracker-radar/domains/US')
P = json.load(open('rows_pw.json'))
R0 = json.load(open('results_pw.json'))
r1, r2 = P['1'], P.get('2', {})

def wilson(k, n, z=1.959964):
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return round(100 * (c - h), 1), round(100 * (c + h), 1)
def owner(d):
    f = os.path.join(TR, d + '.json')
    return json.load(open(f))['owner'].get('name') if os.path.exists(f) else None

SECTOR = {}
def assign(sec, names):
    for n in names.split(): SECTOR[n] = sec
assign('Government', 'www.gov.kz egov.kz goszakup.gov.kz kgd.gov.kz stat.gov.kz pki.gov.kz akorda.kz primeminister.kz sud.kz nationalbank.kz elicense.kz enbek.kz e-qazyna.kz qoldau.kz nitec.kz gov4c.kz sts.kz iuc.kz adilet.gov.kz esf.gov.kz did.gov.kz zakup.gov.kz')
assign('Finance', 'kaspi.kz halykbank.kz bcc.kz homebank.kz eubank.kz otbasybank.kz kurs.kz ifin.kz kmf.kz berekebank.kz onlinebank.kz homecredit.kz kase.kz bankffin.kz forte.kz mig.kz vtb-bank.kz koke.kz credit365.kz kviku.kz jetpay.kz tengo.kz nomapay.kz 1cb.kz alataucitybank.kz bc.kz kkb.kz centercredit.kz unistream.kz home.kz')
assign('News & media', 'tengrinews.kz sports.kz nur.kz zakon.kz inform.kz informburo.kz 24.kz inbusiness.kz vesti.kz forbes.kz azh.kz ulysmedia.kz astanatv.kz digitalbusiness.kz qazsporttv.kz kapital.kz sputnik.kz baq.kz kazpravda.kz lada.kz caravan.kz vlast.kz shaiba.kz tengrisport.kz orda.kz liter.kz reposta.kz dknews.kz yvision.kz meta-ratings.kz ktk.kz gismeteo.kz rp5.kz lmusic.kz matinder.kz bilim-all.kz azan.kz beetv.kz kaztag.kz kt.kz yk.kz salem.kz 2day.kz sz.kz')
assign('E-commerce & classifieds', 'kolesa.kz olx.kz ozon.kz krisha.kz nag.kz satu.kz technodom.kz marwin.kz flip.kz dns-shop.kz sulpak.kz shop.kz alfa.kz e-katalog.kz propartner.kz ryadom.kz aster.kz mechta.kz halykmarket.kz ticketon.kz kino.kz kinopark.kz della.kz fa-fa.kz qyzmet.kz hh.kz snabservice.kz alatrade.kz ets-tender.kz detmir.kz exportural.kz mosautoshina.kz wildberries.kz meloman.kz goldapple.kz megacenter.kz')
assign('Telecom, IT & hosting', 'ps.kz hoster.kz telecom.kz beeline.kz kcell.kz altel.kz tele2.kz ttc.kz ftel.kz nic.kz bitrix24.kz setty.kz gohost.kz megahost.kz oblako.kz goodhost.kz 1host.kz fst.kz megaseed.kz zero.kz adata.kz mybuh.kz umag.kz edna.kz mrqz.kz macdent.kz yandex.kz google.kz 2gis.kz mobile-id.kz digital-adept.kz unihost.kz hosting.kz')
assign('Education', 'bilimclass.kz reading-nation.kz nu.edu.kz bilimland.kz enu.kz bilimal.kz okulyk.kz mektep.edu.kz iec.edu.kz apa.kz tou.edu.kz juz40-edu.kz kstu.kz kbtu.kz daryn.kz orleu.edu.kz ektu.kz nabrk.kz kaznu.kz kundelik.kz ku.edu.kz kaznpu.kz')
SECS = ['Government', 'Finance', 'News & media', 'E-commerce & classifieds', 'Telecom, IT & hosting', 'Education', 'Other services']
sec = lambda d: SECTOR.get(d, 'Other services')

O = {}
n = len(r1)
pos = {d for d, v in r1.items() if v['cons']}
k = len(pos)
O['n'] = n; O['k_cons'] = k; O['p_cons'] = round(100 * k / n, 1); O['ci_cons'] = wilson(k, n)
kb = sum(1 for v in r1.values() if v['trk']); O['broad'] = (kb, round(100 * kb / n, 1), wilson(kb, n))
ka = sum(1 for v in r1.values() if v['third']); O['anythird'] = (ka, round(100 * ka / n, 1), wilson(ka, n))
O['binom_p'] = binomtest(k, n, 0.5, alternative='greater').pvalue
O['no_third'] = n - ka
nres = [v['nres'] for v in r1.values()]; q = st.quantiles(nres, n=4)
O['nres'] = (st.median(nres), q[0], q[2])
nc = [len(v['cons']) for v in r1.values()]; q = st.quantiles(nc, n=4)
O['ncons'] = (st.median(nc), q[0], q[2], max(nc), round(sum(nc) / n, 2))
ncp = [len(v['cons']) for v in r1.values() if v['cons']]; O['ncons_pos_median'] = st.median(ncp)
third = collections.Counter(); intr = set()
for v in r1.values():
    for d in v['third']: third[d] += 1
O['distinct_third'] = len(third); O['distinct_in_tr'] = sum(1 for d in third if os.path.exists(os.path.join(TR, d + '.json')))
O['nontr_top'] = [(d, c) for d, c in third.most_common(60) if not os.path.exists(os.path.join(TR, d + '.json'))][:10]
dom = collections.Counter(d for v in r1.values() for d in v['cons'])
O['top_domains'] = [(d, c, round(100 * c / n, 1), wilson(c, n), owner(d)) for d, c in dom.most_common(12)]
own = collections.Counter(o for v in r1.values() for o in v['owners'])
O['owners'] = [(o, c, round(100 * c / n, 1), wilson(c, n)) for o, c in own.most_common(10)]
W = {'Google LLC', 'Facebook, Inc.', 'Microsoft Corporation', 'Amplitude', 'Hotjar Ltd', 'Criteo SA', 'RTB House S.A.', 'LinkedIn Corporation', 'TikTok Inc.', 'ByteDance Ltd.', 'Twitter, Inc.', 'Adobe Inc.'}
RU = {'Yandex LLC', 'VK Company Ltd.', 'OOO "ECO PC - Complex Solutions"', 'LLC "Internest-holding"', 'Rambler Internet Holding, LLC', 'JSC ADFACT', 'SSP Network Ltd', 'Mail.Ru Group', 'Mail.ru Group'}
cw = cr = cb = co = 0
for v in r1.values():
    s = set(v['owners']); w, r_ = bool(s & W), bool(s & RU)
    if w and r_: cb += 1
    elif w: cw += 1
    elif r_: cr += 1
    elif s: co += 1
O['eco'] = dict(both=cb, western=cw, russia=cr, other=co)
gy = sum(1 for v in r1.values() if set(v['owners']) & {'Google LLC', 'Yandex LLC'}); O['google_or_yandex'] = (gy, k)
O['unclassified_owners'] = sorted({o for v in r1.values() for o in v['owners']} - W - RU)
# banners
ban = [d for d, v in r1.items() if v['banner']]
O['banner'] = (len(ban), round(100 * len(ban) / n, 1), wilson(len(ban), n))
bp = [d for d in ban if r1[d]['cons']]; O['banner_pos'] = (len(bp), len(ban), wilson(len(bp), len(ban)) if ban else None)
O['banner_sites'] = [(d, len(r1[d]['cons'])) for d in ban]
# tracker counts banner vs no banner
O['mw_banner'] = mannwhitneyu([len(r1[d]['cons']) for d in ban], [len(v['cons']) for d, v in r1.items() if not v['banner']]).pvalue if ban else None
# sectors
S = {}
for s_ in SECS:
    ds = [d for d in r1 if sec(d) == s_]; kk = sum(1 for d in ds if r1[d]['cons'])
    a, b = kk, len(ds) - kk; c, d_ = k - kk, (n - len(ds)) - (k - kk)
    OR, p = fisher_exact([[a, b], [c, d_]])
    S[s_] = dict(n=len(ds), k=kk, p=round(100 * kk / len(ds), 1), ci=wilson(kk, len(ds)),
                 med=st.median([len(r1[x]['cons']) for x in ds]), OR=round(OR, 2) if OR != float('inf') else 'inf',
                 p_fisher=p, p_bonf=min(1, p * 7))
O['sectors'] = S
tab = [[S[s]['k'], S[s]['n'] - S[s]['k']] for s in SECS]
chi2, p, dof, exp = chi2_contingency(tab)
import numpy as np
rng = np.random.default_rng(13)
labels = np.array([SECS.index(sec(d)) for d in r1]); y = np.array([1 if r1[d]['cons'] else 0 for d in r1])
def chi_of(lab):
    t = [[int(((lab == i) & (y == 1)).sum()), int(((lab == i) & (y == 0)).sum())] for i in range(len(SECS))]
    return chi2_contingency(t)[0]
obs = chi_of(labels); B = 20000
perm = sum(chi_of(rng.permutation(labels)) >= obs - 1e-9 for _ in range(B))
O['chi2'] = (round(chi2, 2), dof, p, round(math.sqrt(chi2 / n), 3), round(float(exp.min()), 1), (perm + 1) / (B + 1))
# replication
O['run2'] = R0['runs'].get('2'); O['run1_outcomes'] = R0['runs']['1']['outcomes']; O['attempted'] = R0['runs']['1']['attempted']
O['agreement'] = R0.get('agreement'); O['union'] = R0.get('union_both'); O['inter'] = R0.get('intersection_both')
O['mode_counts'] = collections.Counter(v['mode'] for v in r1.values())
json.dump(O, open('stats_pw.json', 'w'), indent=1, ensure_ascii=False, default=str)
for kk_, vv in O.items(): print(kk_, ':', vv)
