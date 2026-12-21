#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
This experiment was created using PsychoPy3 Experiment Builder (v2026.1.3),
    on December 10, 2026, at 00:10
If you publish work using this script the most relevant publication is:

    Peirce J, Gray JR, Simpson S, MacAskill M, Höchenberger R, Sogo H, Kastman E, Lindeløv JK. (2019) 
        PsychoPy2: Experiments in behavior made easy Behav Res 51: 195. 
        https://doi.org/10.3758/s13428-018-01193-y

"""

# --- Import packages ---
from psychopy import locale_setup
from psychopy import prefs
from psychopy import plugins
plugins.activatePlugins()
from psychopy import sound, gui, visual, core, data, event, logging, clock, colors, layout, hardware
from psychopy.tools import environmenttools
from psychopy.constants import (
    NOT_STARTED, STARTED, PLAYING, PAUSED, STOPPED, STOPPING, FINISHED, PRESSED, 
    RELEASED, FOREVER, priority
)

import numpy as np  # whole numpy lib is available, prepend 'np.'
from numpy import (sin, cos, tan, log, log10, pi, average,
                   sqrt, std, deg2rad, rad2deg, linspace, asarray)
from numpy.random import random, randint, normal, shuffle, choice as randchoice
import os  # handy system and path functions
import sys  # to get file system encoding

from psychopy.hardware import keyboard

# Run 'Before Experiment' code from code_setup
# ======================= NFT CONFIGURATION =======================
import os, random
import numpy as np
import pylsl
from psychopy import sound, core

MARKER_STREAM_NAME      = 'PsychoPy_Markers'   # PsychoPy -> MATLAB / recorder (plain string markers)
FEEDBACK_STREAM_NAME    = 'NFT_Feedback'       # MATLAB -> PsychoPy (1 channel, float)
REQUIRE_FEEDBACK_STREAM = True                 # False = run without MATLAB (no bell), for testing only
FEEDBACK_WAIT_S         = 30.0                 # how long to wait for MATLAB's stream at start
ZONE_SD                 = 0.8                  # green zone = mean distance < 0.8 SD from the Run-1 neutral baseline
                                               # (1.5 SD until 9 Dec 2026: too easy, 95 % in zone for M1/M2)
GAUGE_DMAX              = 4.5                  # MUST equal DMAX in nft_feedback_receiver.m (score = 1 - d/DMAX)
FEEDBACK_THRESHOLD      = 1.0 - ZONE_SD / GAUGE_DMAX   # = 0.822: bottom of the green zone; bell when value >= this
BELL_REFRACTORY_S       = 1.5                  # minimum gap between bells
BELL_RUNS               = [2, 3, 4, 5, 6]      # Run 1 = calibration, no bell
GAUGE_RUNS              = BELL_RUNS            # runs that show the feedback gauge (all images)
FREEZE_TIMEOUT_S        = 120.0                # feedback lost: freeze; stop the experiment if not back by then
N_RUNS                  = 6
N_TRIALS                = 50                   # images per run (5 s each = 250 s): 20 neutral + 30 smoking
N_NEUTRAL               = 20                   # n1-n20  (all shown in every run)
N_SMOKING               = 36                   # s1-s36  (30 per run, rotated - see build_run_order)
SMOKING_PER_RUN         = N_TRIALS - N_NEUTRAL # 30
FB_HIDE_AFTER_NAN_S     = 1.0                  # hide the gauge marker if MATLAB sends only 'no score' this long
REST_DURATION           = 90.0                 # keep equal to rest_time routine duration
REST_OPEN_AT            = 85.0                 # soft beep + "open your eyes" at this time
MAX_SAME_IN_ROW         = 3                    # pseudorandomization limit (same category in a row)
IMG_PATTERN             = 'image/%s.jpg'
BELL_FILE               = 'sounds/bell.wav'
BEEP_FILE               = 'sounds/soft_beep.wav'

# --- Setup global variables (available in all functions) ---
# create a device manager to handle hardware (keyboards, mice, mirophones, speakers, etc.)
deviceManager = hardware.DeviceManager()
# ensure that relative paths start from the same directory as this script
_thisDir = os.path.dirname(os.path.abspath(__file__))
# store info about the experiment session
psychopyVersion = '2026.1.3'
expName = 'phase2_3_NFT_08SD'  # from the Builder filename that created this script
expVersion = ''
# a list of functions to run when the experiment ends (starts off blank)
runAtExit = []
# information about this experiment
expInfo = {
    'participant': f"{randint(0, 999999):06.0f}",
    'session': '001',
    'date|hid': data.getDateStr(),
    'expName|hid': expName,
    'expVersion|hid': expVersion,
    'psychopyVersion|hid': psychopyVersion,
}

# --- Define some variables which will change depending on pilot mode ---
'''
To run in pilot mode, either use the run/pilot toggle in Builder, Coder and Runner, 
or run the experiment with `--pilot` as an argument. To change what pilot 
#mode does, check out the 'Pilot mode' tab in preferences.
'''
# work out from system args whether we are running in pilot mode
PILOTING = core.setPilotModeFromArgs()
# start off with values from experiment settings
_fullScr = True
_winSize = (1024, 768)
# if in pilot mode, apply overrides according to preferences
if PILOTING:
    # force windowed mode
    if prefs.piloting['forceWindowed']:
        _fullScr = False
        # set window size
        _winSize = prefs.piloting['forcedWindowSize']
    # replace default participant ID
    if prefs.piloting['replaceParticipantID']:
        expInfo['participant'] = 'pilot'

def showExpInfoDlg(expInfo):
    """
    Show participant info dialog.
    Parameters
    ==========
    expInfo : dict
        Information about this experiment.
    
    Returns
    ==========
    dict
        Information about this experiment.
    """
    # show participant info dialog
    dlg = gui.DlgFromDict(
        dictionary=expInfo, sortKeys=False, title=expName, alwaysOnTop=True
    )
    if dlg.OK == False:
        core.quit()  # user pressed cancel
    # return expInfo
    return expInfo


def setupData(expInfo, dataDir=None):
    """
    Make an ExperimentHandler to handle trials and saving.
    
    Parameters
    ==========
    expInfo : dict
        Information about this experiment, created by the `setupExpInfo` function.
    dataDir : Path, str or None
        Folder to save the data to, leave as None to create a folder in the current directory.    
    Returns
    ==========
    psychopy.data.ExperimentHandler
        Handler object for this experiment, contains the data to save and information about 
        where to save it to.
    """
    # remove dialog-specific syntax from expInfo
    for key, val in expInfo.copy().items():
        newKey, _ = data.utils.parsePipeSyntax(key)
        expInfo[newKey] = expInfo.pop(key)
    
    # data file name stem = absolute path + name; later add .psyexp, .csv, .log, etc
    if dataDir is None:
        dataDir = _thisDir
    filename = u'data/%s_%s_%s' % (expInfo['participant'], expName, expInfo['date'])
    # make sure filename is relative to dataDir
    if os.path.isabs(filename):
        dataDir = os.path.commonprefix([dataDir, filename])
        filename = os.path.relpath(filename, dataDir)
    
    # an ExperimentHandler isn't essential but helps with data saving
    thisExp = data.ExperimentHandler(
        name=expName, version=expVersion,
        extraInfo=expInfo, runtimeInfo=None,
        originPath='phase2_3_NFT_08SD_lastrun.py',
        savePickle=True, saveWideText=True,
        dataFileName=dataDir + os.sep + filename, sortColumns='time'
    )
    # store pilot mode in data file
    thisExp.addData('piloting', PILOTING, priority=priority.LOW)
    thisExp.setPriority('thisRow.t', priority.CRITICAL)
    thisExp.setPriority('expName', priority.LOW)
    # return experiment handler
    return thisExp


def setupLogging(filename):
    """
    Setup a log file and tell it what level to log at.
    
    Parameters
    ==========
    filename : str or pathlib.Path
        Filename to save log file and data files as, doesn't need an extension.
    
    Returns
    ==========
    psychopy.logging.LogFile
        Text stream to receive inputs from the logging system.
    """
    # set how much information should be printed to the console / app
    if PILOTING:
        logging.console.setLevel(
            prefs.piloting['pilotConsoleLoggingLevel']
        )
    else:
        logging.console.setLevel('warning')
    # save a log file for detail verbose info
    logFile = logging.LogFile(filename+'.log')
    if PILOTING:
        logFile.setLevel(
            prefs.piloting['pilotLoggingLevel']
        )
    else:
        logFile.setLevel(
            logging.getLevel('info')
        )
    
    return logFile


def setupWindow(expInfo=None, win=None):
    """
    Setup the Window
    
    Parameters
    ==========
    expInfo : dict
        Information about this experiment, created by the `setupExpInfo` function.
    win : psychopy.visual.Window
        Window to setup - leave as None to create a new window.
    
    Returns
    ==========
    psychopy.visual.Window
        Window in which to run this experiment.
    """
    if PILOTING:
        logging.debug('Fullscreen settings ignored as running in pilot mode.')
    
    if win is None:
        # if not given a window to setup, make one
        win = visual.Window(
            size=_winSize, fullscr=_fullScr, screen=0,
            winType='pyglet', allowGUI=False, allowStencil=False,
            monitor='testMonitor', color=[-0.6,-0.6,-0.6], colorSpace='rgb',
            backgroundImage='', backgroundFit='none',
            blendMode='avg', useFBO=True,
            units='height',
            checkTiming=False  # we're going to do this ourselves in a moment
        )
    else:
        # if we have a window, just set the attributes which are safe to set
        win.color = [-0.6,-0.6,-0.6]
        win.colorSpace = 'rgb'
        win.backgroundImage = ''
        win.backgroundFit = 'none'
        win.units = 'height'
    if expInfo is not None:
        # get/measure frame rate if not already in expInfo
        if win._monitorFrameRate is None:
            win._monitorFrameRate = win.getActualFrameRate(infoMsg='Attempting to measure frame rate of screen, please wait...')
        expInfo['frameRate'] = win._monitorFrameRate
    win.hideMessage()
    if PILOTING:
        # show a visual indicator if we're in piloting mode
        if prefs.piloting['showPilotingIndicator']:
            win.showPilotingIndicator()
        # always show the mouse in piloting mode
        if prefs.piloting['forceMouseVisible']:
            win.mouseVisible = True
    
    return win


def setupDevices(expInfo, thisExp, win):
    """
    Setup whatever devices are available (mouse, keyboard, speaker, eyetracker, etc.) and add them to 
    the device manager (deviceManager)
    
    Parameters
    ==========
    expInfo : dict
        Information about this experiment, created by the `setupExpInfo` function.
    thisExp : psychopy.data.ExperimentHandler
        Handler object for this experiment, contains the data to save and information about 
        where to save it to.
    win : psychopy.visual.Window
        Window in which to run this experiment.
    Returns
    ==========
    bool
        True if completed successfully.
    """
    # --- Setup input devices ---
    ioConfig = {}
    ioSession = ioServer = eyetracker = None
    
    # store ioServer object in the device manager
    deviceManager.ioServer = ioServer
    
    # create a default keyboard (e.g. to check for escape)
    if deviceManager.getDevice('defaultKeyboard') is None:
        deviceManager.addDevice(
            deviceClass='keyboard', deviceName='defaultKeyboard', backend='ptb'
        )
    # return True if completed successfully
    return True

def pauseExperiment(thisExp, win=None, timers=[], currentRoutine=None):
    """
    Pause this experiment, preventing the flow from advancing to the next routine until resumed.
    
    Parameters
    ==========
    thisExp : psychopy.data.ExperimentHandler
        Handler object for this experiment, contains the data to save and information about 
        where to save it to.
    win : psychopy.visual.Window
        Window for this experiment.
    timers : list, tuple
        List of timers to reset once pausing is finished.
    currentRoutine : psychopy.data.Routine
        Current Routine we are in at time of pausing, if any. This object tells PsychoPy what Components to pause/play/dispatch.
    """
    # if we are not paused, do nothing
    if thisExp.status != PAUSED:
        return
    
    # start a timer to figure out how long we're paused for
    pauseTimer = core.Clock()
    # pause any playback components
    if currentRoutine is not None:
        for comp in currentRoutine.getPlaybackComponents():
            comp.pause()
    # make sure we have a keyboard
    defaultKeyboard = deviceManager.getDevice('defaultKeyboard')
    if defaultKeyboard is None:
        defaultKeyboard = deviceManager.addKeyboard(
            deviceClass='keyboard',
            deviceName='defaultKeyboard',
            backend='PsychToolbox',
        )
    # run a while loop while we wait to unpause
    while thisExp.status == PAUSED:
        # check for quit (typically the Esc key)
        if defaultKeyboard.getKeys(keyList=['escape']):
            endExperiment(thisExp, win=win)
        # dispatch messages on response components
        if currentRoutine is not None:
            for comp in currentRoutine.getDispatchComponents():
                comp.device.dispatchMessages()
        # sleep 1ms so other threads can execute
        clock.time.sleep(0.001)
    # if stop was requested while paused, quit
    if thisExp.status == FINISHED:
        endExperiment(thisExp, win=win)
    # resume any playback components
    if currentRoutine is not None:
        for comp in currentRoutine.getPlaybackComponents():
            comp.play()
    # reset any timers
    for timer in timers:
        timer.addTime(-pauseTimer.getTime())


def run(expInfo, thisExp, win, globalClock=None, thisSession=None):
    """
    Run the experiment flow.
    
    Parameters
    ==========
    expInfo : dict
        Information about this experiment, created by the `setupExpInfo` function.
    thisExp : psychopy.data.ExperimentHandler
        Handler object for this experiment, contains the data to save and information about 
        where to save it to.
    psychopy.visual.Window
        Window in which to run this experiment.
    globalClock : psychopy.core.clock.Clock or None
        Clock to get global time from - supply None to make a new one.
    thisSession : psychopy.session.Session or None
        Handle of the Session object this experiment is being run from, if any.
    """
    # mark experiment as started
    thisExp.status = STARTED
    # update experiment info
    expInfo['date'] = data.getDateStr()
    expInfo['expName'] = expName
    expInfo['expVersion'] = expVersion
    expInfo['psychopyVersion'] = psychopyVersion
    # make sure window is set to foreground to prevent losing focus
    win.winHandle.activate()
    # make sure variables created by exec are available globally
    exec = environmenttools.setExecEnvironment(globals())
    # get device handles from dict of input devices
    ioServer = deviceManager.ioServer
    # get/create a default keyboard (e.g. to check for escape)
    defaultKeyboard = deviceManager.getDevice('defaultKeyboard')
    if defaultKeyboard is None:
        deviceManager.addDevice(
            deviceClass='keyboard', deviceName='defaultKeyboard', backend='PsychToolbox'
        )
    eyetracker = deviceManager.getDevice('eyetracker')
    # make sure we're running in the directory for this experiment
    os.chdir(_thisDir)
    # get filename from ExperimentHandler for convenience
    filename = thisExp.dataFileName
    frameTolerance = 0.001  # how close to onset before 'same' frame
    endExpNow = False  # flag for 'escape' or other condition => quit the exp
    # get frame duration from frame rate in expInfo
    if 'frameRate' in expInfo and expInfo['frameRate'] is not None:
        frameDur = 1.0 / round(expInfo['frameRate'])
    else:
        frameDur = 1.0 / 60.0  # could not measure, so guess
    
    # Start Code - component code to be run after the window creation
    
    # --- Initialize components for Routine "introduction" ---
    # Run 'Begin Experiment' code from code_setup
    # ---------------- LSL: marker outlet ----------------
    marker_info = pylsl.StreamInfo(MARKER_STREAM_NAME, 'Markers', 1, 0, pylsl.cf_string,
                                   'psychopy_nft_%s' % expInfo['participant'])
    marker_outlet = pylsl.StreamOutlet(marker_info)
    
    # Numeric copy of every marker for MATLAB: [code, run, trial, cond(1=neutral, 2=smoking), img number (s12 -> 12)].
    # (MATLAB's LSL toolbox corrupts memory when reading TEXT samples - it crashed on 30 Nov 2026.)
    MARKER_CODES = {'EXP_START': 1, 'INTRO_END': 2, 'FIX_START': 3, 'FIX_END': 4, 'RUN_START': 5,
                    'IMG_START': 6, 'IMG_END': 7, 'RUN_END': 8, 'REST_START': 9, 'REST_BEEP': 10,
                    'REST_END': 11, 'BELL': 12, 'FEEDBACK_LOST': 13, 'EXP_END': 14, 'FEEDBACK_BACK': 15,
                    'FREEZE_START': 16, 'FREEZE_END': 17, 'EXP_ABORTED': 18, 'RUN_IMAGES': 19}
    code_info = pylsl.StreamInfo('PsychoPy_MarkerCodes', 'Markers', 5, 0, pylsl.cf_float32,
                                 'psychopy_nft_codes_%s_%s' % (expInfo['participant'], expInfo['session']))
    code_outlet = pylsl.StreamOutlet(code_info)
    
    def push_marker(msg):
        marker_outlet.push_sample([msg])
        _p = msg.split('|')
        _kv = dict(_t.split('=', 1) for _t in _p[1:] if '=' in _t)
        def _num(k):
            try:
                return float(_kv[k])
            except (KeyError, ValueError):
                return float('nan')
        try:
            _imgn = float(_kv['img'][1:])
        except (KeyError, ValueError):
            _imgn = float('nan')
        code_outlet.push_sample([float(MARKER_CODES.get(_p[0], 0)), _num('run'), _num('trial'),
                                 {'neutral': 1.0, 'smoking': 2.0}.get(_kv.get('cond'), 0.0), _imgn])
    
    # ---------------- LSL: feedback inlet (from MATLAB) ----------------
    fb_inlet = None
    _resolve = getattr(pylsl, 'resolve_byprop', None) or getattr(pylsl, 'resolve_by_property')
    _found = _resolve('name', FEEDBACK_STREAM_NAME, 1, FEEDBACK_WAIT_S)
    if _found:
        # recover=False: if MATLAB's stream disappears, pulls raise LostError instead of hanging forever
        fb_inlet = pylsl.StreamInlet(_found[0], max_buflen=10, recover=False)
        fb_inlet.open_stream(timeout=5.0)   # fail now (not at the first image) if MATLAB is already gone
        print('[NFT] Connected to feedback stream "%s"' % FEEDBACK_STREAM_NAME)
    elif REQUIRE_FEEDBACK_STREAM:
        raise RuntimeError('Feedback stream "%s" not found. Start the MATLAB feedback script first '
                           '(or set REQUIRE_FEEDBACK_STREAM = False to test without it).' % FEEDBACK_STREAM_NAME)
    else:
        print('[NFT] WARNING: feedback stream not found - running WITHOUT bell feedback')
    
    import threading, time as _time
    # lost = MATLAB's feedback stream is gone right now; lost_img = lost at any moment during the current image
    fb_state = {'inlet': fb_inlet, 'lost': False, 'lost_at': None, 'lost_img': False,
                'new': None, 'searching': False}
    
    def _fb_reconnect():
        """Background thread: wait for MATLAB's feedback stream to come back (the watchdog restarts MATLAB)."""
        while fb_state['lost'] and fb_state['new'] is None:
            try:
                _f = _resolve('name', FEEDBACK_STREAM_NAME, 1, 2.0)
                if _f:
                    _inl = pylsl.StreamInlet(_f[0], max_buflen=10, recover=False)
                    _inl.open_stream(timeout=5.0)
                    fb_state['new'] = _inl
            except Exception:
                _time.sleep(1.0)
        fb_state['searching'] = False
    
    def poll_feedback():
        """Return all feedback values received since the last call (empty list if none)."""
        if fb_state['new'] is not None:                      # MATLAB is back
            fb_state['inlet'], fb_state['new'] = fb_state['new'], None
            fb_state['lost'] = False
            fb_state['lost_at'] = None
            push_marker('FEEDBACK_BACK')
            print('[NFT] feedback stream is back - gauge and bell active again.')
            logging.warning('NFT feedback stream reconnected')
        if fb_state['inlet'] is None or fb_state['lost']:
            return []
        try:
            samples, _ts = fb_state['inlet'].pull_chunk(timeout=0.0, max_samples=256)
        except Exception as e:   # pylsl LostError: MATLAB stopped or crashed
            fb_state['lost'] = True
            fb_state['lost_img'] = True
            fb_state['lost_at'] = core.getTime()
            push_marker('FEEDBACK_LOST')
            gauge_state['target'] = None          # hide the marker instead of freezing it
            gauge_marker.opacity = 0.0
            print('[NFT] WARNING: feedback stream lost (%s) - waiting for MATLAB to restart.' % e)
            logging.warning('NFT feedback stream lost: %s' % e)
            if not fb_state['searching']:
                fb_state['searching'] = True
                threading.Thread(target=_fb_reconnect, daemon=True).start()
            return []
        return [float(s[0]) for s in samples] if samples else []
    
    # small notice at the bottom of the screen while feedback is missing (DRAFT wording - adjust as needed)
    FB_ALERT_AFTER_S = 3.0
    fb_alert = visual.TextStim(win, text='Feedback paused - please keep looking at the pictures.',
                               pos=(0, -0.45), height=0.025, color=[0.3, 0.3, 0.3], name='fb_alert')
    
    # ---------------- Stimulus lists ----------------
    # 20 neutral (n1-n20) + 36 smoking (s1-s36). Every run is still 50 images x 5 s (run time unchanged):
    #   all 20 neutral + 30 of the 36 smoking images.
    #   Run 1 (baseline): fixed order n1-n10, s1-s20, n11-n20, s21-s30 - identical to the sessions before Dec 2026.
    #   Runs 2-6: s31-s36 + 24 of s1-s30. s1-s30 are split at random (new split per participant, seed saved) into
    #   5 groups of 6; each of runs 2-6 leaves out a different group. Over the session every smoking image is
    #   shown exactly 5 times and every neutral image 6 times.
    NEUTRAL_IMAGES = ['n%d' % i for i in range(1, N_NEUTRAL + 1)]
    SMOKING_IMAGES = ['s%d' % i for i in range(1, N_SMOKING + 1)]
    ALL_IMAGES = [('neutral', i) for i in NEUTRAL_IMAGES] + [('smoking', i) for i in SMOKING_IMAGES]
    _missing = [IMG_PATTERN % i for _c, i in ALL_IMAGES if not os.path.isfile(IMG_PATTERN % i)]
    if _missing:
        raise FileNotFoundError('Missing image files: %s' % ', '.join(_missing))
    
    ROTATION_SEED = random.randrange(1, 10**9)          # saved in the data file and in the RUN_IMAGES markers
    _rot = random.Random(ROTATION_SEED)
    _run1_smoke = SMOKING_IMAGES[:SMOKING_PER_RUN]       # s1-s30
    _pool = list(_run1_smoke)
    _rot.shuffle(_pool)
    _n_drop = N_SMOKING - SMOKING_PER_RUN                # 6
    SMOKE_OMITTED = {1: SMOKING_IMAGES[SMOKING_PER_RUN:]}   # Run 1 leaves out s31-s36
    for _r in range(2, N_RUNS + 1):
        SMOKE_OMITTED[_r] = sorted(_pool[(_r - 2) * _n_drop:(_r - 1) * _n_drop], key=lambda s: int(s[1:]))
    _times_shown = {s: sum(s not in SMOKE_OMITTED[r] for r in range(1, N_RUNS + 1)) for s in SMOKING_IMAGES}
    if set(_times_shown.values()) != {N_RUNS - 1}:
        raise RuntimeError('Smoking-image rotation is unbalanced: %s' % _times_shown)
    
    def _max_same_run(seq):
        best = cur = 1
        for a, b in zip(seq, seq[1:]):
            cur = cur + 1 if a[0] == b[0] else 1
            best = max(best, cur)
        return best
    
    def build_run_order(run_idx):
        """Run 1 (idx 0): fixed n1-n10, s1-s20, n11-n20, s21-s30. Runs 2-6: all neutral + 30 rotated smoking, pseudorandom."""
        if run_idx == 0:
            order = ([('neutral', 'n%d' % i) for i in range(1, 11)] +
                     [('smoking', 's%d' % i) for i in range(1, 21)] +
                     [('neutral', 'n%d' % i) for i in range(11, 21)] +
                     [('smoking', 's%d' % i) for i in range(21, 31)])
        else:
            items = [(c, i) for c, i in ALL_IMAGES if i not in SMOKE_OMITTED[run_idx + 1]]
            for _attempt in range(100000):
                random.shuffle(items)
                if _max_same_run(items) <= MAX_SAME_IN_ROW:
                    break
            else:
                raise RuntimeError('Could not build a pseudorandom order')
            order = items
        _nn = sum(1 for c, _i in order if c == 'neutral')
        if len(order) != N_TRIALS or _nn != N_NEUTRAL or len(set(i for _c, i in order)) != N_TRIALS:
            raise RuntimeError('Run %d order is wrong: %d images, %d neutral' % (run_idx + 1, len(order), _nn))
        return order
    
    # ---------------- Sounds ----------------
    bell_snd = sound.Sound(BELL_FILE)
    beep_snd = sound.Sound(BEEP_FILE)
    
    # ---------------- State ----------------
    last_bell_time = -1e9
    run_idx = 0
    run_num = 1
    run_order = []
    bell_enabled_run = False
    trial_idx = 0
    cond = 'neutral'
    img_id = 'n1'
    img_file = IMG_PATTERN % 'n1'
    bell_count = 0
    fb_max = None
    rest_msg = ''
    rest_beep_played = False
    
    # ---------------- Feedback gauge (thermometer beside the image) ----------------
    # MATLAB sends a score 0..1 (1 = band power matches this participant's neutral-image baseline).
    # The marker shows the score; the green zone is [FEEDBACK_THRESHOLD, 1]. NaN from MATLAB = no score yet.
    GAUGE_POS    = (0.50, 0.0)       # right of the image (image is 0.7 x 0.7 at the centre, 'height' units)
    GAUGE_W      = 0.05
    GAUGE_H      = 0.60
    GAUGE_SMOOTH = 0.15              # fraction of the gap the marker closes per frame (lower = smoother/slower)
    _gx, _gy = GAUGE_POS
    _gbot = _gy - GAUGE_H / 2.0
    gauge_target = visual.Rect(win, width=GAUGE_W, height=GAUGE_H * (1 - FEEDBACK_THRESHOLD),
                               pos=(_gx, _gbot + GAUGE_H * (1 + FEEDBACK_THRESHOLD) / 2.0),
                               fillColor=[-0.5, 0.4, -0.5], lineColor=None, name='gauge_target')
    gauge_frame = visual.Rect(win, width=GAUGE_W, height=GAUGE_H, pos=GAUGE_POS,
                              fillColor=None, lineColor='white', lineWidth=2, name='gauge_frame')
    gauge_marker = visual.Rect(win, width=GAUGE_W * 1.8, height=0.012, pos=(_gx, _gbot),
                               fillColor='white', lineColor=None, opacity=0.0, name='gauge_marker')
    gauge_parts = [gauge_target, gauge_frame, gauge_marker]
    gauge_state = {'target': None, 'shown': None}
    
    def gauge_show(on):
        """Show/hide the gauge; the marker stays hidden until the first score of this image arrives."""
        for _g in gauge_parts:
            _g.setAutoDraw(on)
        gauge_state['target'] = None
        gauge_state['shown'] = None
        gauge_marker.opacity = 0.0
    
    def gauge_update(value):
        gauge_state['target'] = min(1.0, max(0.0, float(value)))
    
    def gauge_step():
        """Call every frame: move the marker smoothly towards the latest score."""
        tgt = gauge_state['target']
        if tgt is None:
            return
        cur = gauge_state['shown']
        cur = tgt if cur is None else cur + GAUGE_SMOOTH * (tgt - cur)
        gauge_state['shown'] = cur
        gauge_marker.pos = (_gx, _gbot + GAUGE_H * cur)
        gauge_marker.fillColor = [-0.6, 1.0, -0.6] if cur >= FEEDBACK_THRESHOLD else 'white'
        gauge_marker.opacity = 1.0
    
    # ---------------- Freeze when MATLAB's feedback is lost ----------------
    # The run must not continue without feedback: the screen freezes on a neutral pause message until MATLAB is
    # back (the 3b watchdog restarts it), then the run continues with the NEXT image. If it is not back within
    # FREEZE_TIMEOUT_S, or the experimenter presses Esc, the experiment stops (data are saved).
    freeze_text = visual.TextStim(win, text='Short pause - please wait.\n\nThe task will continue in a moment.',
                                  height=0.045, color='white', wrapWidth=1.2, name='freeze_text')   # DRAFT wording
    freeze_info = visual.TextStim(win, text='', pos=(0, -0.44), height=0.02, color=[-0.2, -0.2, -0.2],
                                  wrapWidth=1.6, name='freeze_info')
    
    def feedback_freeze(hide=()):
        """Block until MATLAB's feedback is back. Returns ('back' or 'stop', seconds frozen)."""
        push_marker('FREEZE_START|run=%d|trial=%d' % (run_num, trial_idx + 1))
        print('[NFT] FEEDBACK LOST - run frozen, waiting for MATLAB (max %d s, Esc = stop).' % FREEZE_TIMEOUT_S)
        for _s in hide:
            _s.setAutoDraw(False)
        _kb = deviceManager.getDevice('defaultKeyboard')
        if _kb is not None:
            _kb.clearEvents()
        _t0 = core.getTime()
        result = 'stop'
        _got = 0
        while True:
            _el = core.getTime() - _t0
            _vals = poll_feedback()               # swaps in MATLAB's new stream as soon as it is found
            if not fb_state['lost']:
                _got += len(_vals)                # resume only once MATLAB streams steadily (>= ~1 s of samples),
                if _got >= 10:                    # so the first image after the pause gets its feedback
                    result = 'back'
                    break
            if _el > FREEZE_TIMEOUT_S:
                break
            if _kb is not None and _kb.getKeys(keyList=['escape']):
                break
            freeze_info.text = ('Feedback from MATLAB lost - waiting for it to restart (%d s of max %d s). '
                                'Esc = stop the experiment.' % (_el, FREEZE_TIMEOUT_S))
            freeze_text.draw()
            freeze_info.draw()
            win.flip()
        _dur = core.getTime() - _t0
        push_marker('FREEZE_END|run=%d|trial=%d|result=%s|dur=%.1f' % (run_num, trial_idx + 1, result, _dur))
        print('[NFT] freeze ended after %.1f s: %s' % (_dur, 'feedback is back, run continues' if result == 'back'
                                                        else 'experiment STOPPED (no feedback)'))
        if result == 'stop':
            push_marker('EXP_ABORTED|reason=feedback_lost|run=%d|trial=%d' % (run_num, trial_idx + 1))
            push_marker('EXP_END')                 # lets the recorder and MATLAB stop by themselves
            thisExp.status = FINISHED
        return result, _dur
    
    text = visual.TextStim(win=win, name='text',
        text='Welcome to the neurofeedback session. \n\nPlease sit comfortably and keep your attention focused on the point displayed on the screen and respond to each image as naturally and accurately as possible.\n \nTry to remain relaxed, attentive and still throughout the session. ',
        font='Arial',
        pos=(0, 0), draggable=False, height=0.05, wrapWidth=None, ori=0.0, 
        color='white', colorSpace='rgb', opacity=None, 
        languageStyle='LTR',
        depth=-1.0);
    
    # --- Initialize components for Routine "fixation" ---
    Fixationtext = visual.TextStim(win=win, name='Fixationtext',
        text='+',
        font='Arial',
        pos=(0, 0), draggable=False, height=0.08, wrapWidth=None, ori=0.0, 
        color='white', colorSpace='rgb', opacity=None, 
        languageStyle='LTR',
        depth=-1.0);
    
    # --- Initialize components for Routine "imageTrial" ---
    image = visual.ImageStim(
        win=win,
        name='image', 
        image='default.png', mask=None, anchor='center',
        ori=0.0, pos=(0, 0), draggable=False, size=(0.7, 0.7),
        color='white', colorSpace='rgb', opacity=None,
        flipHoriz=False, flipVert=False,
        texRes=128.0, interpolate=True, depth=-1.0)
    
    # --- Initialize components for Routine "rest_time" ---
    rest_text = visual.TextStim(win=win, name='rest_text',
        text='',
        font='Arial',
        pos=(0, 0), draggable=False, height=0.045, wrapWidth=1.2, ori=0.0, 
        color=[0.4,0.4,0.4], colorSpace='rgb', opacity=None, 
        languageStyle='LTR',
        depth=-1.0);
    
    # --- Initialize components for Routine "end" ---
    end_text = visual.TextStim(win=win, name='end_text',
        text='Thank you for participating.',
        font='Arial',
        pos=(0, 0), draggable=False, height=0.05, wrapWidth=None, ori=0.0, 
        color='white', colorSpace='rgb', opacity=None, 
        languageStyle='LTR',
        depth=-1.0);
    
    # create some handy timers
    
    # global clock to track the time since experiment started
    if globalClock is None:
        # create a clock if not given one
        globalClock = core.Clock()
    if isinstance(globalClock, str):
        # if given a string, make a clock accoridng to it
        if globalClock == 'float':
            # get timestamps as a simple value
            globalClock = core.Clock(format='float')
        elif globalClock == 'iso':
            # get timestamps in ISO format
            globalClock = core.Clock(format='%Y-%m-%d_%H:%M:%S.%f%z')
        else:
            # get timestamps in a custom format
            globalClock = core.Clock(format=globalClock)
    if ioServer is not None:
        ioServer.syncClock(globalClock)
    logging.setDefaultClock(globalClock)
    if eyetracker is not None:
        eyetracker.enableEventReporting()
    # routine timer to track time remaining of each (possibly non-slip) routine
    routineTimer = core.Clock()
    win.flip()  # flip window to reset last flip timer
    # store the exact time the global clock started
    expInfo['expStart'] = data.getDateStr(
        format='%Y-%m-%d %Hh%M.%S.%f %z', fractionalSecondDigits=6
    )
    
    # --- Prepare to start Routine "introduction" ---
    # create an object to store info about Routine introduction
    introduction = data.Routine(
        name='introduction',
        components=[text],
    )
    introduction.status = NOT_STARTED
    continueRoutine = True
    # update component parameters for each repeat
    # Run 'Begin Routine' code from code_setup
    win.callOnFlip(push_marker, 'EXP_START|participant=%s|session=%s|zone_sd=%.2f' % (expInfo['participant'], expInfo['session'], ZONE_SD))
    
    # store start times for introduction
    introduction.tStartRefresh = win.getFutureFlipTime(clock=globalClock)
    introduction.tStart = globalClock.getTime(format='float')
    introduction.status = STARTED
    thisExp.addData('introduction.started', introduction.tStart)
    introduction.maxDuration = 30.0
    # keep track of which components have finished
    introductionComponents = introduction.components
    for thisComponent in introduction.components:
        thisComponent.tStart = None
        thisComponent.tStop = None
        thisComponent.tStartRefresh = None
        thisComponent.tStopRefresh = None
        if hasattr(thisComponent, 'status'):
            thisComponent.status = NOT_STARTED
    # reset timers
    t = 0
    _timeToFirstFrame = win.getFutureFlipTime(clock="now")
    frameN = -1
    
    # --- Run Routine "introduction" ---
    thisExp.currentRoutine = introduction
    introduction.forceEnded = routineForceEnded = not continueRoutine
    while continueRoutine and routineTimer.getTime() < 30.0:
        # get current time
        t = routineTimer.getTime()
        tThisFlip = win.getFutureFlipTime(clock=routineTimer)
        tThisFlipGlobal = win.getFutureFlipTime(clock=None)
        frameN = frameN + 1  # number of completed frames (so 0 is the first frame)
        # update/draw components on each frame
        # is it time to end the Routine? (based on local clock)
        if tThisFlip > introduction.maxDuration-frameTolerance:
            introduction.maxDurationReached = True
            continueRoutine = False
        
        # *text* updates
        
        # if text is starting this frame...
        if text.status == NOT_STARTED and tThisFlip >= 0.0-frameTolerance:
            # keep track of start time/frame for later
            text.frameNStart = frameN  # exact frame index
            text.tStart = t  # local t and not account for scr refresh
            text.tStartRefresh = tThisFlipGlobal  # on global time
            win.timeOnFlip(text, 'tStartRefresh')  # time at next scr refresh
            # add timestamp to datafile
            thisExp.timestampOnFlip(win, 'text.started')
            # update status
            text.status = STARTED
            text.setAutoDraw(True)
        
        # if text is active this frame...
        if text.status == STARTED:
            # update params
            pass
        
        # if text is stopping this frame...
        if text.status == STARTED:
            # is it time to stop? (based on global clock, using actual start)
            if tThisFlipGlobal > text.tStartRefresh + 30.0-frameTolerance:
                # keep track of stop time/frame for later
                text.tStop = t  # not accounting for scr refresh
                text.tStopRefresh = tThisFlipGlobal  # on global time
                text.frameNStop = frameN  # exact frame index
                # add timestamp to datafile
                thisExp.timestampOnFlip(win, 'text.stopped')
                # update status
                text.status = FINISHED
                text.setAutoDraw(False)
        
        # check for quit (typically the Esc key)
        if defaultKeyboard.getKeys(keyList=["escape"]):
            thisExp.status = FINISHED
        if thisExp.status == FINISHED or endExpNow:
            endExperiment(thisExp, win=win)
            return
        # pause experiment here if requested
        if thisExp.status == PAUSED:
            pauseExperiment(
                thisExp=thisExp, 
                win=win, 
                timers=[routineTimer, globalClock], 
                currentRoutine=introduction,
            )
            # skip the frame we paused on
            continue
        
        # has a Component requested the Routine to end?
        if not continueRoutine:
            introduction.forceEnded = routineForceEnded = True
        # has the Routine been forcibly ended?
        if introduction.forceEnded or routineForceEnded:
            break
        # has every Component finished?
        continueRoutine = False
        for thisComponent in introduction.components:
            if hasattr(thisComponent, "status") and thisComponent.status != FINISHED:
                continueRoutine = True
                break  # at least one component has not yet finished
        
        # refresh the screen
        if continueRoutine:  # don't flip if this routine is over or we'll get a blank screen
            win.flip()
    
    # --- Ending Routine "introduction" ---
    for thisComponent in introduction.components:
        if hasattr(thisComponent, "setAutoDraw"):
            thisComponent.setAutoDraw(False)
    # store stop times for introduction
    introduction.tStop = globalClock.getTime(format='float')
    introduction.tStopRefresh = tThisFlipGlobal
    thisExp.addData('introduction.stopped', introduction.tStop)
    # Run 'End Routine' code from code_setup
    # repeat the session info here: EXP_START is sent before LabRecorder can connect
    push_marker('INTRO_END|participant=%s|session=%s|zone_sd=%.2f' % (expInfo['participant'], expInfo['session'], ZONE_SD))
    thisExp.addData('zone_sd', ZONE_SD)
    thisExp.addData('feedback_threshold', round(FEEDBACK_THRESHOLD, 4))
    
    # using non-slip timing so subtract the expected duration of this Routine (unless ended on request)
    if introduction.maxDurationReached:
        routineTimer.addTime(-introduction.maxDuration)
    elif introduction.forceEnded:
        routineTimer.reset()
    else:
        routineTimer.addTime(-30.000000)
    thisExp.nextEntry()
    
    # set up handler to look after randomisation of conditions etc
    runs = data.TrialHandler2(
        name='runs',
        nReps=6, 
        method='sequential', 
        extraInfo=expInfo, 
        originPath=-1, 
        trialList=[None], 
        seed=None, 
        isTrials=False, 
    )
    thisExp.addLoop(runs)  # add the loop to the experiment
    thisRun = runs.trialList[0]  # so we can initialise stimuli with some values
    # abbreviate parameter names if possible (e.g. rgb = thisRun.rgb)
    if thisRun != None:
        for paramName in thisRun:
            globals()[paramName] = thisRun[paramName]
    
    for thisRun in runs:
        runs.status = STARTED
        if hasattr(thisRun, 'status'):
            thisRun.status = STARTED
        currentLoop = runs
        thisExp.timestampOnFlip(win, 'thisRow.t', format=globalClock.format)
        # abbreviate parameter names if possible (e.g. rgb = thisRun.rgb)
        if thisRun != None:
            for paramName in thisRun:
                globals()[paramName] = thisRun[paramName]
        
        # --- Prepare to start Routine "fixation" ---
        # create an object to store info about Routine fixation
        fixation = data.Routine(
            name='fixation',
            components=[Fixationtext],
        )
        fixation.status = NOT_STARTED
        continueRoutine = True
        # update component parameters for each repeat
        # Run 'Begin Routine' code from code_fix
        run_idx = runs.thisN
        run_num = run_idx + 1
        run_order = build_run_order(run_idx)
        bell_enabled_run = (run_num in BELL_RUNS)
        thisExp.addData('run', run_num)
        thisExp.addData('run_order', ' '.join(i for _c, i in run_order))
        thisExp.addData('smoke_omitted', ' '.join(SMOKE_OMITTED[run_num]))
        thisExp.addData('rotation_seed', ROTATION_SEED)
        win.callOnFlip(push_marker, 'FIX_START|run=%d' % run_num)
        win.callOnFlip(push_marker, 'RUN_IMAGES|run=%d|seed=%d|omitted=%s' % (run_num, ROTATION_SEED, ','.join(SMOKE_OMITTED[run_num])))
        
        # store start times for fixation
        fixation.tStartRefresh = win.getFutureFlipTime(clock=globalClock)
        fixation.tStart = globalClock.getTime(format='float')
        fixation.status = STARTED
        thisExp.addData('fixation.started', fixation.tStart)
        fixation.maxDuration = 2.0
        # keep track of which components have finished
        fixationComponents = fixation.components
        for thisComponent in fixation.components:
            thisComponent.tStart = None
            thisComponent.tStop = None
            thisComponent.tStartRefresh = None
            thisComponent.tStopRefresh = None
            if hasattr(thisComponent, 'status'):
                thisComponent.status = NOT_STARTED
        # reset timers
        t = 0
        _timeToFirstFrame = win.getFutureFlipTime(clock="now")
        frameN = -1
        
        # --- Run Routine "fixation" ---
        thisExp.currentRoutine = fixation
        fixation.forceEnded = routineForceEnded = not continueRoutine
        while continueRoutine and routineTimer.getTime() < 2.0:
            # if trial has changed, end Routine now
            if hasattr(thisRun, 'status') and thisRun.status == STOPPING:
                continueRoutine = False
            # get current time
            t = routineTimer.getTime()
            tThisFlip = win.getFutureFlipTime(clock=routineTimer)
            tThisFlipGlobal = win.getFutureFlipTime(clock=None)
            frameN = frameN + 1  # number of completed frames (so 0 is the first frame)
            # update/draw components on each frame
            # is it time to end the Routine? (based on local clock)
            if tThisFlip > fixation.maxDuration-frameTolerance:
                fixation.maxDurationReached = True
                continueRoutine = False
            
            # *Fixationtext* updates
            
            # if Fixationtext is starting this frame...
            if Fixationtext.status == NOT_STARTED and tThisFlip >= 0.0-frameTolerance:
                # keep track of start time/frame for later
                Fixationtext.frameNStart = frameN  # exact frame index
                Fixationtext.tStart = t  # local t and not account for scr refresh
                Fixationtext.tStartRefresh = tThisFlipGlobal  # on global time
                win.timeOnFlip(Fixationtext, 'tStartRefresh')  # time at next scr refresh
                # add timestamp to datafile
                thisExp.timestampOnFlip(win, 'Fixationtext.started')
                # update status
                Fixationtext.status = STARTED
                Fixationtext.setAutoDraw(True)
            
            # if Fixationtext is active this frame...
            if Fixationtext.status == STARTED:
                # update params
                pass
            
            # if Fixationtext is stopping this frame...
            if Fixationtext.status == STARTED:
                # is it time to stop? (based on global clock, using actual start)
                if tThisFlipGlobal > Fixationtext.tStartRefresh + 2.0-frameTolerance:
                    # keep track of stop time/frame for later
                    Fixationtext.tStop = t  # not accounting for scr refresh
                    Fixationtext.tStopRefresh = tThisFlipGlobal  # on global time
                    Fixationtext.frameNStop = frameN  # exact frame index
                    # add timestamp to datafile
                    thisExp.timestampOnFlip(win, 'Fixationtext.stopped')
                    # update status
                    Fixationtext.status = FINISHED
                    Fixationtext.setAutoDraw(False)
            
            # check for quit (typically the Esc key)
            if defaultKeyboard.getKeys(keyList=["escape"]):
                thisExp.status = FINISHED
            if thisExp.status == FINISHED or endExpNow:
                endExperiment(thisExp, win=win)
                return
            # pause experiment here if requested
            if thisExp.status == PAUSED:
                pauseExperiment(
                    thisExp=thisExp, 
                    win=win, 
                    timers=[routineTimer, globalClock], 
                    currentRoutine=fixation,
                )
                # skip the frame we paused on
                continue
            
            # has a Component requested the Routine to end?
            if not continueRoutine:
                fixation.forceEnded = routineForceEnded = True
            # has the Routine been forcibly ended?
            if fixation.forceEnded or routineForceEnded:
                break
            # has every Component finished?
            continueRoutine = False
            for thisComponent in fixation.components:
                if hasattr(thisComponent, "status") and thisComponent.status != FINISHED:
                    continueRoutine = True
                    break  # at least one component has not yet finished
            
            # refresh the screen
            if continueRoutine:  # don't flip if this routine is over or we'll get a blank screen
                win.flip()
        
        # --- Ending Routine "fixation" ---
        for thisComponent in fixation.components:
            if hasattr(thisComponent, "setAutoDraw"):
                thisComponent.setAutoDraw(False)
        # store stop times for fixation
        fixation.tStop = globalClock.getTime(format='float')
        fixation.tStopRefresh = tThisFlipGlobal
        thisExp.addData('fixation.stopped', fixation.tStop)
        # Run 'End Routine' code from code_fix
        push_marker('FIX_END|run=%d' % run_num)
        
        # using non-slip timing so subtract the expected duration of this Routine (unless ended on request)
        if fixation.maxDurationReached:
            routineTimer.addTime(-fixation.maxDuration)
        elif fixation.forceEnded:
            routineTimer.reset()
        else:
            routineTimer.addTime(-2.000000)
        
        # set up handler to look after randomisation of conditions etc
        trials = data.TrialHandler2(
            name='trials',
            nReps=50, 
            method='sequential', 
            extraInfo=expInfo, 
            originPath=-1, 
            trialList=[None], 
            seed=None, 
            isTrials=True, 
        )
        thisExp.addLoop(trials)  # add the loop to the experiment
        thisTrial = trials.trialList[0]  # so we can initialise stimuli with some values
        # abbreviate parameter names if possible (e.g. rgb = thisTrial.rgb)
        if thisTrial != None:
            for paramName in thisTrial:
                globals()[paramName] = thisTrial[paramName]
        if thisSession is not None:
            # if running in a Session with a Liaison client, send data up to now
            thisSession.sendExperimentData()
        
        for thisTrial in trials:
            trials.status = STARTED
            if hasattr(thisTrial, 'status'):
                thisTrial.status = STARTED
            currentLoop = trials
            thisExp.timestampOnFlip(win, 'thisRow.t', format=globalClock.format)
            if thisSession is not None:
                # if running in a Session with a Liaison client, send data up to now
                thisSession.sendExperimentData()
            # abbreviate parameter names if possible (e.g. rgb = thisTrial.rgb)
            if thisTrial != None:
                for paramName in thisTrial:
                    globals()[paramName] = thisTrial[paramName]
            
            # --- Prepare to start Routine "imageTrial" ---
            # create an object to store info about Routine imageTrial
            imageTrial = data.Routine(
                name='imageTrial',
                components=[image],
            )
            imageTrial.status = NOT_STARTED
            continueRoutine = True
            # update component parameters for each repeat
            # Run 'Begin Routine' code from code_img
            trial_idx = trials.thisN
            cond, img_id = run_order[trial_idx]
            img_file = IMG_PATTERN % img_id
            image.setImage(img_file)
            bell_count = 0
            fb_max = None
            fb_n = 0
            fb_sum = 0.0
            fb_zone = 0
            fb_last_t = core.getTime()
            poll_feedback()   # discard stale feedback samples
            fb_state['lost_img'] = fb_state['lost']
            img_cut = False
            fb_freeze_s = 0.0
            if fb_state['lost']:                        # feedback was lost before this image: freeze first
                _res, fb_freeze_s = feedback_freeze()
                routineTimer.reset()                    # start this image's 5 s afresh after the pause
            gauge_show(run_num in GAUGE_RUNS)   # gauge beside every image in runs 2-6
            thisExp.addData('cond', cond)
            thisExp.addData('img', img_id)
            thisExp.addData('trial_in_run', trial_idx + 1)
            if thisExp.status != FINISHED:              # (not when the experiment was just stopped)
                if trial_idx == 0:
                    win.callOnFlip(push_marker, 'RUN_START|run=%d' % run_num)
                win.callOnFlip(push_marker, 'IMG_START|run=%d|trial=%d|cond=%s|img=%s' % (run_num, trial_idx + 1, cond, img_id))
            
            image.setColor((1.0000, 1.0000, 1.0000), colorSpace='rgb')
            image.setImage(img_file)
            # store start times for imageTrial
            imageTrial.tStartRefresh = win.getFutureFlipTime(clock=globalClock)
            imageTrial.tStart = globalClock.getTime(format='float')
            imageTrial.status = STARTED
            thisExp.addData('imageTrial.started', imageTrial.tStart)
            imageTrial.maxDuration = 5.0
            # keep track of which components have finished
            imageTrialComponents = imageTrial.components
            for thisComponent in imageTrial.components:
                thisComponent.tStart = None
                thisComponent.tStop = None
                thisComponent.tStartRefresh = None
                thisComponent.tStopRefresh = None
                if hasattr(thisComponent, 'status'):
                    thisComponent.status = NOT_STARTED
            # reset timers
            t = 0
            _timeToFirstFrame = win.getFutureFlipTime(clock="now")
            frameN = -1
            
            # --- Run Routine "imageTrial" ---
            thisExp.currentRoutine = imageTrial
            imageTrial.forceEnded = routineForceEnded = not continueRoutine
            while continueRoutine and routineTimer.getTime() < 5.0:
                # if trial has changed, end Routine now
                if hasattr(thisTrial, 'status') and thisTrial.status == STOPPING:
                    continueRoutine = False
                # get current time
                t = routineTimer.getTime()
                tThisFlip = win.getFutureFlipTime(clock=routineTimer)
                tThisFlipGlobal = win.getFutureFlipTime(clock=None)
                frameN = frameN + 1  # number of completed frames (so 0 is the first frame)
                # update/draw components on each frame
                # is it time to end the Routine? (based on local clock)
                if tThisFlip > imageTrial.maxDuration-frameTolerance:
                    imageTrial.maxDurationReached = True
                    continueRoutine = False
                # Run 'Each Frame' code from code_img
                _fb_raw = poll_feedback()
                fb_vals = [v for v in _fb_raw if v == v]   # drop NaN (= MATLAB has no score yet / too little good contact)
                if fb_state['lost']:                        # MATLAB's feedback just stopped: freeze the run
                    _res, _dur = feedback_freeze(hide=[image] + gauge_parts)
                    fb_freeze_s += _dur
                    img_cut = True                          # this image was interrupted - it ends now
                    continueRoutine = False
                if fb_vals:
                    fb_peak = max(fb_vals)
                    gauge_update(fb_vals[-1])
                    fb_max = fb_peak if fb_max is None else max(fb_max, fb_peak)
                    fb_n += len(fb_vals)
                    fb_sum += sum(fb_vals)
                    fb_zone += sum(1 for v in fb_vals if v >= FEEDBACK_THRESHOLD)
                    now_s = core.getTime()
                    fb_last_t = now_s
                    if (bell_enabled_run and cond == 'smoking' and fb_peak >= FEEDBACK_THRESHOLD
                            and (now_s - last_bell_time) >= BELL_REFRACTORY_S):
                        bell_snd.stop()
                        bell_snd.play()
                        last_bell_time = now_s
                        bell_count += 1
                        push_marker('BELL|run=%d|trial=%d|img=%s|fb=%.3f' % (run_num, trial_idx + 1, img_id, fb_peak))
                if (not fb_vals) and _fb_raw and gauge_state['target'] is not None \
                        and core.getTime() - fb_last_t > FB_HIDE_AFTER_NAN_S:   # MATLAB stopped scoring: don't show a stale value
                    gauge_state['target'] = None
                    gauge_state['shown'] = None
                    gauge_marker.opacity = 0.0
                gauge_step()
                
                
                # *image* updates
                
                # if image is starting this frame...
                if image.status == NOT_STARTED and tThisFlip >= 0.0-frameTolerance:
                    # keep track of start time/frame for later
                    image.frameNStart = frameN  # exact frame index
                    image.tStart = t  # local t and not account for scr refresh
                    image.tStartRefresh = tThisFlipGlobal  # on global time
                    win.timeOnFlip(image, 'tStartRefresh')  # time at next scr refresh
                    # add timestamp to datafile
                    thisExp.timestampOnFlip(win, 'image.started')
                    # update status
                    image.status = STARTED
                    image.setAutoDraw(True)
                
                # if image is active this frame...
                if image.status == STARTED:
                    # update params
                    pass
                
                # if image is stopping this frame...
                if image.status == STARTED:
                    # is it time to stop? (based on global clock, using actual start)
                    if tThisFlipGlobal > image.tStartRefresh + 5.0-frameTolerance:
                        # keep track of stop time/frame for later
                        image.tStop = t  # not accounting for scr refresh
                        image.tStopRefresh = tThisFlipGlobal  # on global time
                        image.frameNStop = frameN  # exact frame index
                        # add timestamp to datafile
                        thisExp.timestampOnFlip(win, 'image.stopped')
                        # update status
                        image.status = FINISHED
                        image.setAutoDraw(False)
                
                # check for quit (typically the Esc key)
                if defaultKeyboard.getKeys(keyList=["escape"]):
                    thisExp.status = FINISHED
                if thisExp.status == FINISHED or endExpNow:
                    endExperiment(thisExp, win=win)
                    return
                # pause experiment here if requested
                if thisExp.status == PAUSED:
                    pauseExperiment(
                        thisExp=thisExp, 
                        win=win, 
                        timers=[routineTimer, globalClock], 
                        currentRoutine=imageTrial,
                    )
                    # skip the frame we paused on
                    continue
                
                # has a Component requested the Routine to end?
                if not continueRoutine:
                    imageTrial.forceEnded = routineForceEnded = True
                # has the Routine been forcibly ended?
                if imageTrial.forceEnded or routineForceEnded:
                    break
                # has every Component finished?
                continueRoutine = False
                for thisComponent in imageTrial.components:
                    if hasattr(thisComponent, "status") and thisComponent.status != FINISHED:
                        continueRoutine = True
                        break  # at least one component has not yet finished
                
                # refresh the screen
                if continueRoutine:  # don't flip if this routine is over or we'll get a blank screen
                    win.flip()
            
            # --- Ending Routine "imageTrial" ---
            for thisComponent in imageTrial.components:
                if hasattr(thisComponent, "setAutoDraw"):
                    thisComponent.setAutoDraw(False)
            # store stop times for imageTrial
            imageTrial.tStop = globalClock.getTime(format='float')
            imageTrial.tStopRefresh = tThisFlipGlobal
            thisExp.addData('imageTrial.stopped', imageTrial.tStop)
            # Run 'End Routine' code from code_img
            gauge_show(False)
            thisExp.addData('bell_count', bell_count)
            thisExp.addData('img_cut', img_cut)           # True = image interrupted by a feedback freeze
            thisExp.addData('fb_freeze_s', round(fb_freeze_s, 1))
            thisExp.addData('fb_lost', fb_state['lost_img'] or fb_state['lost'])
            thisExp.addData('fb_max', '' if fb_max is None else fb_max)
            thisExp.addData('fb_n', fb_n)                                     # gauge scores received for this image
            thisExp.addData('fb_mean', round(fb_sum / fb_n, 3) if fb_n else '')
            thisExp.addData('fb_zone_frac', round(fb_zone / float(fb_n), 3) if fb_n else '')   # share of scores in the green zone
            push_marker('IMG_END|run=%d|trial=%d|cond=%s|img=%s' % (run_num, trial_idx + 1, cond, img_id))
            if trial_idx == N_TRIALS - 1:
                push_marker('RUN_END|run=%d' % run_num)
            
            # using non-slip timing so subtract the expected duration of this Routine (unless ended on request)
            if imageTrial.maxDurationReached:
                routineTimer.addTime(-imageTrial.maxDuration)
            elif imageTrial.forceEnded:
                routineTimer.reset()
            else:
                routineTimer.addTime(-5.000000)
            # mark thisTrial as finished
            if hasattr(thisTrial, 'status'):
                thisTrial.status = FINISHED
            # if awaiting a pause, pause now
            if trials.status == PAUSED:
                thisExp.status = PAUSED
                pauseExperiment(
                    thisExp=thisExp, 
                    win=win, 
                    timers=[globalClock], 
                )
                # once done pausing, restore running status
                trials.status = STARTED
            thisExp.nextEntry()
            
        # completed 50 repeats of 'trials'
        trials.status = FINISHED
        
        if thisSession is not None:
            # if running in a Session with a Liaison client, send data up to now
            thisSession.sendExperimentData()
        
        # --- Prepare to start Routine "rest_time" ---
        # create an object to store info about Routine rest_time
        rest_time = data.Routine(
            name='rest_time',
            components=[rest_text],
        )
        rest_time.status = NOT_STARTED
        continueRoutine = True
        # update component parameters for each repeat
        # Run 'Begin Routine' code from code_rest
        rest_beep_played = False
        rest_msg = ''
        if run_num < N_RUNS:
            win.callOnFlip(push_marker, 'REST_START|run=%d' % run_num)
        
        # store start times for rest_time
        rest_time.tStartRefresh = win.getFutureFlipTime(clock=globalClock)
        rest_time.tStart = globalClock.getTime(format='float')
        rest_time.status = STARTED
        thisExp.addData('rest_time.started', rest_time.tStart)
        rest_time.maxDuration = 90.0
        # skip Routine rest_time if its 'Skip if' condition is True
        rest_time.skipped = continueRoutine and not (runs.thisN >= N_RUNS - 1)
        continueRoutine = rest_time.skipped
        # keep track of which components have finished
        rest_timeComponents = rest_time.components
        for thisComponent in rest_time.components:
            thisComponent.tStart = None
            thisComponent.tStop = None
            thisComponent.tStartRefresh = None
            thisComponent.tStopRefresh = None
            if hasattr(thisComponent, 'status'):
                thisComponent.status = NOT_STARTED
        # reset timers
        t = 0
        _timeToFirstFrame = win.getFutureFlipTime(clock="now")
        frameN = -1
        
        # --- Run Routine "rest_time" ---
        thisExp.currentRoutine = rest_time
        rest_time.forceEnded = routineForceEnded = not continueRoutine
        while continueRoutine and routineTimer.getTime() < 90.0:
            # if trial has changed, end Routine now
            if hasattr(thisRun, 'status') and thisRun.status == STOPPING:
                continueRoutine = False
            # get current time
            t = routineTimer.getTime()
            tThisFlip = win.getFutureFlipTime(clock=routineTimer)
            tThisFlipGlobal = win.getFutureFlipTime(clock=None)
            frameN = frameN + 1  # number of completed frames (so 0 is the first frame)
            # update/draw components on each frame
            # is it time to end the Routine? (based on local clock)
            if tThisFlip > rest_time.maxDuration-frameTolerance:
                rest_time.maxDurationReached = True
                continueRoutine = False
            # Run 'Each Frame' code from code_rest
            rest_left = int(np.ceil(max(0.0, REST_DURATION - t)))
            if t < REST_OPEN_AT:
                rest_msg = ('Please close your eyes and relax.\n\n'
                            'A soft beep will tell you when to open your eyes.\n\n'
                            'Time remaining: %d:%02d' % (rest_left // 60, rest_left % 60))
            else:
                rest_msg = ('Please open your eyes now.\n\n'
                            'The next run starts in %d s' % rest_left)
            if run_num == 1:   # DRAFT wording - adjust to your approved instructions
                rest_msg += ('\n\nFrom the next part on, a bar will appear beside each picture.\n'
                             'Try to bring the marker into the green zone and keep it there.')
            if (not rest_beep_played) and t >= REST_OPEN_AT:
                beep_snd.play()
                rest_beep_played = True
                push_marker('REST_BEEP|run=%d' % run_num)
            
            
            # *rest_text* updates
            
            # if rest_text is starting this frame...
            if rest_text.status == NOT_STARTED and tThisFlip >= 0.0-frameTolerance:
                # keep track of start time/frame for later
                rest_text.frameNStart = frameN  # exact frame index
                rest_text.tStart = t  # local t and not account for scr refresh
                rest_text.tStartRefresh = tThisFlipGlobal  # on global time
                win.timeOnFlip(rest_text, 'tStartRefresh')  # time at next scr refresh
                # add timestamp to datafile
                thisExp.timestampOnFlip(win, 'rest_text.started')
                # update status
                rest_text.status = STARTED
                rest_text.setAutoDraw(True)
            
            # if rest_text is active this frame...
            if rest_text.status == STARTED:
                # update params
                rest_text.setText(rest_msg, log=False)
            
            # if rest_text is stopping this frame...
            if rest_text.status == STARTED:
                # is it time to stop? (based on global clock, using actual start)
                if tThisFlipGlobal > rest_text.tStartRefresh + 90.0-frameTolerance:
                    # keep track of stop time/frame for later
                    rest_text.tStop = t  # not accounting for scr refresh
                    rest_text.tStopRefresh = tThisFlipGlobal  # on global time
                    rest_text.frameNStop = frameN  # exact frame index
                    # add timestamp to datafile
                    thisExp.timestampOnFlip(win, 'rest_text.stopped')
                    # update status
                    rest_text.status = FINISHED
                    rest_text.setAutoDraw(False)
            
            # check for quit (typically the Esc key)
            if defaultKeyboard.getKeys(keyList=["escape"]):
                thisExp.status = FINISHED
            if thisExp.status == FINISHED or endExpNow:
                endExperiment(thisExp, win=win)
                return
            # pause experiment here if requested
            if thisExp.status == PAUSED:
                pauseExperiment(
                    thisExp=thisExp, 
                    win=win, 
                    timers=[routineTimer, globalClock], 
                    currentRoutine=rest_time,
                )
                # skip the frame we paused on
                continue
            
            # has a Component requested the Routine to end?
            if not continueRoutine:
                rest_time.forceEnded = routineForceEnded = True
            # has the Routine been forcibly ended?
            if rest_time.forceEnded or routineForceEnded:
                break
            # has every Component finished?
            continueRoutine = False
            for thisComponent in rest_time.components:
                if hasattr(thisComponent, "status") and thisComponent.status != FINISHED:
                    continueRoutine = True
                    break  # at least one component has not yet finished
            
            # refresh the screen
            if continueRoutine:  # don't flip if this routine is over or we'll get a blank screen
                win.flip()
        
        # --- Ending Routine "rest_time" ---
        for thisComponent in rest_time.components:
            if hasattr(thisComponent, "setAutoDraw"):
                thisComponent.setAutoDraw(False)
        # store stop times for rest_time
        rest_time.tStop = globalClock.getTime(format='float')
        rest_time.tStopRefresh = tThisFlipGlobal
        thisExp.addData('rest_time.stopped', rest_time.tStop)
        # Run 'End Routine' code from code_rest
        if run_num < N_RUNS:
            push_marker('REST_END|run=%d' % run_num)
        
        # using non-slip timing so subtract the expected duration of this Routine (unless ended on request)
        if rest_time.maxDurationReached:
            routineTimer.addTime(-rest_time.maxDuration)
        elif rest_time.forceEnded:
            routineTimer.reset()
        else:
            routineTimer.addTime(-90.000000)
        # mark thisRun as finished
        if hasattr(thisRun, 'status'):
            thisRun.status = FINISHED
        # if awaiting a pause, pause now
        if runs.status == PAUSED:
            thisExp.status = PAUSED
            pauseExperiment(
                thisExp=thisExp, 
                win=win, 
                timers=[globalClock], 
            )
            # once done pausing, restore running status
            runs.status = STARTED
    # completed 6 repeats of 'runs'
    runs.status = FINISHED
    
    
    # --- Prepare to start Routine "end" ---
    # create an object to store info about Routine end
    end = data.Routine(
        name='end',
        components=[end_text],
    )
    end.status = NOT_STARTED
    continueRoutine = True
    # update component parameters for each repeat
    # Run 'Begin Routine' code from code_end
    win.callOnFlip(push_marker, 'EXP_END')
    
    # store start times for end
    end.tStartRefresh = win.getFutureFlipTime(clock=globalClock)
    end.tStart = globalClock.getTime(format='float')
    end.status = STARTED
    thisExp.addData('end.started', end.tStart)
    end.maxDuration = 10.0
    # keep track of which components have finished
    endComponents = end.components
    for thisComponent in end.components:
        thisComponent.tStart = None
        thisComponent.tStop = None
        thisComponent.tStartRefresh = None
        thisComponent.tStopRefresh = None
        if hasattr(thisComponent, 'status'):
            thisComponent.status = NOT_STARTED
    # reset timers
    t = 0
    _timeToFirstFrame = win.getFutureFlipTime(clock="now")
    frameN = -1
    
    # --- Run Routine "end" ---
    thisExp.currentRoutine = end
    end.forceEnded = routineForceEnded = not continueRoutine
    while continueRoutine and routineTimer.getTime() < 10.0:
        # get current time
        t = routineTimer.getTime()
        tThisFlip = win.getFutureFlipTime(clock=routineTimer)
        tThisFlipGlobal = win.getFutureFlipTime(clock=None)
        frameN = frameN + 1  # number of completed frames (so 0 is the first frame)
        # update/draw components on each frame
        # is it time to end the Routine? (based on local clock)
        if tThisFlip > end.maxDuration-frameTolerance:
            end.maxDurationReached = True
            continueRoutine = False
        
        # *end_text* updates
        
        # if end_text is starting this frame...
        if end_text.status == NOT_STARTED and tThisFlip >= 0.0-frameTolerance:
            # keep track of start time/frame for later
            end_text.frameNStart = frameN  # exact frame index
            end_text.tStart = t  # local t and not account for scr refresh
            end_text.tStartRefresh = tThisFlipGlobal  # on global time
            win.timeOnFlip(end_text, 'tStartRefresh')  # time at next scr refresh
            # add timestamp to datafile
            thisExp.timestampOnFlip(win, 'end_text.started')
            # update status
            end_text.status = STARTED
            end_text.setAutoDraw(True)
        
        # if end_text is active this frame...
        if end_text.status == STARTED:
            # update params
            pass
        
        # if end_text is stopping this frame...
        if end_text.status == STARTED:
            # is it time to stop? (based on global clock, using actual start)
            if tThisFlipGlobal > end_text.tStartRefresh + 10.0-frameTolerance:
                # keep track of stop time/frame for later
                end_text.tStop = t  # not accounting for scr refresh
                end_text.tStopRefresh = tThisFlipGlobal  # on global time
                end_text.frameNStop = frameN  # exact frame index
                # add timestamp to datafile
                thisExp.timestampOnFlip(win, 'end_text.stopped')
                # update status
                end_text.status = FINISHED
                end_text.setAutoDraw(False)
        
        # check for quit (typically the Esc key)
        if defaultKeyboard.getKeys(keyList=["escape"]):
            thisExp.status = FINISHED
        if thisExp.status == FINISHED or endExpNow:
            endExperiment(thisExp, win=win)
            return
        # pause experiment here if requested
        if thisExp.status == PAUSED:
            pauseExperiment(
                thisExp=thisExp, 
                win=win, 
                timers=[routineTimer, globalClock], 
                currentRoutine=end,
            )
            # skip the frame we paused on
            continue
        
        # has a Component requested the Routine to end?
        if not continueRoutine:
            end.forceEnded = routineForceEnded = True
        # has the Routine been forcibly ended?
        if end.forceEnded or routineForceEnded:
            break
        # has every Component finished?
        continueRoutine = False
        for thisComponent in end.components:
            if hasattr(thisComponent, "status") and thisComponent.status != FINISHED:
                continueRoutine = True
                break  # at least one component has not yet finished
        
        # refresh the screen
        if continueRoutine:  # don't flip if this routine is over or we'll get a blank screen
            win.flip()
    
    # --- Ending Routine "end" ---
    for thisComponent in end.components:
        if hasattr(thisComponent, "setAutoDraw"):
            thisComponent.setAutoDraw(False)
    # store stop times for end
    end.tStop = globalClock.getTime(format='float')
    end.tStopRefresh = tThisFlipGlobal
    thisExp.addData('end.stopped', end.tStop)
    # Run 'End Routine' code from code_end
    core.wait(0.5)   # let the final marker reach the recorder
    
    # using non-slip timing so subtract the expected duration of this Routine (unless ended on request)
    if end.maxDurationReached:
        routineTimer.addTime(-end.maxDuration)
    elif end.forceEnded:
        routineTimer.reset()
    else:
        routineTimer.addTime(-10.000000)
    thisExp.nextEntry()
    
    # mark experiment as finished
    endExperiment(thisExp, win=win)


def saveData(thisExp):
    """
    Save data from this experiment
    
    Parameters
    ==========
    thisExp : psychopy.data.ExperimentHandler
        Handler object for this experiment, contains the data to save and information about 
        where to save it to.
    """
    filename = thisExp.dataFileName
    # these shouldn't be strictly necessary (should auto-save)
    thisExp.saveAsWideText(filename + '.csv', delim='auto')
    thisExp.saveAsPickle(filename)


def endExperiment(thisExp, win=None):
    """
    End this experiment, performing final shut down operations.
    
    This function does NOT close the window or end the Python process - use `quit` for this.
    
    Parameters
    ==========
    thisExp : psychopy.data.ExperimentHandler
        Handler object for this experiment, contains the data to save and information about 
        where to save it to.
    win : psychopy.visual.Window
        Window for this experiment.
    """
    # stop any playback components
    if thisExp.currentRoutine is not None:
        for comp in thisExp.currentRoutine.getPlaybackComponents():
            comp.stop()
    if win is not None:
        # remove autodraw from all current components
        win.clearAutoDraw()
        # Flip one final time so any remaining win.callOnFlip() 
        # and win.timeOnFlip() tasks get executed
        win.flip()
    # return console logger level to WARNING
    logging.console.setLevel(logging.WARNING)
    # mark experiment handler as finished
    thisExp.status = FINISHED
    # run any 'at exit' functions
    for fcn in runAtExit:
        fcn()
    logging.flush()


def quit(thisExp, win=None, thisSession=None):
    """
    Fully quit, closing the window and ending the Python process.
    
    Parameters
    ==========
    win : psychopy.visual.Window
        Window to close.
    thisSession : psychopy.session.Session or None
        Handle of the Session object this experiment is being run from, if any.
    """
    thisExp.abort()  # or data files will save again on exit
    # make sure everything is closed down
    if win is not None:
        # Flip one final time so any remaining win.callOnFlip() 
        # and win.timeOnFlip() tasks get executed before quitting
        win.flip()
        win.close()
    logging.flush()
    if thisSession is not None:
        thisSession.stop()
    # terminate Python process
    core.quit()


# if running this experiment as a script...
if __name__ == '__main__':
    # call all functions in order
    expInfo = showExpInfoDlg(expInfo=expInfo)
    thisExp = setupData(expInfo=expInfo)
    logFile = setupLogging(filename=thisExp.dataFileName)
    win = setupWindow(expInfo=expInfo)
    setupDevices(expInfo=expInfo, thisExp=thisExp, win=win)
    run(
        expInfo=expInfo, 
        thisExp=thisExp, 
        win=win,
        globalClock='float'
    )
    saveData(thisExp=thisExp)
    quit(thisExp=thisExp, win=win)
