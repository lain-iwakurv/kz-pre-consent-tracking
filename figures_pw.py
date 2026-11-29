import json, math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams.update({'font.family': 'Liberation Serif', 'font.size': 11, 'axes.spines.top': False,
                     'axes.spines.right': False, 'savefig.dpi': 300})
R = json.load(open('stats_pw.json'))
n = R['n']
INK = '#1f2a44'; ACC = '#2f6f9f'; GREY = '#9aa5b1'

def wilson(k, n, z=1.959964):
    p = k / n; den = 1 + z * z / n; c = (p + z * z / (2 * n)) / den
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return 100 * (c - h), 100 * (c + h)

# Figure 1: pipeline
fig, ax = plt.subplots(figsize=(9.5, 2.4)); ax.axis('off')
steps = [('Site list', 'Tranco list, .kz\nrank order, exclusions\n260 domains'),
         ('Visit', 'Playwright, fresh\ncontext per visit\nno interaction, 2 runs'),
         ('Capture', 'all requests incl.\nframes and workers\nwithin first 10 s'),
         ('Classify', 'third-party eTLD+1\nTracker Radar\ncategories'),
         ('Estimate', 'site-level share\nWilson 95% CI\nχ² / Fisher tests')]
w, gap = 1.45, 0.3
for i, (t, s) in enumerate(steps):
    x = i * (w + gap)
    ax.add_patch(FancyBboxPatch((x, 0.1), w, 0.8, boxstyle='round,pad=0.02,rounding_size=0.06',
                                fc='#eef3f8', ec=ACC, lw=1.2))
    ax.text(x + w / 2, 0.75, t, ha='center', va='center', fontsize=11, fontweight='bold', color=INK)
    ax.text(x + w / 2, 0.4, s, ha='center', va='center', fontsize=8.2, color=INK, linespacing=1.25)
    if i < len(steps) - 1:
        ax.annotate('', xy=(x + w + gap - 0.02, 0.5), xytext=(x + w + 0.02, 0.5),
                    arrowprops=dict(arrowstyle='->', color=INK, lw=1.2))
ax.set_xlim(-0.05, len(steps) * (w + gap) - gap + 0.05); ax.set_ylim(0, 1)
fig.savefig('fig1_pipeline.png', bbox_inches='tight'); plt.close(fig)

# Figure 2: top tracker domains (conservative set)
top = [(d, c, p) for d, c, p, ci, o in R['top_domains'][:10]][::-1]
fig, ax = plt.subplots(figsize=(6.6, 3.4))
labels = [d for d, c, p in top]; vals = [p for d, c, p in top]
lo = [p - wilson(c, n)[0] for d, c, p in top]; hi = [wilson(c, n)[1] - p for d, c, p in top]
ax.barh(labels, vals, color=ACC, height=0.62, xerr=[lo, hi], error_kw=dict(ecolor=INK, lw=0.8, capsize=2))
for y, (d, c, p) in enumerate(top):
    ax.text(wilson(c, n)[1] + 1, y, f'{p:.1f}% ({c})', va='center', fontsize=9, color=INK)
ax.set_xlabel(f'Share of sites contacting the domain before consent, % (n = {n})')
ax.set_xlim(0, 95)
fig.savefig('fig2_top_domains.png', bbox_inches='tight'); plt.close(fig)

# Figure 3: sectors
sec = R['sectors']
names = list(sec.keys())[::-1]
fig, ax = plt.subplots(figsize=(6.6, 3.2))
for y, nm in enumerate(names):
    v = sec[nm]; N, k, p, ci = v['n'], v['k'], v['p'], v['ci']
    ax.plot(ci, [y, y], color=INK, lw=1.4)
    ax.plot([p], [y], 'o', color=ACC, ms=7)
    ax.text(101, y, f'{k}/{N}', va='center', fontsize=9, color=INK)
overall = R['p_cons']
ax.axvline(overall, color=GREY, ls='--', lw=1)
ax.text(overall + 0.8, len(names) - 0.45, f'all sites {overall:.1f}%', fontsize=8.5, color='#5b6670')
ax.set_yticks(range(len(names))); ax.set_yticklabels(names)
ax.set_xlim(0, 100); ax.set_xlabel('Sites with ≥1 pre-consent tracker, % with Wilson 95% CI')
fig.savefig('fig3_sectors.png', bbox_inches='tight'); plt.close(fig)
print('ok', overall)
