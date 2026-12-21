"""Check one NFT session: python check_session.py <data_dir> <recorder_stem> <psychopy_csv> [file_suffix]
file_suffix: e.g. _2 for the recorder's second set of files (after a stream restart / resumed experiment)."""
import sys, re, collections
import numpy as np, pandas as pd

ddir, stem, pcsv = sys.argv[1], sys.argv[2], sys.argv[3]
suf = sys.argv[4] if len(sys.argv) > 4 else ''
P = lambda s: f"{ddir}\\{stem}_{s}{suf}.csv"
mk = pd.read_csv(P('markers'))
bp = pd.read_csv(P('bandpower'))
q = pd.read_csv(P('quality'))
fb = pd.read_csv(P('feedback'))
ps = pd.read_csv(pcsv)

m = mk['marker'].astype(str)
kind = m.str.split('|').str[0]
print('== MARKERS ==')
print('total', len(mk), dict(collections.Counter(kind)))
_start = kind.isin(['EXP_START', 'EXP_RESUME'])          # EXP_RESUME = resume copy of the experiment
t0 = mk.lsl_time[_start].iloc[0]
print('started with', m[_start].iloc[0])
_zs = re.search(r'zone_sd=([\d.]+)', m[_start].iloc[0])
ZONE = float(_zs.group(1)) if _zs else 1.5     # sessions before 10 Dec 2026 have no zone_sd: they used 1.5 SD
print('green zone used in this session: %.1f SD (experiment %s)' % (ZONE, 'phase2_3_NFT_08SD' if _zs else 'phase2_3_NFT, 1.5 SD'))
if (kind == 'EXP_END').any():
    tend = mk.lsl_time[kind == 'EXP_END'].iloc[-1]
    print(f'start->EXP_END {(tend-t0)/60:.0f} min {(tend-t0)%60:.1f} s')
else:
    tend = mk.lsl_time.iloc[-1]
    print(f'NO EXP_END (interrupted). Last marker {(tend-t0)/60:.0f} min {(tend-t0)%60:.1f} s after start: {m.iloc[-1]}')

def field(s, k):
    r = re.search(k + r'=([^|]+)', s); return r.group(1) if r else None

# segments
segs = []
for k in ['INTRO_END', 'RUN_START', 'RUN_END', 'REST_START', 'REST_END']:
    pass
intro = mk.lsl_time[kind == 'INTRO_END'].iloc[0] - t0
print(f'intro {intro:.1f} s')
runs = {}
for _, r in mk[kind.isin(['RUN_START', 'RUN_END', 'REST_START', 'REST_END'])].iterrows():
    k = r.marker.split('|')[0]; n = int(field(r.marker, 'run'))
    runs.setdefault(n, {})[k] = r.lsl_time
for n in sorted(runs):
    d = runs[n]
    if 'RUN_END' not in d:
        d['RUN_END'] = tend
        print(f'run {n}: NOT FINISHED ({tend - d["RUN_START"]:.1f} s until the last marker)')
        continue
    s = f"run {n}: {d['RUN_END']-d['RUN_START']:.1f} s"
    if 'REST_START' in d and 'REST_END' in d:
        s += f", rest {d['REST_END']-d['REST_START']:.1f} s"
    print(s)

# images
st = mk[kind == 'IMG_START'].copy(); en = mk[kind == 'IMG_END'].copy()
print('IMG_START', len(st), 'IMG_END', len(en))
st['run'] = st.marker.map(lambda s: int(field(s, 'run')))
st['cond'] = st.marker.map(lambda s: field(s, 'cond'))
st['img'] = st.marker.map(lambda s: field(s, 'img'))
en_t = en.lsl_time.values
st['end'] = [en_t[en_t > t][0] if (en_t > t).any() else np.nan for t in st.lsl_time]
st['dur'] = st['end'] - st.lsl_time
print('per run (neutral/smoking):', {r: (int((g.cond == 'neutral').sum()), int((g.cond == 'smoking').sum()))
                                     for r, g in st.groupby('run')})
cnt = st.img.value_counts()
sm = cnt[cnt.index.str.startswith('s')]; ne = cnt[cnt.index.str.startswith('n')]
print(f'smoking images: {len(sm)} distinct, shown {sorted(set(sm))} times; neutral: {len(ne)} distinct, shown {sorted(set(ne))} times')
print(f'image duration: mean {st.dur.mean():.2f} s, min {st.dur.min():.2f}, max {st.dur.max():.2f}, n<4.8 s = {(st.dur < 4.8).sum()}')
for r, g in st[st.run > 1].groupby('run'):
    c = (g.cond.values == 'smoking').astype(int); mx = 1; cur = 1
    for i in range(1, len(c)):
        cur = cur + 1 if c[i] == c[i-1] else 1; mx = max(mx, cur)
    if mx > 3: print(f'  run {r}: max same-category streak {mx} (>3!)')

# band power
dt = np.diff(bp.lsl_time.values)
dur = bp.lsl_time.iloc[-1] - bp.lsl_time.iloc[0]
print('== BAND POWER ==')
print(f'{len(bp)} samples over {dur/60:.1f} min = {len(bp)/dur:.2f} Hz; largest gap {dt.max():.2f} s; gaps>0.5 s: {(dt > 0.5).sum()}')

# contact during runs
print('== CONTACT (during runs) ==')
inrun = np.zeros(len(q), bool)
for n, d in runs.items():
    inrun |= (q.lsl_time >= d['RUN_START']) & (q.lsl_time <= d['RUN_END'])
qq = q[inrun]
for e in ['F3', 'F4', 'O1', 'O2']:
    print(f'  {e}: min {qq[e].min():.0f}, mean {qq[e].mean():.2f}, % samples <2: {100*(qq[e] < 2).mean():.1f}')
bad = [c for c in q.columns if c not in ('lsl_time', 'Battery', 'Signal', 'OVERALL', 'BatteryPercent') and qq[c].mean() < 2]
print('  other electrodes mean <2 in runs:', bad)
for n, d in sorted(runs.items()):
    sel = qq[(qq.lsl_time >= d['RUN_START']) & (qq.lsl_time <= d['RUN_END'])]
    low = {e: round(100*(sel[e] < 2).mean(), 1) for e in ['F3', 'F4', 'O1', 'O2'] if (sel[e] < 2).any()}
    if low: print(f'  run {n} % <2: {low}')
bpct = q['BatteryPercent'].dropna()
print(f'  battery {bpct.iloc[0]:.0f}% -> {bpct.iloc[-1]:.0f}%')

# gauge from feedback stream
print('== GAUGE (feedback stream, inside images, runs 2-6) ==')
fbv = fb.dropna()
fbv = fbv[fbv.value > 0]
rows = []
for _, r in st[st.run > 1].iterrows():
    v = fbv.value[(fbv.lsl_time >= r.lsl_time) & (fbv.lsl_time < r.end)].values
    rows.append(dict(run=r.run, cond=r.cond, n=len(v), vals=v))
G = pd.DataFrame(rows)
print('images with no score:', int((G.n == 0).sum()))
for run, g in G.groupby('run'):
    out = []
    for cond in ['neutral', 'smoking']:
        v = np.concatenate(g[g.cond == cond].vals.values)
        d = 4.5 * (1 - v)
        out.append(f'{cond[0].upper()} {100*(d < ZONE).mean():.0f}% in {ZONE} SD zone, mean {v.mean():.2f}')
    v = np.concatenate(g.vals.values); d = 4.5 * (1 - v)
    out.append(f'all median d {np.median(d):.2f} SD; %d<0.8: {100*(d < 0.8).mean():.0f}%; %d<1.25: {100*(d < 1.25).mean():.0f}%')
    print(f'  run {run}: ' + ' | '.join(out))
v = np.concatenate(G.vals.values); d = 4.5 * (1 - v)
print(f'  ALL runs 2-6: median d {np.median(d):.2f} SD, {100*(d < ZONE).mean():.0f}% in the {ZONE} SD zone used; '
      f'{100*(d < 0.8).mean():.0f}% within 0.8 SD, {100*(d < 1.5).mean():.0f}% within 1.5 SD')

bells = mk[kind == 'BELL']
bc = bells.marker.map(lambda s: field(s, 'img'))
print('== BELLS ==', len(bells), 'on smoking:', int(bc.str.startswith('s').sum()),
      'per run:', dict(collections.Counter(bells.marker.map(lambda s: int(field(s, 'run'))))))

print('== PSYCHOPY CSV ==')
im = ps[ps.img.notna()]
print('image rows', len(im), '| img_cut', int(im.img_cut.fillna(False).astype(bool).sum()) if 'img_cut' in im else 'n/a',
      '| fb_lost', int(im.fb_lost.fillna(False).astype(bool).sum()), '| freeze s', im.fb_freeze_s.fillna(0).sum())
print('participant', ps.participant.dropna().unique(), 'session', ps.session.dropna().unique(), 'seed', ps.rotation_seed.dropna().unique())
