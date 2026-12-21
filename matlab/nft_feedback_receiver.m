% NFT feedback loop (MATLAB 2022, liblsl-Matlab) -- band power version, NO raw EEG
% Start with tools\3b_start_matlab_feedback.bat (auto-restarts MATLAB if it crashes), BEFORE the experiment.
%   reads   'Emotiv_BandPower'      (from tools/cortex_to_lsl.py; F3, F4, O1, O2 bands used)
%   reads   'Emotiv_DevQuality'     (contact quality per sensor; optional - used to leave out an electrode
%                                    that has lost contact, see CONTACT_MIN)
%   reads   'PsychoPy_MarkerCodes'  (numeric copy of the experiment markers: code, run, trial, cond, img number)
%           NOT the text stream 'PsychoPy_Markers': the installed liblsl-Matlab frees liblsl-owned memory when
%           reading text samples (lsl_pull_sample_str.c), which corrupted MATLAB's heap and crashed it on
%           30 Nov 2026 (exception 0xc0000374). Numeric samples are copied into MATLAB memory and are safe.
%   sends   'NFT_Feedback'          (gauge score 0..1 for every image in runs 2-6, NaN = no score;
%                                    PsychoPy moves the gauge marker with it, green zone and bell when
%                                    score >= 1 - TARGET_D/DMAX = FEEDBACK_THRESHOLD in the experiment)
% Run 1 = calibration (no gauge, no bell): neutral-image band power is learned and SAVED to
%   matlab\baselines\baseline_<stream source id>.mat, so a restarted MATLAB can resume the same session.
% Images (Dec 2026): 20 neutral + 36 smoking; every run = 50 images (20 neutral + 30 smoking), so Run 1 still
%   gives the baseline from all 20 neutral images. The script does not depend on which smoking images are shown.
% Metric (electrodes changed 1 Dec 2026 to F3, F4, O1, O2): all 20 F3/F4/O1/O2 bands, log10 band power,
%   baseline = mean and SD of the 2-s windows inside the Run-1 neutral images (same window length as the live
%   feedback), green zone = mean distance < 0.8 SD since 10 Dec 2026 (1.5 SD before: M1/M2 had ~95 % of scores
%   in it; re-scored at 0.8 SD they would have had 52 % and 33 %, see analysis\zone_rescore_M1_M2.csv).
% Contact safeguard (1 Dec 2026): an electrode whose contact quality is below CONTACT_MIN during a 2-s window
%   is left out of that window (baseline and live score). Participant 01's F3 lost contact in Run 6, which
%   would otherwise have pushed every score out of the zone. Fewer than MIN_ELECTRODES good -> NaN (no score).
% Band-power safeguard (11 Dec 2026, after M3): if no band power arrives for BP_STALE_S (the bridge lost the
%   headset/Cortex), MATLAB CLOSES its NFT_Feedback stream, so PsychoPy freezes exactly as after a MATLAB crash
%   (before, the run went on with an empty gauge). When the bridge streams again for BP_BACK_S, the feedback stream
%   is re-opened and PsychoPy continues with the next image. The experimenter restarts tools\3_run_bridge.bat.
% The script ends by itself after the EXP_END marker.

lib = lsl_loadlib();
here = fileparts(mfilename('fullpath'));
basedir = fullfile(here, 'baselines');
if ~exist(basedir, 'dir'), mkdir(basedir); end

% marker codes - must match MARKER_CODES in the experiment (code_setup)
C_EXP_START = 1; C_IMG_START = 6; C_IMG_END = 7; C_RUN_END = 8; C_EXP_END = 14;
CONDS = {'neutral', 'smoking'};   % cond code 1, 2

ELECTRODES = {'F3', 'F4', 'O1', 'O2'};
BANDS      = {'theta', 'alpha', 'betaL', 'betaH', 'gamma'};
nE = numel(ELECTRODES); nB = numel(BANDS);
want = cell(1, nE * nB);
for e = 1:nE
    for b = 1:nB, want{(e-1)*nB + b} = [ELECTRODES{e} '/' BANDS{b}]; end
end
bandOf = repelem(1:nE, nB);      % electrode index of each band column

% --- band power inlet (bridge -> MATLAB) ---
fprintf('Waiting for Emotiv_BandPower (is the bridge running?)...\n');
res = {};
while isempty(res), res = lsl_resolve_byprop(lib, 'name', 'Emotiv_BandPower', 1, 2); end
powInlet = lsl_inlet(res{1});
xml    = char(powInlet.info().as_xml());
tok    = regexp(xml, '<label>([^<]+)</label>', 'tokens');
labels = cellfun(@(c) c{1}, tok, 'UniformOutput', false);
[found, idx] = ismember(want, labels);
assert(all(found), 'Band labels not found in stream: %s. Labels seen: %s', ...
       strjoin(want(~found), ', '), strjoin(labels, ', '));
fprintf('Using %d bands: %s\n', numel(want), strjoin(ELECTRODES, ', '));

contact = 4 * ones(1, nE);       % contact quality per electrode; assume good until the first quality sample

% --- marker inlet (PsychoPy -> MATLAB), numeric codes ---
fprintf('Waiting for PsychoPy markers (start the experiment)...\n');
res = {};
while isempty(res), res = lsl_resolve_byprop(lib, 'name', 'PsychoPy_MarkerCodes', 1, 2); end
mkInlet = lsl_inlet(res{1});
sid = char(res{1}.source_id());
basefile = fullfile(basedir, ['baseline_' regexprep(sid, '[^\w-]', '_') '.mat']);
powInlet.open_stream(10); mkInlet.open_stream(10);   % connected to both inputs before announcing feedback
% contact quality: first attempt now (up to ~3 s), also before announcing feedback, so connecting to it never
% stalls the feedback loop; if it is not there yet, retry later only BETWEEN images
[devInlet, devIdx, devGiveUp] = try_dev_connect(lib, ELECTRODES, 3);
lastDevTry = toc_s();

POW_RATE   = 8;                 % approx. band-power samples/s - check your stream
WIN_S      = 2;                 % feedback window (seconds)
DMAX       = 4.5;               % gauge bottom = mean distance of 4.5 SD (or more) from the neutral baseline
TARGET_D   = 0.8;               % green zone = mean distance below 0.8 SD  ->  zone starts at 1 - 0.8/4.5 = 0.822
                                % (10 Dec 2026, phase2_3_NFT_08SD.psyexp; was 1.5 SD = 0.667 for M1/M2 session 1).
                                % The score sent to PsychoPy does NOT depend on TARGET_D (only on DMAX); PsychoPy draws
                                % the zone from its own ZONE_SD. TARGET_D only sets the "% in zone" in the run summary.
TARGET_D_OLD = 1.5;             % also reported in the run summary, for comparison with the 1.5 SD sessions
CONTACT_MIN    = 2;             % EMOTIV contact quality 0-4; below this an electrode is left out (0 = never)
MIN_ELECTRODES = 2;             % fewer good electrodes than this in a window -> no score (NaN)
MIN_BASE_WIN   = 30;            % an electrode needs >= 30 good Run-1 neutral windows to be used at all
nWin       = round(WIN_S * POW_RATE);   % samples per feedback window (16)
BP_STALE_S = 5;                 % no band power for this long -> close NFT_Feedback (PsychoPy freezes). Normal gaps
                                % seen in sessions: up to 2.3 s
BP_BACK_S  = 2;                 % band power back for this long (>= BP_BACK_S * POW_RATE samples) -> re-open it

% warm-up: run the scoring code once so MATLAB's first real loop iterations are not slowed by compilation
wthr = struct('mu', zeros(1, numel(want)), 'sd', ones(1, numel(want)), 'use', true(1, nE));
[~] = score_window(log10(rand(nWin, numel(want)) + 1), true(nWin, nE), wthr, bandOf, MIN_ELECTRODES, DMAX);
[~] = window_means(rand(20, 3), nWin); [~] = window_all(true(20, 2), nWin);
clear wthr

% --- feedback outlet (MATLAB -> PsychoPy), created only now: when PsychoPy sees it (at the start, or after a
%     restart during a freeze) MATLAB is already receiving band power and markers, so no image is missed ---
fbInfo   = lsl_streaminfo(lib, 'NFT_Feedback', 'Feedback', 1, 0, 'cf_float32', 'nft_feedback_matlab');
fbOutlet = lsl_outlet(fbInfo);

state.run = 0; state.cond = ''; state.inImage = false;
buf   = zeros(0, numel(want));  % log10 band power samples during the current image
gbuf  = false(0, nE);           % contact OK per electrode for each of those samples
calib = new_calib(nE);
thr   = [];
stats = new_stats();

% --- resume after a crash/restart: reuse this session's saved Run-1 baseline (if recent and compatible) ---
if exist(basefile, 'file')
    S = load(basefile);
    if isfield(S, 'thr') && isfield(S.thr, 'use') && numel(S.thr.mu) == numel(want) ...
            && isfield(S, 'electrodes') && isequal(S.electrodes, ELECTRODES) && (now - S.saved_at) * 24 < 3
        thr = S.thr;
        fprintf('RESUMED: baseline for this session loaded from %s (saved %s, electrodes used: %s).\n', ...
                basefile, datestr(S.saved_at, 'HH:MM:SS'), strjoin(ELECTRODES(thr.use), ', '));
    else
        fprintf('Saved baseline %s ignored (older than 3 h or from a different electrode set).\n', basefile);
    end
end

fprintf('Running. Ctrl+C to stop.\n');
done = false;
lastPow = toc_s();   % time of the last band-power sample
powDown = false;     % true while band power is missing and NFT_Feedback is closed
powBack = 0;         % band-power samples received since it came back
while ~done
    % ---- contact quality: retry connecting every 15 s, only between images (it can block for a moment) ----
    if isempty(devInlet) && ~devGiveUp && ~state.inImage && toc_s() - lastDevTry > 15
        [devInlet, devIdx, devGiveUp] = try_dev_connect(lib, ELECTRODES, 0.2);
        lastDevTry = toc_s();
    end
    if ~isempty(devInlet)
        [dchunk, ~] = devInlet.pull_chunk();
        if ~isempty(dchunk)
            newc = dchunk(devIdx, end)';
            dropped = ELECTRODES(newc < CONTACT_MIN & contact >= CONTACT_MIN);
            back    = ELECTRODES(newc >= CONTACT_MIN & contact < CONTACT_MIN);
            if ~isempty(dropped), fprintf('CONTACT LOST on %s (run %d) - left out of the score.\n', strjoin(dropped, ', '), state.run); end
            if ~isempty(back),    fprintf('Contact back on %s (run %d).\n', strjoin(back, ', '), state.run); end
            contact = newc;
        end
    end

    % ---- markers (numeric: [code run trial cond img]) ----
    [m, ~] = mkInlet.pull_sample(0);
    while ~isempty(m)
        code = m(1);
        switch code
            case C_EXP_START   % experiment (re)started: drop calibration from any aborted earlier attempt
                state.run = 0; state.cond = ''; state.inImage = false;
                buf = zeros(0, numel(want)); gbuf = false(0, nE); calib = new_calib(nE); thr = [];
                stats = new_stats();
                fprintf('New experiment started - calibration reset.\n');
            case C_IMG_START
                if m(2) ~= state.run, stats = new_stats(); end
                state.run = m(2);
                if m(4) >= 1 && m(4) <= 2, state.cond = CONDS{m(4)}; else, state.cond = ''; end
                state.inImage = true; buf = zeros(0, numel(want)); gbuf = false(0, nE);
                if ~isempty(state.cond), stats.nImg.(state.cond) = stats.nImg.(state.cond) + 1; end
            case C_IMG_END
                if state.run == 1 && ~isempty(buf) && ~isempty(state.cond)   % Run 1: image mean ...
                    calib.(state.cond)(end+1, :) = mean(buf, 1);
                    if strcmp(state.cond, 'neutral')     % ... and every 2-s window of neutral images (baseline)
                        calib.neutralWin  = [calib.neutralWin;  window_means(buf, nWin)];
                        calib.neutralGood = [calib.neutralGood; window_all(gbuf, nWin)];
                    end
                end
                state.inImage = false;
            case C_RUN_END
                print_run_summary(m(2), stats, TARGET_D, TARGET_D_OLD);
                if m(2) == 1 && size(calib.neutralWin, 1) > 1
                    thr = learn_thresholds(calib, bandOf, MIN_BASE_WIN, MIN_ELECTRODES, ELECTRODES);
                    saved_at = now; nImages = size(calib.neutral, 1); nWindows = size(calib.neutralWin, 1);
                    electrodes = ELECTRODES;
                    save(basefile, 'thr', 'saved_at', 'nImages', 'nWindows', 'sid', 'electrodes');
                    fprintf('Run 1 done - baseline learned from %d neutral images (%d 2-s windows), electrodes %s, saved to %s\n', ...
                            nImages, nWindows, strjoin(ELECTRODES(thr.use), ', '), basefile);
                    if nImages ~= 20
                        fprintf('WARNING: expected 20 neutral images in Run 1, got %d.\n', nImages);
                    end
                elseif m(2) == 1
                    fprintf('WARNING: Run 1 ended but no baseline could be learned (too little neutral data).\n');
                end
            case C_EXP_END
                fprintf('Experiment ended - feedback receiver stopping.\n');
                done = true;
        end
        [m, ~] = mkInlet.pull_sample(0);
    end

    % ---- band power ----
    [chunk, ~] = powInlet.pull_chunk();          % channels x samples
    if ~isempty(chunk)
        lastPow = toc_s();
        if powDown
            powBack = powBack + size(chunk, 2);
            if powBack >= BP_BACK_S * POW_RATE   % bridge streaming steadily again -> feedback stream back
                fbOutlet = lsl_outlet(fbInfo);
                powDown = false;
                fprintf('Band power is BACK - feedback stream re-opened (run %d); PsychoPy continues with the next image.\n', state.run);
            end
        end
    elseif ~powDown && toc_s() - lastPow > BP_STALE_S
        delete(fbOutlet); fbOutlet = [];         % PsychoPy sees the stream disappear and freezes the run
        powDown = true; powBack = 0;
        fprintf('BAND POWER STOPPED for %d s (run %d) - feedback stream closed, PsychoPy is frozen. Reconnect the headset in the Launcher and restart tools\\3_run_bridge.bat.\n', BP_STALE_S, state.run);
    end
    if ~isempty(chunk) && state.inImage
        n = size(chunk, 2);
        buf  = [buf; log10(max(chunk(idx, :)', 1e-6))];                       %#ok<AGROW>  log10 band power
        gbuf = [gbuf; repmat(contact >= CONTACT_MIN | CONTACT_MIN <= 0, n, 1)]; %#ok<AGROW>
    end

    % ---- gauge score (runs 2-6, every image; PsychoPy rings the bell only on smoking images) ----
    val = NaN;                                   % NaN = no score yet (first ~2 s of each image, between images)
    if state.inImage && state.run >= 2 && ~isempty(thr) && size(buf,1) >= nWin
        [val, d] = score_window(buf(end-nWin+1:end, :), gbuf(end-nWin+1:end, :), thr, bandOf, MIN_ELECTRODES, DMAX);
        if ~isempty(state.cond)
            if isnan(val)
                stats.lowContact = stats.lowContact + 1;
            else
                stats.n.(state.cond) = stats.n.(state.cond) + 1;
                stats.zone.(state.cond) = stats.zone.(state.cond) + (d < TARGET_D);
                stats.zoneOld.(state.cond) = stats.zoneOld.(state.cond) + (d < TARGET_D_OLD);
                stats.sum.(state.cond) = stats.sum.(state.cond) + val;
            end
        end
    end
    if ~powDown
        fbOutlet.push_sample(double(val));   % liblsl-Matlab only accepts double (single() crashes here)
    end
    pause(0.1);
end

% ================= helpers =================
function t = toc_s()
    t = now * 86400;
end

function [inl, didx, giveUp] = try_dev_connect(lib, electrodes, resolveTimeout)
    % Connect to Emotiv_DevQuality and find the contact channels of the feedback electrodes.
    % giveUp = true when the stream has no usable labels (safeguard off for this MATLAB run).
    inl = []; didx = []; giveUp = false;
    r = lsl_resolve_byprop(lib, 'name', 'Emotiv_DevQuality', 1, resolveTimeout);
    if isempty(r)
        fprintf('Contact quality stream not found yet - feedback runs without the contact safeguard until it is.\n');
        return
    end
    try
        di = lsl_inlet(r{1});
        dxml = char(di.info(2).as_xml());
        dtok = regexp(dxml, '<label>([^<]+)</label>', 'tokens');
        dlab = cellfun(@(c) c{1}, dtok, 'UniformOutput', false);
        [ok, idx] = ismember(electrodes, dlab);
        if all(ok)
            di.open_stream(5);
            inl = di; didx = idx;
            fprintf('Contact quality stream connected (%s).\n', strjoin(electrodes, ', '));
        else
            fprintf('Contact quality stream has no labels for %s - contact safeguard off.\n', strjoin(electrodes(~ok), ', '));
            giveUp = true;
        end
    catch err
        fprintf('Contact quality stream not readable yet (%s).\n', err.message);
    end
end

function c = new_calib(nE)
    c = struct('neutral', [], 'smoking', [], 'neutralWin', [], 'neutralGood', false(0, nE));
end

function s = new_stats()
    z = struct('neutral', 0, 'smoking', 0);
    s = struct('nImg', z, 'n', z, 'zone', z, 'zoneOld', z, 'sum', z, 'lowContact', 0);
end

function print_run_summary(run, s, target, targetOld)
    fprintf('Run %d ended: %d neutral + %d smoking images.', run, s.nImg.neutral, s.nImg.smoking);
    if run >= 2
        f = @(c) sprintf('%s %d scores, %.0f%% in %.1f SD zone (%.0f%% within %.1f SD), mean %.2f', c, s.n.(c), ...
                         100 * s.zone.(c) / max(1, s.n.(c)), target, 100 * s.zoneOld.(c) / max(1, s.n.(c)), ...
                         targetOld, s.sum.(c) / max(1, s.n.(c)));
        fprintf(' Gauge: %s | %s.', f('neutral'), f('smoking'));
        if s.lowContact > 0
            fprintf(' %d scores skipped (too few electrodes with good contact).', s.lowContact);
        end
    end
    fprintf('\n');
end

function w = window_means(b, n)
    % means of every n-sample sliding window in b (rows = samples); empty if b is shorter than n
    w = zeros(max(0, size(b,1) - n + 1), size(b,2));
    for k = n:size(b,1)
        w(k-n+1, :) = mean(b(k-n+1:k, :), 1);
    end
end

function w = window_all(g, n)
    % true where every sample of the n-sample sliding window is true (contact OK for the whole window)
    w = false(max(0, size(g,1) - n + 1), size(g,2));
    for k = n:size(g,1)
        w(k-n+1, :) = all(g(k-n+1:k, :), 1);
    end
end

function thr = learn_thresholds(calib, bandOf, minWin, minE, electrodes)
    % Individual baseline from Run-1 neutral images: mean and SD per band of the 2-s windows
    % (log10 band power), i.e. on the same time scale as the live feedback window. Per electrode, only the
    % windows in which that electrode had good contact are used.
    nE = max(bandOf);
    thr.mu = nan(1, numel(bandOf)); thr.sd = nan(1, numel(bandOf)); thr.use = false(1, nE);
    for e = 1:nE
        rows = calib.neutralGood(:, e);
        if sum(rows) >= minWin
            cols = bandOf == e;
            thr.mu(cols) = mean(calib.neutralWin(rows, cols), 1);
            thr.sd(cols) = std(calib.neutralWin(rows, cols), 0, 1) + eps;
            thr.use(e) = true;
        else
            fprintf('WARNING: %s had good contact in only %d Run-1 neutral windows - not used for feedback.\n', ...
                    electrodes{e}, sum(rows));
        end
    end
    if sum(thr.use) < minE      % contact data unusable: fall back to all windows rather than no feedback
        fprintf('WARNING: fewer than %d electrodes with good Run-1 contact - baseline uses all windows.\n', minE);
        thr.mu = mean(calib.neutralWin, 1);
        thr.sd = std(calib.neutralWin, 0, 1) + eps;
        thr.use = true(1, nE);
    end
end

function [g, d] = score_window(b, gwin, thr, bandOf, minE, dmax)
    % d = mean distance (in neutral-baseline SDs) of the band values of the electrodes with good contact
    % (whole window) from the baseline. g = 1 when d = 0 (matches neutral), falling linearly to 0 at d >= dmax.
    ok = all(gwin, 1) & thr.use;
    if sum(ok) < minE
        g = NaN; d = NaN; return
    end
    cols = ok(bandOf);
    x = mean(b(:, cols), 1);
    z = abs((x - thr.mu(cols)) ./ thr.sd(cols));
    d = mean(z);
    g = 1 - min(d, dmax) / dmax;
end
