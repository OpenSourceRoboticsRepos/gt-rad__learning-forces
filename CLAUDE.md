# CLAUDE.md

## What this is

Reference code for Erickson et al., "What Does the Person Feel? Learning to Infer Applied Forces During
Robot-Assisted Dressing" (ICRA 2017). A PhysX 3.3.4 cloth simulation (C++, exposed to Python 2.7 via
pybind11) simulates a robot pulling a hospital gown onto an arm or shorts onto a leg; a 3-layer LSTM
(Keras 1.x) maps the end effector's force/torque/velocity (9-D) to a force map over 300 (arm) / 400
(leg) points on the limb. Two pretrained models are shipped in `physx_simulation/pysim/models/`.

## Layout

- `PhysXSDK/` - vendored NVIDIA PhysX 3.3.4 SDK (source + Makefiles for linux64; ~1 GB incl. Windows bins).
- `physx_simulation/source/` - simulator (`gownSimulator`, `shortsSimulator`, cloth, sphere-capsule limb),
  renderer, CMA-ES; `pysim/bindings/pysim.cpp` builds `build/pysim.so`.
- `physx_simulation/pysim/` - Python: `basesim.py` (GLUT viewer), `gownforcemaps.py` / `shortsforcemaps.py`
  (live LSTM inference vs ground truth, dual-limb view), `variationtest{gown,shorts}.py` (speed/rotation
  generalization test set with the pretrained LSTMs), `variationtestvizmse.py` (paper plots, RMSE values
  hard-coded), `autogown/autoshorts.py` + `datapreprocess.py` + `learning.py` (data collection + training).
- `physx_simulation/Mesh`, `Data`, `config` - garment meshes and settings.

## Build (upstream)

`./build_linux.sh` (make PhysX Source + Samples, then cmake/make `physx_simulation`). Needs gcc, Eigen,
glog, libpng, freeglut, Boost, Python 2.7 headers, pybind11 (2016-era API: `PYBIND11_PLUGIN`, `py::base`).

## Run (upstream)

`cd physx_simulation/pysim && python gownforcemaps.py` opens a GLUT window; press space to start.

## Docker (replication)

- `Dockerfile` (Ubuntu 16.04, gcc 5, Python 2.7, Keras 1.2.2 + Theano 0.9.0 CPU, pybind11 2.0.1,
  PhysX built with `-Werror` removed in the image copy). Samples are not built (not needed).
- `docker/run_demo.sh` (default CMD): runs `docker/demo_forcemaps.py` for gown and shorts under a private
  Xvfb (`docker/xrun.sh`), prints RMSE(LSTM) vs RMSE(zero estimate), writes screenshots + per-step CSV to `/out`.
- `docker/run_variation.sh N`: `docker/variation_subset.py` reruns a subset (first N positions, some speeds)
  of the paper's Fig. 12 speed-variation test and compares with the values in `variationtestvizmse.py`.

```
docker build -t osrr/gt-rad__learning-forces:demo .
docker run --rm --cpus=3 -v $PWD/out:/out osrr/gt-rad__learning-forces:demo
docker run --rm --cpus=3 osrr/gt-rad__learning-forces:demo /opt/lf/docker/run_variation.sh 4
```

Training (`autogown.py`, `autoshorts.py`, `learning.py`) is out of scope of the replication.
