---
venue: RAL
year: 2020
repo: stepjam__RLBench
url: https://github.com/stepjam/RLBench
commit: 02720bb
paper: "RLBench: The Robot Learning Benchmark & Learning Environment"
languages: Python
ros: none
upstream_docker: none
replication_files: CLAUDE.md, Dockerfile, docker/run_demo.sh, docker/census.py, docker/demos.py, docker/xvfb_run.sh
base_image: ubuntu:20.04
gpu_required: "no"
data: "downloaded CoppeliaSim EDU V4.1.0 for Ubuntu 20.04 (156 MB, public link, no registration); task scenes bundled"
demo: "Headless (Xvfb + Mesa llvmpipe, CPU only) census of all tasks/variations and task sets, then motion-planned demos (task.get_demos live) with 5 cameras at 128x128 for 16 tasks x up to 2 variations"
run_command: "docker build --progress=plain -t osrr/stepjam__rlbench:demo . && docker run --rm --cpus=3 --shm-size=1g --name osrr_rlbench -v $PWD/out:/out osrr/stepjam__rlbench:demo"
result: partial
result_detail: "106/106 tasks load (568 variations; 100 tasks in the FS95+5/MT100 sets, as in the paper); demos for 16/16 sampled tasks, 28/33 planning attempts succeeded (stack_blocks 2/4, light_bulb_in 2/3, sweep_to_dustpan 1/3, others 100%), 54-494 steps, 0.53 s/step on 3 CPU cores; 5 cameras x RGB/depth/mask/point cloud + proprioception; pytest 31 unit tests passed"
fixes: "none upstream; PyRep pinned to commit 8f420be; numpy<1.25 for Python 3.8; Xvfb + llvmpipe instead of the README's NVIDIA X setup; numpy int64 JSON serialization in own census script"
image_size: 2.9 GB
build_minutes: 4
work_minutes: 95
date: "2026-12-07"
---

## Summary

RLBench is a benchmark of hand-designed manipulation tasks for a simulated Franka Panda in CoppeliaSim,
used from Python through PyRep. Demonstrations come from motion planning through waypoints stored in each
task scene. The paper's RL and imitation-learning baselines are out of scope (no training). I replicated the
benchmark itself in Docker. CoppeliaSim EDU 4.1.0 (the version the README asks for, public download), PyRep
and RLBench 1.2.0 run headless and CPU-only under Xvfb with Mesa llvmpipe (the GPU was down). Three checks were run:

1. **Census:** loads every task file into the scene and records its variation count and description, then checks
   the task sets.
2. **Demos:** generates live motion-planned demonstrations for 16 tasks across the paper's range of difficulty, with
   the full observation config used by `rlbench/dataset_generator.py` (5 cameras at 128x128, OpenGL3 renderer).
3. **Unit tests:** runs a subset of the repository's unit tests.

All three worked:
- 106/106 tasks load.
- Every sampled task produced demos.
- 28/33 planning attempts succeeded.
- 31 unit tests passed.

## Repository

- `rlbench/environment.py`, `task_environment.py`: the `Environment` and `TaskEnvironment` APIs (variations,
  reset, step, `get_demos`).
- `rlbench/backend/scene.py`: observation capture (5 cameras plus proprioception) and `get_demo`, which follows the
  task waypoints with OMPL path planning inside CoppeliaSim.
- `rlbench/tasks/*.py` and `rlbench/task_ttms/*.ttm`: 106 task definitions and 107 models. `cut_vegetables.ttm` has
  no Python file.
- `rlbench/tasks/__init__.py`: task sets for few-shot learning (FS10/25/50/95, each with 5 test tasks) and multi-task
  learning (MT15/30/55/100).
- `rlbench/dataset_generator.py`: the dataset generator. `tools/task_builder.py`, `task_validator.py`: task authoring tools.
- `tests/unit`: unit tests. `tests/demos`: runs the task validator on every task.
- Upstream CI (GitHub Actions) uses Ubuntu 20.04 + Xvfb + CoppeliaSim 4.1.0. There are no Docker files upstream.

## Steps

1. Read the README, `setup.py` and the CI workflows. RLBench 1.2.0 needs CoppeliaSim 4.1.0, PyRep from git, and
   gymnasium 1.0.0a2, which `rlbench/__init__.py` imports unconditionally.
2. Checked the CoppeliaSim download link: `https://downloads.coppeliarobotics.com/V4_1_0/CoppeliaSim_Edu_V4_1_0_Ubuntu20_04.tar.xz`
   returns HTTP 200 (156 MB, no registration).
   - Licence: CoppeliaSim **EDU** is free for students, teachers, professors, schools and universities (education and
     research). Commercial use needs a PRO licence.
3. Wrote the `Dockerfile`:
   - Base and Python: Ubuntu 20.04 with Python 3.8.
   - Libraries: Qt5 runtime libs, Xvfb and Mesa.
   - CoppeliaSim goes in `/opt/CoppeliaSim`.
   - Pins: numpy<1.25 and PyRep pinned to commit `8f420be` (its HEAD at replication time).
   - RLBench is installed with `pip install ".[gym,dev]"`.
   - The first build failed only because `docker/` did not exist yet (`chmod: cannot access 'docker/*.sh'`). PyRep's
     cffi build worked first time. Total build time is about 4 min.
4. Wrote `docker/census.py`, `docker/demos.py` and `docker/run_demo.sh`. A test run with `reach_target` and
   `pick_and_lift` passed: 53 steps in 21.7 s and 167 steps in 74.4 s.
5. First full run: the census printed correctly, but `json.dump` failed on numpy `int64` variation counts. I stopped
   the run, added a JSON `default=` handler and rebuilt. Second full run: PASS in 58 min.
   - Host load: 8.2 at the start and 12.1 at the end (16 cores).
   - The container stayed at about 310% CPU (`--cpus=3`).
6. Ran the unit tests in a separate container (`docker/xvfb_run.sh pytest ...`): 31 passed in 13 min 56 s
   (load 6.9 at the start, 12.4 at the end).
7. Cosmetic fix: in `run_demo.sh`, `grep -v` block-buffered the progress lines, so I switched to `--line-buffered`.

## Result

Census (`docker/census.py`, 85 s):
```
[census] task .py files: 106; task .ttm models: 107
[census] task set FS10_V1: train=10 test=5 unique=15
[census] task set FS95_V1: train=95 test=5 unique=100
[census] task set MT100_V1: train=100 test=0 unique=100
[census] SUMMARY tasks_loaded=106/106 total_variations=568 single_variation_tasks=63 max_variations=60 time=85s
```
- Distribution of variation counts per task: 1 (63 tasks), 2 (8), 3 (14), 5 (2), 9 (1), 18 (1), 20 (15), 50 (1), 60 (1).
- The 100 tasks in MT100_V1 have 535 variations.
- The 6 tasks outside the sets were added after the paper: `lift_numbered_block`, `open_washing_machine`,
  `pick_and_lift_small`, `put_all_groceries_in_cupboard`, `setup_chess`, `stack_chairs`.
- Examples: `stack_blocks` has 60 variations, `push_buttons` 50, `reach_target` and `pick_and_lift` 20 each, and
  `open_drawer` 3.

Demos (128x128, all 5 cameras, OpenGL3, llvmpipe on 3 cores; one "attempt" is one `scene.get_demo` call):
```
[demos] TASK reach_target: variations=20 used=[0, 11] demos=2/2 attempts (rate 1.00) mean_len=54 mean_time=23.3s
[demos] TASK push_button: variations=18 used=[0, 6] demos=2/2 attempts (rate 1.00) mean_len=90 mean_time=38.1s
[demos] TASK pick_and_lift: variations=20 used=[0, 7] demos=2/2 attempts (rate 1.00) mean_len=124 mean_time=52.5s
[demos] TASK pick_up_cup: variations=20 used=[0, 6] demos=2/2 attempts (rate 1.00) mean_len=106 mean_time=72.7s
[demos] TASK stack_blocks: variations=60 used=[0, 23] demos=2/4 attempts (rate 0.50) mean_len=494 mean_time=219.8s
[demos] TASK open_drawer: variations=3 used=[0, 1] demos=2/2 attempts (rate 1.00) mean_len=100 mean_time=50.4s
[demos] TASK close_drawer: variations=3 used=[0, 2] demos=2/2 attempts (rate 1.00) mean_len=94 mean_time=48.1s
[demos] TASK open_box: variations=1 used=[0] demos=1/1 attempts (rate 1.00) mean_len=206 mean_time=93.0s
[demos] TASK take_lid_off_saucepan: variations=1 used=[0] demos=1/1 attempts (rate 1.00) mean_len=71 mean_time=35.7s
[demos] TASK put_item_in_drawer: variations=3 used=[0, 1] demos=2/2 attempts (rate 1.00) mean_len=299 mean_time=167.0s
[demos] TASK turn_tap: variations=2 used=[0, 1] demos=2/2 attempts (rate 1.00) mean_len=165 mean_time=97.9s
[demos] TASK slide_block_to_target: variations=1 used=[0] demos=1/1 attempts (rate 1.00) mean_len=97 mean_time=43.1s
[demos] TASK insert_onto_square_peg: variations=20 used=[0, 17] demos=2/2 attempts (rate 1.00) mean_len=236 mean_time=122.7s
[demos] TASK put_groceries_in_cupboard: variations=9 used=[0, 3] demos=2/2 attempts (rate 1.00) mean_len=254 mean_time=211.0s
[demos] TASK light_bulb_in: variations=20 used=[0, 6] demos=2/3 attempts (rate 0.67) mean_len=228 mean_time=102.7s
[demos] TASK sweep_to_dustpan: variations=1 used=[0] demos=1/3 attempts (rate 0.33) mean_len=120 mean_time=60.3s
[demo] tasks with >=1 successful demo: 16/16; demos 28/33 attempts (0.85)
[demo] RESULT: PASS
```
- Throughput: 4977 recorded steps in 2645 s, which is 0.53 s per step. Host load averages were 8 to 12.
- Failed attempts ended with "Could not collect demos" (a path-planning failure or a final state that did not succeed):
  - `stack_blocks` variation 23: 2 failures.
  - `light_bulb_in`: 1 failure.
  - `sweep_to_dustpan`: 2 failures.

Observation fields per step (from the first observation):
- 5 cameras: `left_shoulder`, `right_shoulder`, `overhead`, `wrist` and `front`. Each gives `rgb` [128,128,3],
  `depth` [128,128], `mask` [128,128] and `point_cloud` [128,128,3].
- Proprioception:
  - Joints: `joint_positions`, `joint_velocities`, `joint_forces` [7].
  - Gripper: `gripper_open`, `gripper_pose` [7], `gripper_matrix` [4,4], `gripper_joint_positions` [2],
    `gripper_touch_forces` [6].
- Task state: `task_low_dim_state`.
- `misc`: camera intrinsics, extrinsics, near and far planes, `joint_poses` and `variation_index`.

Sample mid-demo frames (RGB row and depth row) are written to `out/samples/<task>.png`. Shadows render correctly
under llvmpipe.

Unit tests (`test_environment`, `test_task_sets`, `test_scene`, `test_gym`, `test_domain_randomization_environment`):
`31 passed, 5 warnings in 835.78s`.

### Comparison with the paper (arXiv 1909.12271, the RA-L version)

| Paper | Code (v1.2.0, observed) |
|---|---|
| 100 unique hand-designed tasks | 106 task files load. The task sets FS95_V1 (95 train + 5 test) and MT100_V1 contain exactly 100 unique tasks. The other 6 tasks were added later. |
| Few-shot challenge: 10% of the 100 tasks are test tasks | FS sets use 5 test tasks (5%) for every training-set size (10/25/50/95) |
| Each task has one or more variations, each with textual descriptions. The paper gives no per-task variation table. | 568 variations in total (535 in the 100 set tasks), 63 tasks with a single variation, at most 60 (`stack_blocks`). Every task returned a description for variation 0. |
| Observations: RGB, depth and mask from an over-the-shoulder stereo pair plus an eye-in-hand camera; joint angles, velocities and torques; gripper pose | All of these are present. The code adds overhead and front cameras (5 in total) and point clouds. |
| Infinite demos from motion planning (OMPL) through waypoints | Confirmed: `get_demos(live_demos=True)` plans each waypoint with OMPL. 85% of single attempts succeeded on the sample. |
| Demo lengths of 100 to 1000 steps (Fig. 7, 75 tasks, first variation) | Sampled means range from 54 (`reach_target`) to 494 (`stack_blocks`), consistent with the figure apart from very short reaching. |

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/stepjam__RLBench.git
cd stepjam__RLBench
docker build --progress=plain -t osrr/stepjam__rlbench:demo .     # ~4 min, downloads CoppeliaSim EDU 4.1.0
mkdir -p out
docker run --rm --cpus=3 --shm-size=1g --name osrr_rlbench -v $PWD/out:/out osrr/stepjam__rlbench:demo
# about 1 h on 3 CPU cores. Outputs: out/census.json, out/demo_results.json, out/samples/*.png
# faster: -e DEMO_CENSUS=0 -e DEMO_TASKS="reach_target pick_and_lift" -e DEMO_VARIATIONS=1 -e DEMO_IMAGE_SIZE=64
# unit tests (about 14 min):
docker run --rm --cpus=3 --shm-size=1g osrr/stepjam__rlbench:demo bash docker/xvfb_run.sh \
  python3 -m pytest -q tests/unit/test_environment.py tests/unit/test_task_sets.py tests/unit/test_scene.py \
  tests/unit/test_gym.py tests/unit/test_domain_randomization_environment.py
```

## Limitations / notes

- **CPU only:** the host GPU was down, so everything ran headless on Mesa llvmpipe. A GPU X server (the README's
  `nvidia-xconfig` path) would be much faster. I kept the default 128x128 resolution; it was not reduced.
- **Not run:**
  - `tests/demos`: the task validator over all 106 tasks would take many hours on CPU.
  - `tests/unit/test_tasks.py` and `tests/unit/test_examples.py`.
  - The paper's RL and imitation-learning baselines, which are out of scope (training).
- **Success rates:** they come from a small sample (1 episode for each of up to 2 variations, so 1 to 4 attempts per
  task) and are only indicative. `get_demos` retries internally up to 10 times by default, so in normal use the
  failures above would usually be retried away.
- **Pins:**
  - PyRep is installed from the commit `8f420be` because PyRep has no tagged release on PyPI.
  - CoppeliaSim EDU is under the educational licence (free for education and research; commercial use needs a PRO
    licence).

## Reviewer note (result changed from success to partial)

The benchmark itself is reproduced (106 tasks load, 100 in the paper's few-shot/multi-task sets; motion-planned
demonstrations for all 16 sampled tasks, 28/33 planning attempts; all observation modalities), but the paper's
experimental results are the learning baselines (reinforcement learning and imitation learning on the task
suite), which are out of scope here (no NN/RL training). As for PyElastica, the environment works, but the paper's
reported results were not checked.
