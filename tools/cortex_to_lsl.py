"""Cortex -> LSL bridge for EMOTIV EPOC X  (NO raw EEG, NO EmotivPRO license needed)

Connects to the local Cortex service (started by the EMOTIV Launcher), subscribes to
  'pow' = band power (theta, alpha, betaL, betaH, gamma for each of the 14 channels)
  'dev' = device info (battery, signal strength, contact quality per sensor)
and republishes them as two LSL streams:
  Emotiv_BandPower   (type 'BandPower', one float channel per 'AF3/theta', 'AF3/alpha', ...)
  Emotiv_DevQuality  (type 'DevQuality', flattened dev vector, labelled from Cortex 'cols')

Setup:   "C:\\Program Files\\PsychoPy\\python.exe" -m pip install pylsl websocket-client
Creds:   set EMOTIV_CLIENT_ID and EMOTIV_CLIENT_SECRET (from your Cortex App on emotiv.com)
Run:     python cortex_to_lsl.py            (real headset)
         python cortex_to_lsl.py --simulate (fake data, to test MATLAB/PsychoPy without a headset)
Stop:    Ctrl+C
UNTESTED against a real headset - check the printed 'cols' on first run.
"""
import json, os, ssl, sys, time, random
import pylsl

CLIENT_ID      = os.environ.get('EMOTIV_CLIENT_ID', '').strip().strip('"\'').strip()
CLIENT_SECRET  = os.environ.get('EMOTIV_CLIENT_SECRET', '').strip().strip('"\'').strip()
CORTEX_URL     = 'wss://localhost:6868'
HEADSET_ID     = ''          # '' = first headset found, or e.g. 'EPOCX-1A2B3C4D'
SESSION_STATUS = 'open'      # change to 'active' only if Cortex refuses 'open'
POW_STREAM     = 'Emotiv_BandPower'
DEV_STREAM     = 'Emotiv_DevQuality'

CHANNELS = ['AF3', 'F7', 'F3', 'FC5', 'T7', 'P7', 'O1', 'O2', 'P8', 'T8', 'FC6', 'F4', 'F8', 'AF4']
BANDS    = ['theta', 'alpha', 'betaL', 'betaH', 'gamma']


def make_outlet(name, typ, labels, source_id):
    info = pylsl.StreamInfo(name, typ, len(labels), 0, pylsl.cf_float32, source_id)
    chans = info.desc().append_child('channels')
    for lab in labels:
        chans.append_child('channel').append_child_value('label', str(lab))
    return pylsl.StreamOutlet(info)


def to_float(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return float('nan')


def flatten(x):
    out = []
    for v in x:
        out.extend(flatten(v) if isinstance(v, (list, tuple)) else [v])
    return out


def run_simulation():
    pow_labels = ['%s/%s' % (c, b) for c in CHANNELS for b in BANDS]
    pow_out = make_outlet(POW_STREAM, 'BandPower', pow_labels, 'emotiv_pow_sim')
    dev_labels = ['Battery', 'Signal'] + CHANNELS + ['BatteryPercent']
    dev_out = make_outlet(DEV_STREAM, 'DevQuality', dev_labels, 'emotiv_dev_sim')
    print('[bridge] SIMULATING band power (8 Hz) and dev quality (1 Hz). Ctrl+C to stop.')
    n = 0
    while True:
        pow_out.push_sample([abs(random.gauss(5, 2)) for _ in pow_labels])
        if n % 8 == 0:
            dev_out.push_sample([4, 2] + [4] * len(CHANNELS) + [90])
        n += 1
        time.sleep(1 / 8.0)


class Cortex:
    def __init__(self):
        import websocket
        self.websocket = websocket
        self.ws = websocket.create_connection(CORTEX_URL, sslopt={'cert_reqs': ssl.CERT_NONE})
        self._id = 0

    def call(self, method, params=None):
        self._id += 1
        rid = self._id
        self.ws.send(json.dumps({'jsonrpc': '2.0', 'id': rid, 'method': method, 'params': params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == rid:
                if 'error' in msg:
                    raise RuntimeError('%s failed: %s' % (method, msg['error']))
                return msg['result']


def run_real():
    if not CLIENT_ID or not CLIENT_SECRET:
        sys.exit('Set EMOTIV_CLIENT_ID and EMOTIV_CLIENT_SECRET first (Cortex App credentials).')
    cx = Cortex()
    print('[bridge] Connected to Cortex. Client ID: %d characters, starts with "%s". Client Secret: %d characters.'
          % (len(CLIENT_ID), CLIENT_ID[:4], len(CLIENT_SECRET)))

    # ---- ask the EMOTIV Launcher to approve this app (a box should pop up in the Launcher) ----
    creds = {'clientId': CLIENT_ID, 'clientSecret': CLIENT_SECRET}
    granted = False
    for attempt in range(60):                      # waits up to ~3 minutes
        try:
            acc = cx.call('requestAccess', creds)
            granted = bool(acc.get('accessGranted'))
            note = acc.get('message', '')
        except RuntimeError as e:
            if '-32021' in str(e):
                sys.exit('Cortex rejected the Client ID / Client Secret (error -32021).\n'
                         'Check that both were copied completely, with no spaces or quote marks, and that the\n'
                         'ID is not swapped with the secret. If unsure, create a new Cortex App on emotiv.com\n'
                         'and paste the new pair into 3_run_bridge.bat.')
            if '-32033' in str(e):
                sys.exit('Nobody is logged in to the EMOTIV Launcher. Log in with the EmotivID that created the Cortex App, then run again.')
            if '-32142' in str(e):
                sys.exit('This Cortex App is unpublished: log in to the Launcher with the SAME EmotivID that created the app, then run again.')
            if '-32102' in str(e):
                granted, note = False, 'not approved yet'
            else:
                raise
        if granted:
            print('[bridge] App approved.')
            break
        if attempt == 0:
            print('[bridge] WAITING FOR APPROVAL in the EMOTIV Launcher.')
            print('         Open the Launcher window now (restore it from the taskbar or the hidden icons next to the clock).')
            print('         A box asking you to approve this app should appear - click Approve. This window keeps waiting.')
            if note:
                print('         Cortex says:', note)
        time.sleep(3)
    if not granted:
        sys.exit('No approval received after about 3 minutes. See the troubleshooting steps and run again.')
    try:
        token = cx.call('authorize', {'clientId': CLIENT_ID, 'clientSecret': CLIENT_SECRET})['cortexToken']
    except RuntimeError as e:
        if '-32232' in str(e):
            sys.exit('Cortex says this Cortex App needs an EEG licence (error -32232).\n'
                     'This bridge only uses band power + contact quality, which do not need a licence.\n'
                     'Fix: on emotiv.com create a NEW Cortex App and leave "My App requires EEG access" UNTICKED,\n'
                     'then paste its Client ID / Client Secret into 3_run_bridge.bat and run again.')
        raise

    headset = None
    for _ in range(60):
        heads = cx.call('queryHeadsets')
        cand = [h for h in heads if not HEADSET_ID or h.get('id') == HEADSET_ID]
        if cand:
            headset = cand[0]
            if headset.get('status') == 'connected':
                break
            if headset.get('status') == 'discovered':
                cx.call('controlDevice', {'command': 'connect', 'headset': headset['id']})
        time.sleep(1)
    if not headset or headset.get('status') != 'connected':
        sys.exit('No connected headset. Check the Launcher (headset on, paired, contact quality).')
    print('[bridge] headset:', headset['id'])

    try:
        sess = cx.call('createSession', {'cortexToken': token, 'headset': headset['id'], 'status': SESSION_STATUS})
    except RuntimeError as e:
        sys.exit('Could not open a session on the headset: %s\n'
                 'If EmotivPRO is open and showing this headset, close EmotivPRO (keep the Launcher) and run again.' % e)
    sub = cx.call('subscribe', {'cortexToken': token, 'session': sess['id'], 'streams': ['pow', 'dev']})
    for f in sub.get('failure', []):
        print('[bridge] WARNING subscribe failure:', f)
    cols = {s['streamName']: s['cols'] for s in sub.get('success', [])}
    print('[bridge] cols:', json.dumps(cols))
    if 'pow' not in cols:
        sys.exit('Band power (pow) stream not available - see failure message above.')

    pow_out = make_outlet(POW_STREAM, 'BandPower', cols['pow'], 'emotiv_pow_' + headset['id'])
    dev_out = None
    cx.ws.settimeout(5)
    print('[bridge] streaming to LSL (%s, %s). Ctrl+C to stop.' % (POW_STREAM, DEV_STREAM))
    try:
        while True:
            try:
                msg = json.loads(cx.ws.recv())
            except cx.websocket.WebSocketTimeoutException:
                continue
            if 'pow' in msg:
                vals = [to_float(v) for v in msg['pow']]
                if len(vals) == len(cols['pow']):
                    pow_out.push_sample(vals)
            elif 'dev' in msg:
                vals = [to_float(v) for v in flatten(msg['dev'])]
                if dev_out is None:
                    dcols = flatten(cols.get('dev', []))   # Cortex nests the sensor names in a sub-list
                    labels = dcols if len(dcols) == len(vals) else ['dev_%d' % i for i in range(len(vals))]
                    dev_out = make_outlet(DEV_STREAM, 'DevQuality', labels, 'emotiv_dev_' + headset['id'])
                    print('[bridge] dev channels:', labels)
                if len(vals) == dev_out.get_info().channel_count():
                    dev_out.push_sample(vals)
    except KeyboardInterrupt:
        pass
    finally:
        cx.ws.close()


if __name__ == '__main__':
    run_simulation() if '--simulate' in sys.argv else run_real()
