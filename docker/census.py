"""Task / variation census: load every task in rlbench/tasks into the scene and
record its variation count and the description of variation 0. Also checks the
few-shot (FS*) and multi-task (MT*) task sets defined in rlbench/tasks/__init__.py."""
import json, os, sys, time, traceback
import rlbench.backend.task as task_mod
from rlbench.backend.utils import task_file_to_task_class
from rlbench.environment import Environment
from rlbench.observation_config import ObservationConfig
from rlbench.action_modes.action_mode import MoveArmThenGripper
from rlbench.action_modes.arm_action_modes import JointVelocity
from rlbench.action_modes.gripper_action_modes import Discrete
import rlbench.tasks as T

out = sys.argv[1] if len(sys.argv) > 1 else '/out/census.json'
files = sorted(f for f in os.listdir(task_mod.TASKS_PATH)
               if f.endswith('.py') and f != '__init__.py')
ttms = sorted(f[:-4] for f in os.listdir(os.path.join(os.path.dirname(task_mod.TASKS_PATH), 'task_ttms')) if f.endswith('.ttm'))
print(f'[census] task .py files: {len(files)}; task .ttm models: {len(ttms)}')
obs = ObservationConfig(); obs.set_all(False)
env = Environment(MoveArmThenGripper(JointVelocity(), Discrete()), obs_config=obs, headless=True)
env.launch()
res = {}
t0 = time.time()
for f in files:
    name = f[:-3]
    try:
        cls = task_file_to_task_class(f)
        te = env.get_task(cls)
        n = te.variation_count()
        te.set_variation(0)
        desc, _ = te.reset()
        res[name] = {'variations': n, 'description_v0': desc[0] if desc else ''}
        print(f'[census] {name:40s} variations={n:4d}  "{res[name]["description_v0"]}"', flush=True)
    except Exception as e:
        res[name] = {'error': repr(e)}
        print(f'[census] {name:40s} ERROR {e!r}', flush=True)
env.shutdown()
ok = [k for k, v in res.items() if 'variations' in v]
tot = sum(res[k]['variations'] for k in ok)
sets = {}
for s in ['FS10_V1', 'FS25_V1', 'FS50_V1', 'FS95_V1', 'MT15_V1', 'MT30_V1', 'MT55_V1', 'MT100_V1']:
    d = getattr(T, s)
    names = [c.__name__ for c in d['train']] + [c.__name__ for c in d.get('test', [])]
    sets[s] = {'train': len(d['train']), 'test': len(d.get('test', [])), 'unique': len(set(names))}
    print(f'[census] task set {s}: train={sets[s]["train"]} test={sets[s]["test"]} unique={sets[s]["unique"]}')
print(f'[census] SUMMARY tasks_loaded={len(ok)}/{len(files)} total_variations={tot} '
      f'single_variation_tasks={sum(1 for k in ok if res[k]["variations"] == 1)} '
      f'max_variations={max(res[k]["variations"] for k in ok)} time={time.time()-t0:.0f}s')
json.dump({'tasks': res, 'task_sets': sets, 'n_py': len(files), 'n_ttm': len(ttms)}, open(out, 'w'), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o))
