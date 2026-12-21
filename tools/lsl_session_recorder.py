"""Local LSL session recorder for the NFT study (no EMOTIV licence needed).

Saves everything that flows over LSL during a session to plain CSV files in ..\\data\\:
  <participant>_<session>_<time>_bandpower.csv   Emotiv_BandPower  (lsl_time + 70 'AF3/theta'.. columns)
  <participant>_<session>_<time>_quality.csv     Emotiv_DevQuality (lsl_time + battery/signal/contact columns)
  <participant>_<session>_<time>_markers.csv     PsychoPy_Markers  (lsl_time, marker)
  <participant>_<session>_<time>_feedback.csv    NFT_Feedback      (lsl_time, value)  - non-zero values only + 1/s
  <participant>_<session>_<time>_info.json       start time, LSL clock at start, full stream descriptions
All timestamps are on the same LSL clock, so markers and band power line up directly.
Rows are written as they arrive (flushed), so a crash loses at most the last second.

Run:   "C:\\Program Files\\PsychoPy\\python.exe" lsl_session_recorder.py --participant 01 --session 001
       (or double-click 4_record_session.bat)
Start it BEFORE the PsychoPy experiment. It stops by itself 5 s after the EXP_END marker, or press Ctrl+C.
"""
import argparse, csv, json, os, sys, time, datetime
import pylsl

WANTED = {                      # stream name -> file suffix
    'Emotiv_BandPower': 'bandpower',
    'Emotiv_DevQuality': 'quality',
    'PsychoPy_Markers': 'markers',
    'NFT_Feedback': 'feedback',
}
FEEDBACK_KEEP_EVERY_S = 1.0     # NFT_Feedback is 10 Hz of mostly zeros: keep all non-zero + one row per second


def labels_of(info):
    out = []
    ch = info.desc().child('channels').child('channel')
    while not ch.empty():
        out.append(ch.child_value('label'))
        ch = ch.next_sibling()
    n = info.channel_count()
    return out if len(out) == n else ['ch%d' % i for i in range(n)]


class Recorder:
    def __init__(self, info, path):
        self.name = info.name()
        self.is_str = info.channel_format() == pylsl.cf_string
        flags = pylsl.proc_clocksync | (0 if self.is_str else pylsl.proc_dejitter)
        # recover=False: if the sender stops (PsychoPy restarted, MATLAB crashed) pulls raise LostError
        # instead of blocking; the stream is then re-found and recorded into a new file (suffix _2, _3 ...)
        self.inlet = pylsl.StreamInlet(info, max_buflen=360, processing_flags=flags, recover=False)
        self.inlet.open_stream(timeout=5.0)
        full = self.inlet.info(timeout=5.0)
        self.xml = full.as_xml()
        self.f = open(path, 'w', newline='', encoding='utf-8')
        self.w = csv.writer(self.f)
        if self.name == 'PsychoPy_Markers':
            self.w.writerow(['lsl_time', 'marker'])
        elif self.name == 'NFT_Feedback':
            self.w.writerow(['lsl_time', 'value'])
        else:
            self.w.writerow(['lsl_time'] + labels_of(full))
        self.f.flush()
        self.labels = labels_of(full)
        self.n = 0
        self.last_fb_keep = -1e9
        self.last = None
        self.path = path

    def pull(self):
        samples, ts = self.inlet.pull_chunk(timeout=0.0, max_samples=1024)
        for s, t in zip(samples, ts):
            if self.name == 'NFT_Feedback':
                v = float(s[0])
                if v == 0.0 and t - self.last_fb_keep < FEEDBACK_KEEP_EVERY_S:
                    continue
                self.last_fb_keep = t
                self.w.writerow(['%.6f' % t, '%g' % v])
            elif self.is_str:
                self.w.writerow(['%.6f' % t, s[0]])
            else:
                self.w.writerow(['%.6f' % t] + ['%g' % v for v in s])
            self.n += 1
            self.last = s
        if samples:
            self.f.flush()
        return samples

    def close(self):
        try:
            self.f.close()
        except Exception:
            pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--participant', default='')
    ap.add_argument('--session', default='001')
    ap.add_argument('--outdir', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data'))
    a = ap.parse_args()
    pid = (a.participant or input('Participant ID: ')).strip() or 'unknown'
    outdir = os.path.abspath(a.outdir)
    os.makedirs(outdir, exist_ok=True)
    stem = os.path.join(outdir, '%s_%s_%s' % (pid, a.session, datetime.datetime.now().strftime('%Y-%m-%d_%Hh%M.%S')))
    info = {'participant': pid, 'session': a.session, 'started_wall': datetime.datetime.now().isoformat(),
            'started_lsl_clock': pylsl.local_clock(), 'liblsl': pylsl.library_version(), 'streams': {}}
    print('[recorder] saving to %s_*.csv' % stem)
    print('[recorder] waiting for: %s' % ', '.join(WANTED))
    recs = {}            # (name, source_id) -> Recorder   (only streams currently alive)
    opened = {}          # name -> how many files opened so far (for _2, _3 suffixes)
    totals = {}          # suffix -> samples, including closed files
    last_resolve = 0.0
    last_status = time.time()
    exp_end_at = None
    try:
        while True:
            now = time.time()
            if now - last_resolve > 2.0:
                last_resolve = now
                for s in pylsl.resolve_streams(0.3):
                    key = (s.name(), s.source_id())
                    if s.name() in WANTED and key not in recs:
                        same = opened.get(s.name(), 0)
                        suffix = WANTED[s.name()] + ('' if same == 0 else '_%d' % (same + 1))
                        try:
                            r = Recorder(s, '%s_%s.csv' % (stem, suffix))
                        except Exception as e:      # stream vanished while connecting - try again next round
                            print('[recorder] could not open %s yet (%s)' % (s.name(), e))
                            continue
                        opened[s.name()] = same + 1
                        r.suffix = suffix
                        recs[key] = r
                        info['streams'][suffix] = {'name': s.name(), 'source_id': s.source_id(),
                                                   'channels': r.labels, 'xml': r.xml}
                        with open(stem + '_info.json', 'w', encoding='utf-8') as jf:
                            json.dump(info, jf, indent=1)
                        print('[recorder] + %-18s -> %s  (%d ch)' % (s.name(), os.path.basename(r.path), len(r.labels)))
            for key in list(recs):
                name, r = key[0], recs[key]
                try:
                    got = r.pull()
                except Exception as e:              # LostError: sender went away
                    print('[recorder] - %s stopped sending (%s); file closed after %d samples. '
                          'Will record it again into a new file if it comes back.' % (name, e, r.n))
                    totals[r.suffix] = r.n
                    r.close()
                    del recs[key]
                    continue
                totals[r.suffix] = r.n
                for s in got:
                    if name == 'PsychoPy_Markers':
                        m = s[0]
                        if m.split('|')[0] in ('EXP_START', 'INTRO_END', 'RUN_START', 'RUN_END', 'FEEDBACK_LOST', 'EXP_END'):
                            print('[recorder] marker: %s' % m)
                        if m == 'EXP_END':
                            exp_end_at = time.time()
            if exp_end_at and time.time() - exp_end_at > 5.0:
                print('[recorder] EXP_END received - stopping.')
                break
            if time.time() - last_status > 15:
                last_status = time.time()
                parts = ['%s=%d' % (r.suffix, r.n) for k, r in recs.items()]
                q = [r for k, r in recs.items() if k[0] == 'Emotiv_DevQuality' and r.last]
                if q:
                    lab = dict(zip(q[0].labels, q[0].last))
                    bad = [l for l, v in lab.items() if l.upper() in
                           ('AF3', 'F7', 'F3', 'FC5', 'T7', 'P7', 'O1', 'O2', 'P8', 'T8', 'FC6', 'F4', 'F8', 'AF4') and v < 3]
                    parts.append('weak contact: %s' % (','.join(bad) or 'none'))
                print('[recorder] samples ' + '  '.join(parts))
            time.sleep(0.05)
    except KeyboardInterrupt:
        print('[recorder] stopped by Ctrl+C')
    finally:
        for r in recs.values():
            r.close()
        info['stopped_wall'] = datetime.datetime.now().isoformat()
        info['samples'] = dict(totals)
        with open(stem + '_info.json', 'w', encoding='utf-8') as jf:
            json.dump(info, jf, indent=1)
        print('[recorder] saved:', json.dumps(info['samples']))


if __name__ == '__main__':
    main()
