# learning-forces (Erickson et al., ICRA 2017) -- PhysX 3.3.4 cloth simulation of robot-assisted
# dressing (gown / shorts) + pretrained Keras-1 LSTMs that infer the force map on the person's limb
# from the end-effector force/torque/velocity. CPU only, headless (Xvfb + Mesa llvmpipe).
#
# Build:   docker build -t osrr/gt-rad__learning-forces:demo .
#
# Demo (default command): runs the gown and shorts dressing simulations with the shipped
# pretrained LSTMs (the README's gownforcemaps.py / shortsforcemaps.py, driven headless),
# prints per-task RMSE of predicted vs simulated force maps, saves screenshots to /out:
#          docker run --rm --cpus=3 -v $PWD/out:/out osrr/gt-rad__learning-forces:demo
#
# Reduced reproduction of the paper's velocity-variation plots (variationtestgown/shorts.py
# subset + variationtestvizmse.py-style RMSE), N random limb positions per speed:
#          docker run --rm --cpus=3 -v $PWD/out:/out osrr/gt-rad__learning-forces:demo \
#              /opt/lf/docker/run_variation.sh 4
#
# Interactive viewer (Linux host with X11; press space to start the simulation):
#          xhost +local:docker
#          docker run --rm -it -e DISPLAY=$DISPLAY -v /tmp/.X11-unix:/tmp/.X11-unix \
#              -w /opt/lf/physx_simulation/pysim osrr/gt-rad__learning-forces:demo python gownforcemaps.py
#
# Training (autogown/autoshorts data collection + learning.py) is intentionally not part of this image's demo.

FROM ubuntu:16.04

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    KERAS_BACKEND=theano \
    THEANO_FLAGS=device=cpu,floatX=float32,base_compiledir=/tmp/theano \
    CUDA_VISIBLE_DEVICES="" \
    MPLBACKEND=Agg

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential cmake curl ca-certificates \
        libeigen3-dev libgoogle-glog-dev libpng-dev zlib1g-dev \
        libboost-system-dev libboost-thread-dev libboost-filesystem-dev \
        freeglut3-dev libglu1-mesa-dev mesa-common-dev libgl1-mesa-dri libxi-dev libxmu-dev \
        xvfb xauth \
        python2.7 python2.7-dev python-pip python-setuptools \
        python-numpy python-scipy python-h5py python-matplotlib python-pil python-yaml python-six python-sklearn \
    && rm -rf /var/lib/apt/lists/*

# Keras 1.x era python stack (models were saved with Keras 1.0.7). pip 8 from 16.04 is upgraded to
# the last py2 pip; versions pinned, --no-deps to keep apt's numpy 1.11 / scipy 0.17.
RUN python -m pip install --no-cache-dir 'pip<21' 'setuptools<45' && \
    python -m pip install --no-cache-dir --no-deps \
        Theano==0.9.0 Keras==1.2.2 PyOpenGL==3.1.0 plotly==2.0.15 \
        requests==2.18.4 decorator==4.4.2 nbformat==4.4.0 pytz==2017.2 \
        ipython_genutils==0.2.0 traitlets==4.3.3 jsonschema==2.6.0 jupyter_core==4.4.0 enum34==1.1.10

# pybind11 of the paper's era (PYBIND11_PLUGIN, py::base<>)
RUN curl -fsSL https://github.com/pybind/pybind11/archive/v2.0.1.tar.gz | tar xz -C /tmp && \
    cp -r /tmp/pybind11-2.0.1/include/pybind11 /usr/local/include/ && rm -rf /tmp/pybind11-2.0.1

COPY PhysXSDK /opt/lf/PhysXSDK
# PhysX 3.3.4 builds with -Werror; gcc 5 raises new warnings -> drop -Werror (copy in image only)
RUN cd /opt/lf/PhysXSDK/Source/compiler/linux64 && \
    sed -i 's/-Werror//g' Makefile*.mk && \
    make release -j3 > /tmp/physx_build.log 2>&1 || (tail -50 /tmp/physx_build.log; exit 1); \
    tail -3 /tmp/physx_build.log; ls /opt/lf/PhysXSDK/Lib/linux64 /opt/lf/PhysXSDK/Bin/linux64

COPY physx_simulation /opt/lf/physx_simulation
RUN cd /opt/lf/physx_simulation && mkdir -p build && cd build && \
    cmake .. -DCMAKE_BUILD_TYPE=Release && make -j3 2>&1 | grep -E "error|Error|Built target|warning: unused" | grep -v "warning" ; \
    ls -la /opt/lf/physx_simulation/build/pysim.so

COPY docker /opt/lf/docker
ENV LD_LIBRARY_PATH=/opt/lf/PhysXSDK/Bin/linux64
WORKDIR /opt/lf/physx_simulation/pysim
CMD ["/opt/lf/docker/run_demo.sh"]
