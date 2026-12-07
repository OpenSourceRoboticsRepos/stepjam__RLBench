"""Generate motion-planned demonstrations (task.get_demos(live_demos=True)) for a
sample of tasks, with all 5 cameras (RGB/depth/mask/point cloud) + proprioception,
the same observation config as rlbench/dataset_generator.py. Records per task:
attempts, successful demos, demo length (steps) and wall time per demo."""
import json, os, sys, time, argparse
import numpy as np
from PIL import Image
from pyrep.const import RenderMode
from rlbench.environment import Environment
from rlbench.observation_config import ObservationConfig
from rlbench.action_modes.action_mode import MoveArmThenGripper
from rlbench.action_modes.arm_action_modes import JointVelocity
from rlbench.action_modes.gripper_action_modes import Discrete
from rlbench.backend.utils import task_file_to_task_class

p = argparse.ArgumentParser()
p.add_argument('--tasks', nargs='+', required=True)
p.add_argument('--episodes', type=int, default=2, help='episodes per variation')
p.add_argument('--variations', type=int, default=2, help='variations per task (0 and random others)')
p.add_argument('--image_size', type=int, default=128)
p.add_argument('--max_attempts', type=int, default=5)
p.add_argument('--out', default='/out')
p.add_argument('--seed', type=int, default=0)
a = p.parse_args()
np.random.seed(a.seed)
obs = ObservationConfig(); obs.set_all(True)
for c in [obs.left_shoulder_camera, obs.right_shoulder_camera, obs.overhead_camera,
          obs.wrist_camera, obs.front_camera]:
    c.image_size = (a.image_size, a.image_size)
    c.render_mode = RenderMode.OPENGL3
env = Environment(MoveArmThenGripper(JointVelocity(), Discrete()), obs_config=obs, headless=True)
env.launch()
results = {}
modal = None
for name in a.tasks:
    r = {'attempts': 0, 'success': 0, 'lengths': [], 'secs': [], 'fail_secs': [], 'errors': [], 'variations_used': []}
    try:
        te = env.get_task(task_file_to_task_class(name + '.py'))
        nv = te.variation_count()
        vs = [0] + list(np.random.choice(np.arange(1, nv), size=min(a.variations - 1, nv - 1), replace=False)) if nv > 1 else [0]
        r['variation_count'] = nv
        for v in vs:
            te.set_variation(int(v)); r['variations_used'].append(int(v))
            for ep in range(a.episodes):
                for att in range(a.max_attempts):
                    r['attempts'] += 1
                    t = time.time()
                    try:
                        d = te.get_demos(1, live_demos=True, max_attempts=1)[0]
                        dt = time.time() - t
                        r['success'] += 1; r['lengths'].append(len(d)); r['secs'].append(dt)
                        print(f'[demos] {name} v{v} ep{ep} attempt{att}: OK {len(d)} steps {dt:.1f}s', flush=True)
                        if modal is None:
                            o = d[0]
                            modal = {k: (list(np.asarray(getattr(o, k)).shape) if getattr(o, k) is not None else None)
                                     for k in vars(o) if k not in ('misc',)}
                            modal['misc_keys'] = sorted(o.misc.keys())
                        if ep == 0 and v == vs[0]:
                            o = d[len(d) // 2]
                            os.makedirs(os.path.join(a.out, 'samples'), exist_ok=True)
                            row = np.concatenate([o.left_shoulder_rgb, o.right_shoulder_rgb, o.overhead_rgb, o.wrist_rgb, o.front_rgb], 1)
                            dep = np.concatenate([o.left_shoulder_depth, o.right_shoulder_depth, o.overhead_depth, o.wrist_depth, o.front_depth], 1)
                            dep = (255 * (dep - dep.min()) / (np.ptp(dep) + 1e-9)).astype(np.uint8)
                            Image.fromarray(np.concatenate([row, np.repeat(dep[..., None], 3, 2)], 0)).save(
                                os.path.join(a.out, 'samples', f'{name}.png'))
                        break
                    except Exception as e:
                        dt = time.time() - t
                        r['fail_secs'].append(dt); r['errors'].append(str(e)[:120])
                        print(f'[demos] {name} v{v} ep{ep} attempt{att}: FAIL {dt:.1f}s {str(e)[:100]}', flush=True)
    except Exception as e:
        r['errors'].append('task load: ' + repr(e)[:200])
        print(f'[demos] {name}: TASK ERROR {e!r}', flush=True)
    r['success_rate'] = r['success'] / r['attempts'] if r['attempts'] else 0.0
    results[name] = r
    print(f'[demos] TASK {name}: variations={r.get("variation_count")} used={r["variations_used"]} '
          f'demos={r["success"]}/{r["attempts"]} attempts (rate {r["success_rate"]:.2f}) '
          f'mean_len={np.mean(r["lengths"]) if r["lengths"] else 0:.0f} '
          f'mean_time={np.mean(r["secs"]) if r["secs"] else 0:.1f}s', flush=True)
env.shutdown()
json.dump({'results': results, 'modalities_first_obs': modal, 'image_size': a.image_size}, open(os.path.join(a.out, 'demo_results.json'), 'w'), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
print('[demos] observation fields (shape):')
for k, v in (modal or {}).items():
    print(f'[demos]   {k}: {v}')
