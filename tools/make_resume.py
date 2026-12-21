"""Make a resume copy of the 0.8 SD experiment that runs only runs FROM..6 with a fixed rotation seed.
usage: make_resume.py <src_lastrun.py> <dst.py> <resume_from_run> <rotation_seed>"""
import sys
src, dst, frm, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
s = open(src, encoding='utf-8').read()

def rep(old, new):
    global s
    n = s.count(old)
    if n != 1:
        raise SystemExit('expected 1 match, found %d: %r' % (n, old[:80]))
    s = s.replace(old, new)

rep("expName = 'phase2_3_NFT_08SD'",
    "expName = 'phase2_3_NFT_08SD_resume%d'  # RESUME COPY: runs %d-6 only, same rotation seed" % (frm, frm))
rep("    ROTATION_SEED = random.randrange(1, 10**9)",
    "    RESUME_FROM_RUN = %d   # RESUME COPY: earlier runs were done in the interrupted attempt\n"
    "    ROTATION_SEED = %d     # RESUME COPY: seed of the interrupted attempt, so runs keep their image sets" % (frm, seed))
# EXP_START would make MATLAB reset its calibration (code 1) -> send EXP_RESUME instead (code 0, ignored by MATLAB)
rep("win.callOnFlip(push_marker, 'EXP_START|participant=%s|session=%s|zone_sd=%.2f' % (expInfo['participant'], expInfo['session'], ZONE_SD))",
    "win.callOnFlip(push_marker, 'EXP_RESUME|participant=%s|session=%s|zone_sd=%.2f|resume_from=%d|seed=%d' % (expInfo['participant'], expInfo['session'], ZONE_SD, RESUME_FROM_RUN, ROTATION_SEED))")
rep("push_marker('INTRO_END|participant=%s|session=%s|zone_sd=%.2f' % (expInfo['participant'], expInfo['session'], ZONE_SD))",
    "push_marker('INTRO_END|participant=%s|session=%s|zone_sd=%.2f|resume_from=%d' % (expInfo['participant'], expInfo['session'], ZONE_SD, RESUME_FROM_RUN))")
rep("        nReps=6, \n        method='sequential', \n        extraInfo=expInfo, \n        originPath=-1, \n        trialList=[None], ",
    "        nReps=N_RUNS - RESUME_FROM_RUN + 1, \n        method='sequential', \n        extraInfo=expInfo, \n        originPath=-1, \n        trialList=[None], ")
rep("        run_idx = runs.thisN\n",
    "        run_idx = runs.thisN + RESUME_FROM_RUN - 1\n")
rep("rest_time.skipped = continueRoutine and not (runs.thisN >= N_RUNS - 1)",
    "rest_time.skipped = continueRoutine and not (run_idx >= N_RUNS - 1)")
open(dst, 'w', encoding='utf-8').write(s)
print('written', dst)
