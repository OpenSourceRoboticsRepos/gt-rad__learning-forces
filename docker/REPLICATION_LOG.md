---
venue: ICRA
year: 2017
repo: gt-rad__learning-forces
url: https://github.com/gt-rad/learning-forces
commit: 3047ed5
paper: "What does the person feel? Learning to infer applied forces during robot-assisted dressing"
languages: C++, Python 2.7
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, .dockerignore, docker/run_demo.sh, docker/demo_forcemaps.py, docker/xrun.sh, docker/run_variation.sh, docker/variation_subset.py
base_image: ubuntu:16.04
gpu_required: "no"
data: bundled (pretrained LSTM weights for gown and shorts; simulation generates its own data)
demo: PhysX gown and shorts dressing simulations with the shipped pretrained LSTMs (gownforcemaps/shortsforcemaps run headless); RMSE of estimated vs simulated force map, screenshots; optional reduced run of the Fig. 12 speed test
run_command: docker build -t osrr/gt-rad__learning-forces:demo . && docker run --rm --cpus=3 -v $PWD/out:/out osrr/gt-rad__learning-forces:demo
result: partial
result_detail: "gown+shorts sequences run with pretrained LSTMs (gown RMSE 0.0089 N vs 0.039 N zero-estimate); reduced Fig. 12 gown N=12: 0.0066/0.0291 N at 12.5/20 cm/s vs paper 0.0057/0.0294 (driven by 1 outlier); shorts N=4 noisy; 1000-seq test-set baseline not available"
fixes: Ubuntu 16.04 + Keras 1.2.2/Theano 0.9.0 (CPU) load the Keras 1.0.7 models; pybind11 2.0.1 for the old PYBIND11_PLUGIN API; -Werror dropped from the PhysX 3.3.4 makefiles (gcc 5); python-sklearn and MPLBACKEND=Agg added (undocumented deps); headless Xvfb wrapper (xvfb-run hangs); simulate without drawing and read the back buffer for screenshots
image_size: 1.07 GB
build_minutes: 5
work_minutes: 95
date: "2026-12-08"
---

## Summary

The PhysX 3.3.4 cloth simulator and its pybind11 Python module build in an Ubuntu 16.04 image in about 5 minutes.
The two pretrained 3-layer LSTMs, saved with Keras 1.0.7, load with Keras 1.2.2 and Theano 0.9.0 on CPU.
The README's inference scripts `gownforcemaps.py` and `shortsforcemaps.py` run headless through a small driver.
Each runs a full 700-step dressing sequence and estimates the force map on the limb at every step.
For the gown the estimate is clearly better than an all-zero estimate: RMSE 0.0089 N against 0.0394 N.
For the shorts the margin is small: 0.0428 N against 0.0484 N.

The paper's baseline RMSE (0.00673 N gown, 0.0488 N shorts) comes from 1000 held-out test sequences that are not in the repository.
It cannot be checked.
Instead, the Fig. 12 speed test (`variationtestgown.py` / `variationtestshorts.py`) was rerun on a subset: the same seeded random limb positions, but N=4 (and N=12 for two gown speeds) instead of 128.
At the in-range speeds the RMSE is about the paper's value: gown 10 cm/s 0.0039 N against 0.0037 N; shorts 17.5–20 cm/s 0.065/0.080 N against 0.059/0.088 N.
With N=4 the gown error rose only mildly with speed (0.0063 N at 20 cm/s against the paper's 0.0294 N).
With N=12 the gown means match the paper: 0.0066 N at 12.5 cm/s (paper 0.0057) and 0.0291 N at 20 cm/s (paper 0.0294).
The 20 cm/s mean depends on a single sequence in which the gown catches on the arm: 0.27 N, while the other 11 are all at or below 0.02 N.
The paper's high-speed numbers are therefore plausible but heavy-tailed, and N=12 cannot confirm them statistically.
For the shorts at N=4 the in-range values are close to the paper's, but the 25–30 cm/s values are lower (0.059/0.084 N against 0.146/0.174 N), with very large variance.
The result is `partial`: the pipeline runs and in-distribution accuracy is plausible, but the main generalization numbers are not matched and the baseline test set is not available.

## Repository

- About 1.1 GB. It vendors the whole NVIDIA PhysX 3.3.4 SDK, including Windows binaries and documentation, plus `physx_simulation/` (C++ simulator, renderer, CMA-ES, pybind11 bindings, Python scripts) and two pretrained models (`pysim/models/*/architectureLSTM.json` + `weights_9.h5`).
- The README lists prerequisites without versions: Python 2.7, Keras, SciPy, TensorFlow or Theano, plotly, PyOpenGL ≥ 3.1.0, pybind11, HDF5, h5py, DART, Eigen.
- The build is `./build_linux.sh`. There are three commits, the last in early 2017. There is no Dockerfile.
- The training pipeline (`autogown.py`/`autoshorts.py` collect 5,400 sequences, then `datapreprocess.py`, then `learning.py`) is out of scope: no networks were trained.
- Only inference with the shipped weights was run: `gownforcemaps.py`, `shortsforcemaps.py` and `variationtest*.py`.

## Steps

1. **Paper/README review.** The models' JSON says `"keras_version": "1.0.7"` with Keras-1 layer configs (`output_dim`, `consume_less`, `inner_init`). The scripts import `Merge` and `Highway`, which Keras 2 removed. `pysim.cpp` uses `PYBIND11_PLUGIN` and `py::base<>`, the pybind11 1.x/2.0 API. I therefore chose Ubuntu 16.04 (gcc 5.4, Python 2.7.12, numpy 1.11 and scipy 0.17 from apt), Keras 1.2.2, Theano 0.9.0 (CPU) and pybind11 2.0.1 headers.
2. **PhysX.** `make release -j3` in `PhysXSDK/Source/compiler/linux64` (my own command, not `build_linux.sh`, which uses `-j$(nproc)`). The makefiles add `-Werror`, so I removed it with `sed` in the image copy; the build then completes in 53 s. I did not build the PhysX Samples (`build_linux.sh` step 2): `physx_simulation` uses only Samples headers and links no Samples library.
3. **physx_simulation.** `cmake .. && make -j3` builds `CMAES`, `simulator`, `myUtils`, `renderer`, `evaluator`, `policySearch` and `build/pysim.so` with no changes (19 s). `find_package(DART)` is optional and not needed.
4. **First run:** `ImportError: No module named _tkinter` (matplotlib TkAgg). Fix: `MPLBACKEND=Agg`.
5. `datapreprocess.py` imports `sklearn`, which the README does not list. I added `python-sklearn` from apt. Then `ImportError: cannot import name parallel` appeared because a pip `joblib==0.11` shadowed the joblib that Debian's sklearn expects. Fix: use apt `python-joblib` 0.9.4.
6. **Headless GL.** `xvfb-run` hung inside the container: Xvfb started, but the script never ran. `docker/xrun.sh` now starts Xvfb itself. Mesa llvmpipe compiles the `#version 130` force-map shader.
7. **Speed.** Driving the upstream `render()` loop costs about 3.5 s per frame on CPU. A 1920x1080 frame is drawn with a per-fragment shader over 300–400 force points, so a 700-step sequence would take about 40 min. `demo_forcemaps.py` runs the simulation half of `render()` (`simulate(3)`, `recordData()`, LSTM prediction) at every step and draws only 5 frames for screenshots. One sequence then takes about 50 s (gown) and 25 s (shorts).
8. **Screenshots** read through `glReadBuffer(GL_FRONT)` came out black under Xvfb. The driver disables the swap while drawing a screenshot frame and reads the back buffer, which gives correct images.
9. **Fig. 12 subset.** `docker/variation_subset.py` imports the upstream `VariationTest` classes. That gives the same `np.random.seed(1000)` positions and splines, and the same scoring every 10 steps. It runs the first N positions for a subset of speeds and scores them exactly as `variationtestvizmse.plotComparison` does. It also reports the RMSE of an all-zero estimate.
   - Upstream `variationtestgown.py` launches `nohup python variationtest.py -run ...`, but that file does not exist. The script is named `variationtestgown.py`, so the documented regeneration command starts 16 failing processes.
   - The baseline sets `maxtotalforce_2016-09-11_*` and the `randomPositionsSplines_*_New` files that `variationtestvizmse.py` reads are not in the repository. That script's speed and rotation values are hard-coded, so running it only redraws the paper's curves.

## Result

Default demo (`docker run ... osrr/gt-rad__learning-forces:demo`, `--cpus=3`, host load average 8–11 of 16 cores, 1 min 20 s in total):

```
[demo] keras 1.2.2, theano 0.9.0 (device cpu), numpy 1.11.0
[demo] gown step 403  running RMSE 0.00232 N  (sum true force 1.000 N, sum est. force 1.107 N)
[demo] gown step 603  running RMSE 0.00688 N  (sum true force 4.891 N, sum est. force 3.768 N)
[demo] gown: 698 LSTM time steps in 47.7 s; RMSE(LSTM) = 0.00887 N, RMSE(zero estimate) = 0.03941 N, ratio 0.23
[demo] gown RESULT: PASS
[demo] shorts step 503  running RMSE 0.02803 N  (sum true force 13.548 N, sum est. force 14.504 N)
[demo] shorts step 603  running RMSE 0.04393 N  (sum true force 6.205 N, sum est. force 1.429 N)
[demo] shorts: 698 LSTM time steps in 27.6 s; RMSE(LSTM) = 0.04281 N, RMSE(zero estimate) = 0.04839 N, ratio 0.88
[demo] shorts RESULT: PASS
[demo] RESULT: PASS (gown + shorts; outputs in /out)
```

The output is screenshots of the dual-limb view (ground-truth limb and LSTM-estimate limb, cloth mesh, end effector, force/torque/velocity arrows) at steps 151/300/450/600/final, plus `*_per_step.csv`. The gown sequence uses 12.5 cm/s and the shorts sequence 20 cm/s; each is the README script's fixed scenario.

Reduced Fig. 12 (`run_variation.sh 4`, 18 min, host load 8–11). RMSE in newtons, averaged over N positions; the paper column is from `variationtestvizmse.py` (N=128):

| task | speed (cm/s) | N | RMSE LSTM (std) | RMSE zero estimate | paper Fig. 12 |
|---|---|---|---|---|---|
| gown | 10.0 | 4 | 0.00387 (0.0016) | 0.00587 | 0.00367 |
| gown | 12.5 | 4 | 0.00434 (0.0009) | 0.00792 | 0.00572 |
| gown | 15.0 | 4 | 0.00489 (0.0013) | 0.00941 | 0.01025 |
| gown | 20.0 | 4 | 0.00626 (0.0030) | 0.01071 | 0.02942 |
| gown | 12.5 | 12 | 0.00664 (0.0079) | 0.01139 | 0.00572 |
| gown | 20.0 | 12 | 0.02911 (0.0730) | 0.03559 | 0.02942 |
| shorts | 15.0 | 4 | 0.0258 (0.014) | 0.0658 | 0.0352 |
| shorts | 17.5 | 4 | 0.0649 (0.054) | 0.0878 | 0.0594 |
| shorts | 20.0 | 4 | 0.0801 (0.059) | 0.1286 | 0.0877 |
| shorts | 25.0 | 4 | 0.0589 (0.072) | 0.1112 | 0.1458 |
| shorts | 30.0 | 4 | 0.0841 (0.116) | 0.1272 | 0.1740 |

In the N=12 run (16 min, host load 8–11), loc 9 at 20 cm/s has RMSE 0.271 N (gown caught on the arm); the other 11 positions are all at or below 0.020 N.
Positions 0–3 repeat the N=4 run to within about 1% (0.00927 against 0.00933 N for loc 0), so PhysX is only nearly deterministic.

Paper text for comparison: gown baseline 0.00673 N and shorts baseline 0.0488 N, over 1000 test sequences that are not available. The paper gives 0.0294 N at 20 cm/s for the gown, "4.4 times the baseline". For the shorts it reports about 3x the baseline at 25 cm/s and 3.6x at 30 cm/s.

## How to reproduce

```
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/gt-rad__learning-forces.git
cd gt-rad__learning-forces
docker build -t osrr/gt-rad__learning-forces:demo .
mkdir -p out && docker run --rm --cpus=3 -v $PWD/out:/out osrr/gt-rad__learning-forces:demo
# reduced Fig. 12 speed test (N positions per speed, ~20 min for N=4 on 3 cores)
docker run --rm --cpus=3 osrr/gt-rad__learning-forces:demo /opt/lf/docker/run_variation.sh 4
# custom subset, e.g. gown, 12 positions, speeds 12.5 and 20 cm/s
docker run --rm --cpus=3 osrr/gt-rad__learning-forces:demo python /opt/lf/docker/variation_subset.py gown 12 1.25 2.0
```

## Limitations / notes

- **CPU only:** `CUDA_VISIBLE_DEVICES=""`, Theano `device=cpu`, PhysX cloth on CPU, Mesa llvmpipe for rendering. No GPU is needed: the LSTM is small and the PhysX GPU libraries are not used.
- **Not checked:**
  - The test-set baseline (1000 sequences from the training data collection) is not shipped.
  - The rotation experiments (Fig. 13) were not rerun.
  - The Fig. 12 subset is small (N=4/12 against 128), and its per-position variance is large, especially for the shorts.
- **Positions may differ from the paper's.** The limb positions come from `np.random.seed(1000)` with numpy 1.11. The authors loaded saved `randomPositionsSplines_*_New` files, which may hold other positions.
- **Possible simulation differences:** a different compiler (gcc 5 without `-Werror`, `-ffast-math`) can change the PhysX cloth trajectories slightly. This could change how often the gown gets caught at high speed, and those catches dominate the paper's high-speed RMSE.
- **Upstream `build_linux.sh`:**
  - It runs `make -j$(nproc)`.
  - Its `cd` commands are relative to the previous step. If the PhysX Source `build/` directory already exists, step 1 is skipped and the next `cd ../../../Samples/...` is resolved from the wrong directory, so `make` runs where there is no Makefile.
  - I did not use it; the Dockerfile runs the same two `make`/`cmake` steps with explicit paths.
- **Upstream viewer:** the scripts open a fullscreen 1920x1080 GLUT window and wait for the space key. `demo_forcemaps.py` drives the same classes without the GLUT main loop.

## Comparison with Try to Start It! (2018)

The RA-L 2019 review (ref. [11]) recorded the repository as follows:

- Table I: Linux, C++/Python, dependencies Keras, SciPy, Theano, plotly, PyOpenGL.
- Fig. 5: "partial documentation".
- Table V (not yet working): `make: *** No targets specified and no makefile found. Stop.`

What has changed since then:

- **Probably still occurs:** that error matches the fragile relative `cd` chain in `build_linux.sh`. The repository has not changed since 2017, so following the README literally can still fail the same way, for example on a second run when the Source `build/` directory exists, or when the script is not started from the repository root.
- **Fixed here:** running the PhysX `make` and the cmake build from explicit directories avoids the error. Both build in about 1 min 15 s once `-Werror` is removed for a newer gcc.
- **Still undocumented:** package versions are not given, and the code only works with Keras 1.x/Theano on Python 2.7 and pybind11 ≤ 2.x. These had to be inferred from the model JSON and the binding code.
- **New problems found:**
  - Undocumented dependencies: scikit-learn, and the matplotlib backend.
  - The broken `variationtest.py` file name in the regeneration scripts.
  - The test-set data behind the paper's baseline numbers is missing.
  - The GUI-only entry points make a headless run impossible without a driver.
- **Status now:** the simulation and pretrained-model inference work. In 2018 nothing ran.
