#### Headless, CPU-only RLBench replication image (RLBench 1.2.0 + PyRep + CoppeliaSim EDU 4.1.0).
####
#### CoppeliaSim EDU V4.1.0 (Ubuntu 20.04 build) is fetched from the public download link the
#### README uses (no registration). CoppeliaSim EDU is free for students, teachers, professors,
#### schools and universities (educational / research use, no commercial use).
#### Rendering: Xvfb + Mesa llvmpipe (software OpenGL); no NVIDIA GPU is required.
####
#### Build (from the repository root):
####   docker build --progress=plain -t osrr/stepjam__rlbench:demo .
####
#### Run the default demo (task/variation census of all tasks + motion-planned demos for a
#### sample of tasks, prints "[demo] RESULT: PASS|FAIL"):
####   docker run --rm --cpus=3 --shm-size=1g --name osrr_rlbench osrr/stepjam__rlbench:demo
#### Options (environment variables, see docker/run_demo.sh):
####   -e DEMO_TASKS="reach_target open_drawer ..."  -e DEMO_EPISODES=3  -e DEMO_VARIATIONS=2
####   -e DEMO_IMAGE_SIZE=64  -e DEMO_CENSUS=0 (skip the variation census)
####   -v $PWD/out:/out  (writes /out/demo_results.json, /out/census.json, sample PNGs)
#### Repo tests (slow; tests/demos validates every task):
####   docker run --rm --cpus=3 --shm-size=1g osrr/stepjam__rlbench:demo \
####     bash docker/xvfb_run.sh pytest -v tests/unit
FROM ubuntu:20.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip python3-dev python3-setuptools build-essential git wget ca-certificates \
        xz-utils xvfb xauth libgl1-mesa-dri libgl1-mesa-glx libglu1-mesa libegl1 mesa-utils \
        libqt5gui5 libqt5widgets5 libqt5opengl5 libqt5network5 libqt5serialport5 libqt5printsupport5 \
        libxkbcommon-x11-0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 \
        libxcb-render-util0 libxcb-xinerama0 libxcb-xkb1 libxcb-shape0 libxcb-xfixes0 \
        libsqlite3-0 libffi-dev libxrender1 libxi6 libsm6 libice6 libdbus-1-3 libfontconfig1 \
    && rm -rf /var/lib/apt/lists/*

ENV COPPELIASIM_ROOT=/opt/CoppeliaSim
ENV LD_LIBRARY_PATH=/opt/CoppeliaSim:/opt/CoppeliaSim/platforms \
    QT_QPA_PLATFORM_PLUGIN_PATH=/opt/CoppeliaSim \
    LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe
RUN mkdir -p ${COPPELIASIM_ROOT} && \
    wget -q https://downloads.coppeliarobotics.com/V4_1_0/CoppeliaSim_Edu_V4_1_0_Ubuntu20_04.tar.xz -O /tmp/cs.tar.xz && \
    tar -xf /tmp/cs.tar.xz -C ${COPPELIASIM_ROOT} --strip-components 1 && rm /tmp/cs.tar.xz

# PyRep pinned to the HEAD commit at replication time (2026-12-07).
ARG PYREP_COMMIT=8f420be8064b1970aae18a9cfbc978dfb15747ef
RUN python3 -m pip install --no-cache-dir --upgrade "pip<24" "setuptools<70" wheel && \
    python3 -m pip install --no-cache-dir "numpy<1.25" "cffi>=1.15" && \
    python3 -m pip install --no-cache-dir "pyrep @ git+https://github.com/stepjam/PyRep.git@${PYREP_COMMIT}"

WORKDIR /rlbench
COPY . /rlbench
RUN python3 -m pip install --no-cache-dir ".[gym,dev]" && chmod +x docker/*.sh

CMD ["bash", "docker/run_demo.sh"]
