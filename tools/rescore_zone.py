"""Re-score recorded sessions against other green-zone widths, using the gauge scores MATLAB actually sent.

score = 1 - min(d, DMAX)/DMAX with DMAX = 4.5, so "d < Z SD"  <=>  score > 1 - Z/4.5.
For each run (2-6) and condition: % of scores inside the zone, % of images with at least one score inside
(= the marker would have turned green at least once), and the number of bells the 0.8 SD rule would have rung
(smoking images, score in zone, 1.5 s apart - same rule as the experiment).
Retrospective: participants saw the 1.5 SD zone, so this is what the same EEG would have scored, not what
they would have done with a narrower target.

Run: "C:\\Program Files\\PsychoPy\\python.exe" -I rescore_zone.py <label>=<recorder stem> ...  [--csv out.csv]
"""
import sys, csv, statistics as st

DMAX = 4.5
ZONES = [0.8, 1.0, 1.25, 1.5]
REFRACTORY = 1.5


def load(stem):
    mk = [(float(t), m) for t, m in list(csv.reader(open(stem + '_markers.csv', encoding='utf-8')))[1:]]
    fb = [(float(t), float(v)) for t, v in list(csv.reader(open(stem + '_feedback.csv', encoding='utf-8')))[1:]]
    ep, cur = [], None
    for t, m in mk:
        p = m.split('|'); kv = dict(x.split('=', 1) for x in p[1:] if '=' in x)
        if p[0] == 'IMG_START':
            cur = (t, int(kv['run']), kv['cond'])
        elif p[0] == 'IMG_END' and cur:
            ep.append((cur[0], t, cur[1], cur[2])); cur = None
    return ep, fb


def main(args):
    out_rows = []
    for a in args:
        label, stem = a.split('=', 1)
        ep, fb = load(stem)
        fb.sort()
        print('\n=== %s ===' % label)
        print('run cond     n_scores  median_d | % scores in zone: ' + '  '.join('%4.2fSD' % z for z in ZONES)
              + ' | % images green >=once @0.8 | bells @1.5 / @0.8')
        allrows = {}
        for run in range(2, 7):
            for cond in ('neutral', 'smoking', 'all'):
                eps = [e for e in ep if e[2] == run and (cond == 'all' or e[3] == cond)]
                scores, img_hit, bells = [], {z: 0 for z in ZONES}, {1.5: 0, 0.8: 0}
                entries = {z: 0 for z in ZONES}   # times the marker moved INTO the green zone (incl. first score of an image)
                for s, e, _r, c in eps:
                    v = [(t, x) for t, x in fb if s <= t <= e and x == x]
                    scores += [x for _t, x in v]
                    for z in ZONES:
                        inz = [x >= 1 - z / DMAX for _t, x in v]
                        img_hit[z] += any(inz)
                        entries[z] += sum(1 for i, b in enumerate(inz) if b and (i == 0 or not inz[i - 1]))
                    if c == 'smoking':
                        for z in bells:
                            last = -1e9
                            for t, x in v:
                                if x >= 1 - z / DMAX and t - last >= REFRACTORY:
                                    bells[z] += 1; last = t
                if not scores:
                    continue
                d = [(1 - x) * DMAX for x in scores]
                pct = {z: 100.0 * sum(x >= 1 - z / DMAX for x in scores) / len(scores) for z in ZONES}
                row = dict(participant=label, run=run, cond=cond, n_images=len(eps), n_scores=len(scores),
                           median_d=round(st.median(d), 2), mean_score=round(st.mean(scores), 3),
                           **{'pct_in_%.2fSD' % z: round(pct[z], 1) for z in ZONES},
                           **{'pct_images_green_%.2fSD' % z: round(100.0 * img_hit[z] / len(eps), 1) for z in ZONES},
                           **{'zone_entries_%.2fSD' % z: entries[z] for z in ZONES},
                           **{'scores_in_%.2fSD' % z: sum(x >= 1 - z / DMAX for x in scores) for z in ZONES},
                           bells_1_5SD=bells[1.5] if cond != 'neutral' else 0, bells_0_8SD=bells[0.8] if cond != 'neutral' else 0)
                out_rows.append(row)
                print('%d   %-8s %6d     %5.2f   | %s | %5.1f %% | %s' % (
                    run, cond, len(scores), row['median_d'], '  '.join('%5.1f%%' % pct[z] for z in ZONES),
                    row['pct_images_green_0.80SD'],
                    '' if cond == 'neutral' else '%d / %d' % (bells[1.5], bells[0.8])))
        tot = [r for r in out_rows if r['participant'] == label and r['cond'] == 'all']
        n = sum(r['n_scores'] for r in tot)
        print('ALL runs 2-6: ' + '  '.join('%4.2fSD %.1f%%' % (z, sum(r['pct_in_%.2fSD' % z] * r['n_scores'] for r in tot) / n)
                                           for z in ZONES))
    if '--csv' in sys.argv:
        path = sys.argv[sys.argv.index('--csv') + 1]
        with open(path, 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys())); w.writeheader(); w.writerows(out_rows)
        print('\nsaved', path)


if __name__ == '__main__':
    a = sys.argv[1:]
    if '--csv' in a:
        i = a.index('--csv'); a = a[:i] + a[i + 2:]
    main(a)
