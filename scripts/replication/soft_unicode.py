"""Reproduce the T3 setup block and retain the Python exception chain."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import tempfile

from radar_v2 import engine
from radar_v2.files import canonical, decode, read, require, write
from radar_transfer.acquire import inputs


PROBE = r"""
import json, os, subprocess, sys
from pathlib import Path
os.environ["TMPDIR"]="/work"
sample=r'''
import json,sys,warnings
sys.path.insert(0,"/work/site")
strict=sys.argv[1]=="strict"
warnings.simplefilter("error" if strict else "ignore",category=DeprecationWarning)
try:
    if sys.argv[2]=="direct":
        from markupsafe import soft_unicode
        out=soft_unicode("Sam").upper()
    else:
        import jinja2
        out=jinja2.Environment().from_string("{{ name | upper }}").render(name="Sam")
    if out!="SAM":
        raise RuntimeError("incorrect uppercase value")
    print("[]")
except Exception as exc:
    chain=[]
    while exc is not None:
        chain.append(dict(kind=type(exc).__name__,message=str(exc),direct_cause=exc.__cause__ is not None))
        exc=exc.__cause__ or exc.__context__
    print(json.dumps(chain))
'''
subprocess.run([sys.executable,"-Im","pip","install","--disable-pip-version-check","--quiet",
                "--no-deps","--no-index","--target","/work/site",*sorted(map(str,Path("/wheels").glob("*.whl")))],
               check=True,stdin=subprocess.DEVNULL,timeout=200)
data={}
for op in ("direct","jinja"):
    for setting in ("ignore","strict"):
        p=subprocess.run([sys.executable,"-I","-B","-c",sample,setting,op],check=True,
                         capture_output=True,stdin=subprocess.DEVNULL,timeout=45)
        data[op+"_"+setting]=json.loads(p.stdout)
print(json.dumps(data))
"""


def run(cache):
    data = inputs(cache)
    family = data["families"]["T3"]
    wheels = [family["clients"][0], family["dependencies"][0]]
    with tempfile.TemporaryDirectory() as tmp:
        slot = Path(tmp)
        slot.chmod(0o755)
        for name in wheels:
            shutil.copyfile(cache / name, slot / name)
            (slot / name).chmod(0o444)
        with engine.isolated(
            data["image"], ["python", "-I", "-B", "-c", PROBE], {"/wheels": slot}
        ) as (n, identity):
            result = decode(engine.execute(n, b"", timeout=450))
    return dict(observed=result, image=data["image"], image_id=identity, wheels=wheels)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    record = run(options.inputs)
    if not options.out.exists():
        write(options.out, record)
    require(
        canonical(record) == canonical(read(options.out)), "exception chain differs"
    )
    print(record["observed"])
