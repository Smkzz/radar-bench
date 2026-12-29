"""Extra sensitivity checks outside the benchmark. Run with verified wheelhouses."""

import json
import os
import subprocess  # nosec B404 - fixed offline Docker workflow
import sys
import tempfile
from pathlib import Path

artifacts = Path(sys.argv[1]).resolve()
recipes = json.loads(
    Path("corpus/v1.1.0/decisive-v1.2/runtime-recipes.json").read_text()
)["recipes"]
image = recipes[0]["platform"]["container_image"]
if image != recipes[3]["platform"]["container_image"]:
    raise SystemExit("unexpected runtime image mismatch")
source = Path("corpus/v1.0.1/decisive-v1.1/reproducers").resolve()
cmd = [
    "docker",
    "run",
    "--rm",
    "--pull=never",
    "--network=none",
    "--read-only",
    "--cap-drop=ALL",
    f"--user={os.getuid()}:{os.getgid()}",
    "--memory=1200m",
    "--cpus=1",
    "--tmpfs",
    "/tmp:size=900m,mode=1777",
    "--mount",
    f"type=bind,src={artifacts},dst=/w,readonly",
    "--mount",
    f"type=bind,src={source},dst=/scripts,readonly",
    image,
    "python",
    "-u",
    "-c",
]
program = r"""
from pathlib import Path
import os,json,sys,subprocess
def install(target,files):
    subprocess.run([sys.executable,'-m','pip','install','--quiet','--disable-pip-version-check','--no-compile','--no-deps','--no-cache-dir','--no-index','--target','/site/'+target,*map(str,files)],check=True)
p1=Path('/w/pandas-55137-wheelhouse')
p4=Path('/w/pandas-57124-wheelhouse')
install('common',[f for f in p1.glob('*.whl') if not f.name.startswith(('pandas-','six-'))])
for pdversion in ('1.3.4','2.1.0','2.1.4','2.2.0'):
    wheel=next(p for base in (p1,p4) for p in base.glob('pandas-'+pdversion+'-*.whl'))
    install(pdversion,[wheel])
for base in (p1,p4):
    six=next(base.glob('six-*.whl'))
    install(six.name.split('-')[1],[six])
probe='''
import pandas as pd, numpy as np, six, json
from pathlib import Path
d=dict(pandas=pd.__version__,six=six.__version__,numpy=np.__version__)
fname="/tmp/fixture.pkl"
if pd.__version__=="1.3.4": pd.DataFrame(np.ones((100,4))).to_pickle(fname)
try:
    frame=pd.read_pickle(fname)
    d["exact_round_trip"]=frame.equals(pd.DataFrame(np.ones((100,4))))
    frame.iloc[0,0]=2
    d["old_predicate_after_altering_one_value"]=bool(frame.shape==(100,4) and frame.to_numpy().all())
    d["exact_predicate_after_altering_one_value"]=frame.equals(pd.DataFrame(np.ones((100,4))))
except Exception as exc:
    d["read_error"]=type(exc).__name__+": "+str(exc)[:155]
if pd.__version__ in ("2.1.4","2.2.0"):
    ns={}
    try:
        exec(Path("/scripts/a04_update_warning.py").read_text(),ns)
        d["warning_reproducer_exit"]=0
    except SystemExit as exc:
        d["warning_reproducer_exit"]=exc.code
    d["warning_messages"]=[str(w.message) for w in ns["captured"] if w.category is FutureWarning]
print(json.dumps(d),flush=True)
'''
for version in ('1.3.4','2.1.0','2.1.4','2.2.0'):
    for six in (['1.16.0'] if version in ('1.3.4','2.1.0') else ['1.16.0','1.17.0']):
        env=dict(os.environ,PYTHONPATH='/site/'+version+':/site/common:/site/'+six,OPENBLAS_NUM_THREADS='1')
        subprocess.run([sys.executable,'-c',probe],env=env,check=True)
"""
with tempfile.TemporaryDirectory() as site:
    cmd[cmd.index(image) : cmd.index(image)] = [
        "--mount",
        f"type=bind,src={site},dst=/site",
    ]
    subprocess.run(cmd + [program], check=True, timeout=420)  # nosec B603 B607 - fixed Docker command
