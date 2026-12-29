"""Reproduce the marked heading behavior that blocked interventions-v2.0."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import tempfile

from radar_v2 import engine
from radar_v2.files import HERE, canonical, decode, inputs, read, require, write

PROBE = r"""
import json, sys, subprocess
from pathlib import Path
sys.path.insert(0, "/runtime")
from worker import unpack
node, *releases = json.load(sys.stdin)
root = Path('/work')
unpack(node, root, node=True)
js = '''
const [library, mode] = process.argv.slice(1);
const lib = require(library);
const manifest = require(library + '/package.json');
const html = mode === 'default' ? lib.parse('# North') :
    lib.parse('# North', {headerIds: mode === 'enabled'});
process.stdout.write(JSON.stringify({version:manifest.version,mode,html}));
'''
out=[]
for i, filename in enumerate(releases):
    slot = root / str(i)
    unpack(filename, slot)
    for mode in ('default','enabled','disabled'):
        p = subprocess.run([root / 'bin/node','-e',js,slot,mode],
                           stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=45)
        row = json.loads(p.stdout)
        row['warning'] = p.stderr.decode().strip()
        out.append(row)
print(json.dumps(out))
"""


def run(cache):
    data = inputs(cache)
    family = data["families"]["J03"]
    names = [data["node"], *family["versions"]]
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        stage = {"runtime": [HERE / "worker.py"], "inputs": [cache / n for n in names]}
        for key, sources in stage.items():
            dest = base / key
            dest.mkdir()
            dest.chmod(0o755)
            for path in sources:
                target = dest / path.name
                shutil.copyfile(path, target)
                target.chmod(0o444)
        with engine.isolated(
            family["image"],
            ["python", "-I", "-B", "-c", PROBE],
            {"/" + name: base / name for name in stage},
            slot=0,
        ) as (n, identity):
            result = decode(engine.execute(n, canonical(names), timeout=450))
    return dict(observed=result, image=family["image"], image_id=identity, files=names)


def verify(record):
    rows = record["observed"]
    require(len(rows) == 6, "incomplete marked comparison")
    for row, key in zip(
        rows,
        [
            (v, m)
            for v in ("7.0.5", "8.0.1")
            for m in ("default", "enabled", "disabled")
        ],
        strict=True,
    ):
        require((row["version"], row["mode"]) == key, "wrong call or release")
        anchor = ' id="north"' if key == ("7.0.5", "enabled") else ""
        require(row["html"] == f"<h1{anchor}>North</h1>\n", "heading output")
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("out", type=Path)
    options = parser.parse_args()
    record = run(options.inputs)
    if not options.out.exists():
        write(options.out, record)
    require(
        canonical(record) == canonical(read(options.out)), "heading comparison differs"
    )
    for row in verify(record):
        print(row["version"], row["mode"], repr(row["html"]))
