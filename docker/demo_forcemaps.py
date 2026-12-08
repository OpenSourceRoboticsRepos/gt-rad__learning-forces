"""Headless driver for the README's gownforcemaps.py / shortsforcemaps.py.

Instantiates the upstream LearningGown / LearningShorts classes (PhysX cloth simulation + stateful
pretrained LSTM), runs one full dressing sequence without the GLUT main loop, and reports the RMSE
between the LSTM-estimated force map and the simulated ground truth force map (same masking as
variationtestvizmse.py), plus the RMSE of an all-zero estimate for reference. Screenshots
(ground truth limb on top, estimate below) are written to the output directory.

usage: python demo_forcemaps.py gown|shorts [outdir] [max_steps]
"""
import os, sys, time
PYSIM = '/opt/lf/physx_simulation/pysim'
sys.path.insert(0, PYSIM)
os.chdir(PYSIM)
import numpy as np
from OpenGL.GLUT import glutMainLoopEvent

task = sys.argv[1] if len(sys.argv) > 1 else 'gown'
outdir = sys.argv[2] if len(sys.argv) > 2 else '/out'
maxSteps = int(sys.argv[3]) if len(sys.argv) > 3 else 100000
if not os.path.exists(outdir):
    os.makedirs(outdir)

t0 = time.time()
if task == 'gown':
    from gownforcemaps import LearningGown
    sim = LearningGown('2016-09-10_18-25-14_18-10-54_ForceTorqueVelocity_rawPressuremap_neoarm', 9, hdVideo=False)
    crop = [690, 360, 865, 248, 85, 245]
else:
    from shortsforcemaps import LearningShorts
    sim = LearningShorts('2016-09-11_04-41-18_03-49-00_ForceTorqueVelocity_rawPressuremap_neoleg', 9, hdVideo=False)
    crop = [690, 360, 715, 540, 250, 5]
print '[demo] %s: simulator + LSTM loaded in %.1f s' % (task, time.time() - t0)

done = [False]
def keyPress(key, x, y):
    # render() presses ' ' then 'r' when the sequence is over; stop instead of resetting
    done[0] = True
sim.keyPress = keyPress

# Xvfb/Mesa: the front buffer read by BaseSim.saveScreenshot is black after glutSwapBuffers, so for
# headless screenshots draw into the back buffer, skip the swap and read the back buffer.
import basesim
from OpenGL import GL as _GL
basesim.glutSwapBuffers = lambda: _GL.glFinish()
basesim.glReadBuffer = lambda b: _GL.glReadBuffer(_GL.GL_BACK)

glutMainLoopEvent()
sim.reshape(sim.width, sim.height)
sqErr, sqZero, nPts, steps = 0.0, 0.0, 0, 0
perStep = []
shots = set([150, 300, 450, 600])
t0 = time.time()
lastStep = -1
def step():
    # same as the simulation half of BaseSim.render(), without drawing (software GL at 1920x1080
    # with the per-fragment force-map shader costs ~3 s/frame on CPU); frames are drawn only for screenshots
    sim.simulator.simulate(3)
    if sim.simulator.recorded_time:
        sim.recordData()
        sim.simStep += 1
    if sim.simulator.simulated_step < -1:
        done[0] = True

def draw():
    sim.simulating = False
    s = sim.simStep
    sim.render()
    sim.simStep = s  # render() also increments the step counter

while not done[0] and sim.simStep < maxSteps:
    step()
    if sim.y is not None and sim.simStep != lastStep:
        lastStep = sim.simStep
        pred = np.array(sim.predictions[0, 0], dtype=np.float64)
        pred[sim.predActivations[0, 0] < 0] = 0
        pred[pred < 0] = 0
        y = np.array(sim.y[0, 0], dtype=np.float64)
        y[sim.yActivations[0, 0] < 0] = 0
        sqErr += np.sum((y - pred) ** 2)
        sqZero += np.sum(y ** 2)
        nPts += len(y)
        steps += 1
        perStep.append((sim.simStep, np.sqrt(np.mean((y - pred) ** 2)), np.sum(y), np.sum(pred)))
        if sim.simStep in shots:
            glutMainLoopEvent(); draw()
            sim.saveScreenshot(outdir, filename='_%s_step%03d.png' % (task, sim.simStep), dualCrop=crop)
        if steps % 100 == 0:
            print '[demo] %s step %d  running RMSE %.5f N  (sum true force %.3f N, sum est. force %.3f N)' % (
                task, sim.simStep, np.sqrt(sqErr / nPts), perStep[-1][2], perStep[-1][3])
            sys.stdout.flush()
glutMainLoopEvent(); draw()
sim.saveScreenshot(outdir, filename='_%s_final.png' % task, dualCrop=crop)
elapsed = time.time() - t0
rmse = np.sqrt(sqErr / max(nPts, 1))
rmseZero = np.sqrt(sqZero / max(nPts, 1))
np.savetxt(os.path.join(outdir, '%s_per_step.csv' % task), np.array(perStep), delimiter=',',
           header='step,rmse_N,sum_true_force_N,sum_est_force_N', comments='')
print '[demo] %s: %d LSTM time steps in %.1f s; RMSE(LSTM) = %.5f N, RMSE(zero estimate) = %.5f N, ratio %.2f' % (
    task, steps, elapsed, rmse, rmseZero, rmse / max(rmseZero, 1e-12))
ok = steps >= 500 and np.isfinite(rmse) and rmse < rmseZero
print '[demo] %s RESULT: %s' % (task, 'PASS' if ok else 'FAIL')
sys.stdout.flush()
os._exit(0 if ok else 1)
