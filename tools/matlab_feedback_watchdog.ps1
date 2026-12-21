# Runs matlab\nft_feedback_receiver.m (no MATLAB desktop) and restarts it at once if MATLAB stops unexpectedly.
# After a restart the receiver reloads this session's Run-1 baseline (matlab\baselines\), and PsychoPy reconnects
# to the new feedback stream by itself, so a crash costs well under a minute of feedback instead of the session.
# Stops by itself when the receiver ends normally (EXP_END marker). Ctrl+C stops it at any time.
param([string]$Matlab = 'C:\Program Files\MATLAB\R2022b\bin\matlab.exe')
$ErrorActionPreference = 'Continue'
$root   = Split-Path -Parent $PSScriptRoot
$mdir   = Join-Path $root 'matlab'
$logdir = Join-Path $root 'data\matlab_logs'
New-Item -ItemType Directory -Force $logdir | Out-Null
$host.UI.RawUI.WindowTitle = '2 - MATLAB feedback (auto-restart) - leave open'
$starts = 0
$quickFails = 0          # MATLAB failures within QUICK_FAIL_S of starting, in a row
$QUICK_FAIL_S = 45       # a normal start takes ~15-25 s to reach "Running"; dying sooner = a startup problem
$MAX_QUICK_FAILS = 3     # then stop restarting (licence/path/stream problem) so the experimenter sees it;
                         # PsychoPy stays frozen and stops itself after FREEZE_TIMEOUT_S (120 s)
while ($true) {
    $starts++
    $t0 = Get-Date
    $log = Join-Path $logdir ('matlab_feedback_{0:yyyy-MM-dd_HHmmss}.log' -f (Get-Date))
    Write-Host ('[{0:HH:mm:ss}] Starting MATLAB feedback receiver (start #{1}); log: {2}' -f (Get-Date), $starts, $log) -ForegroundColor Cyan
    $p = Start-Process $Matlab -ArgumentList '-batch', "`"cd('$mdir'); nft_feedback_receiver`"", '-logfile', "`"$log`"", '-wait' `
                       -NoNewWindow -PassThru -RedirectStandardOutput "$log.console.txt"   # shown once, via the log below
    $null = $p.Handle   # keep the process handle so ExitCode is available afterwards
    # show MATLAB's messages live by following its log file
    $pos = 0
    $show = {
        if (Test-Path $log) {
            try {
                $fs = [IO.File]::Open($log, 'Open', 'Read', 'ReadWrite'); $null = $fs.Seek($pos, 'Begin')
                $sr = New-Object IO.StreamReader($fs); $txt = $sr.ReadToEnd(); $script:pos = $fs.Position; $sr.Close()
                $txt -split "`r?`n" | Where-Object { $_ -and $_ -notmatch 'netinterfaces|udp_server|api_config|common.cpp|IPv6|^\s*$' } |
                    ForEach-Object { Write-Host ('  MATLAB> ' + $_) }
            } catch { }
        }
    }
    while (-not $p.HasExited) { & $show; Start-Sleep -Milliseconds 500 }
    $p.WaitForExit(); & $show
    if ($p.ExitCode -eq 0) {
        Write-Host ('[{0:HH:mm:ss}] MATLAB feedback receiver finished normally.' -f (Get-Date)) -ForegroundColor Green
        break
    }
    $ran = ((Get-Date) - $t0).TotalSeconds
    if ($ran -lt $QUICK_FAIL_S) { $quickFails++ } else { $quickFails = 0 }
    if ($quickFails -ge $MAX_QUICK_FAILS) {
        Write-Host ('[{0:HH:mm:ss}] MATLAB failed {1} times in a row within {2} s of starting - NOT restarting again.' -f (Get-Date), $quickFails, $QUICK_FAIL_S) -ForegroundColor Red
        Write-Host '  Read the last log in data\matlab_logs\ (licence? bridge running? path?). PsychoPy will stop by itself after 120 s.' -ForegroundColor Red
        [console]::Beep(440, 800)
        break
    }
    Write-Host ('[{0:HH:mm:ss}] MATLAB STOPPED UNEXPECTEDLY (exit code {1}, after {2:N0} s) - restart #{3} now.' -f (Get-Date), $p.ExitCode, $ran, $starts) -ForegroundColor Red
    [console]::Beep(880, 400)
    Start-Sleep -Seconds 1
}
