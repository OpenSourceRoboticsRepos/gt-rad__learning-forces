"""Reduced reproduction of the paper's Fig. 12 (RMSE vs end-effector speed) with the pretrained LSTMs.

Uses the upstream VariationTest / VariationTestShorts classes (variationtestgown.py /
variationtestshorts.py; same 128 seeded random limb positions + splines, same every-10-steps
evaluation) but only the first N positions and a subset of speeds, then computes the RMSE exactly
like variationtestvizmse.plotComparison and compares with the values hard-coded there (paper Fig. 12,
N=128). No training is involved.

usage: python variation_subset.py gown|shorts N [speed ...]
"""
import os, sys, time, glob
PYSIM = '/opt/lf/physx_simulation/pysim'
sys.path.insert(0, PYSIM)
os.chdir(PYSIM)
import numpy as np

task = sys.argv[1]
N = int(sys.argv[2])
if task == 'gown':
    import variationtestgown as vt
    model = '2016-09-10_18-25-14_18-10-54_ForceTorqueVelocity_rawPressuremap_neoarm'
    paper = dict(zip([1.0, 1.25, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0],
                     [0.0036726482372982862, 0.0057172398353246218, 0.010252922475809089, 0.012783337142227907,
                      0.016496314672146861, 0.02116456829851078, 0.023833804400064725, 0.029415039609584501]))
    speeds = [float(s) for s in sys.argv[3:]] or [1.0, 1.25, 1.5, 2.0]
    test = vt.VariationTest(vt.allArmPositions[:N], vt.allSplines[:N], 'subset_gown', 0, model, 9)
    run = lambda i, pos, spl, v: test.fullSequence(i, pos, v, [0, 0, 0, 0], np.array(spl), 'velocity_%.2f' % v)
else:
    import variationtestshorts as vt
    model = '2016-09-11_04-41-18_03-49-00_ForceTorqueVelocity_rawPressuremap_neoleg'
    paper = dict(zip([1.5, 1.75, 2.0, 2.1, 2.2, 2.3, 2.4, 2.5, 2.75, 3.0],
                     [0.035241809387308448, 0.059358733213136276, 0.087671148078892619, 0.097224029280673974,
                      0.10953840347186775, 0.12019251357956845, 0.12943295431845747, 0.14577910914993653,
                      0.16535431733379052, 0.1740409547345404]))
    speeds = [float(s) for s in sys.argv[3:]] or [1.5, 1.75, 2.0, 2.5, 3.0]
    test = vt.VariationTestShorts(vt.allArmPositions[:N], vt.allSplines[:N], 'subset_shorts', 0, model, 9)
    run = lambda i, pos, spl, v: test.fullSequence(i, pos, v, [0, 0, 1, -np.radians(45)], [0, 0, 0, 0], np.array(spl), 'velocity_%.2f' % v)

import util
rows = []
t0 = time.time()
for v in speeds:
    rmse, rzero = [], []
    for i in range(N):
        ts = time.time()
        run(i, vt.allArmPositions[i], vt.allSplines[i], v)
        # load the file just saved and score it as variationtestvizmse.py does
        data = util.loadFile('loc_%d_velocity_%.2f_' % (i, v), 'subset_' + task, util.comparisonDir)
        p = np.array(data['predForces']); pa = np.array(data['predActivations'])
        y = np.array(data['yForces']); ya = np.array(data['yActivations'])
        p[pa < 0] = 0; p[p < 0] = 0; y[ya < 0] = 0
        rmse.append(np.sqrt(np.mean(np.square(y - p))))
        rzero.append(np.sqrt(np.mean(np.square(y))))
        print '[var] %s speed %.1f cm/s loc %d: RMSE %.5f N (zero est. %.5f N) [%.0f s]' % (task, v * 10, i, rmse[-1], rzero[-1], time.time() - ts)
        sys.stdout.flush()
    rows.append((v, np.mean(rmse), np.std(rmse), np.mean(rzero), paper.get(v, float('nan'))))

print '\n[var] %s task, N=%d positions per speed (paper: N=128), total %.0f s' % (task, N, time.time() - t0)
print '[var] speed(cm/s)  RMSE_LSTM(N)  std     RMSE_zero(N)  paper_Fig12(N)  ratio_to_paper'
for v, m, s, z, pp in rows:
    print '[var] %8.1f     %.5f     %.5f  %.5f      %.5f         %.2f' % (v * 10, m, s, z, pp, m / pp)
mono = all(rows[k][1] <= rows[k + 1][1] for k in range(len(rows) - 1))
print '[var] RMSE increases monotonically with speed: %s' % mono
sys.stdout.flush()
os._exit(0)
