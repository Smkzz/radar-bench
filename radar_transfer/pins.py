"""Check actual wheel metadata for every combination using the dev dependency packaging."""

from __future__ import annotations

import argparse
from email.parser import BytesParser
from pathlib import Path
from zipfile import ZipFile

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name

from radar_v2.files import require

from .acquire import inputs


def check_pins(folder):
    data = inputs(folder)
    env = default_environment()
    env.update(
        python_version="3.10",
        python_full_version="3.10.20",
        implementation_version="3.10.20",
        sys_platform="linux",
        platform_system="Linux",
        platform_machine="x86_64",
        os_name="posix",
        platform_python_implementation="CPython",
        implementation_name="cpython",
        extra="",
    )
    wheels = {}
    for filename, pin in data["artifacts"].items():
        with ZipFile(folder / filename) as z:
            [name] = [s for s in z.namelist() if s.endswith(".dist-info/METADATA")]
            info = BytesParser().parsebytes(z.read(name), headersonly=True)
        require(
            canonicalize_name(info["Name"]) == pin["project"]
            and info["Version"] == pin["version"],
            "wheel identity",
        )
        require(
            SpecifierSet(info.get("Requires-Python", "")).contains(
                env["python_full_version"]
            ),
            "Python version",
        )
        active = [
            r
            for r in map(Requirement, info.get_all("Requires-Dist", []))
            if not r.marker or r.marker.evaluate(env)
        ]
        require(
            set(active) == set(map(Requirement, pin["requires_dist"])),
            "effective wheel dependencies differ for " + filename,
        )
        wheels[filename] = (pin["project"], pin["version"], active)
    verified = 0
    for family in data["families"].values():
        for client in family["clients"]:
            for upstream in family["dependencies"]:
                selected = [wheels[x] for x in [client, upstream, *family["support"]]]
                versions = {p: v for p, v, _ in selected}
                require(len(selected) == len(versions), "duplicate distribution")
                for name, _, deps in selected:
                    for req in deps:
                        dist = canonicalize_name(req.name)
                        require(
                            dist in versions and req.specifier.contains(versions[dist]),
                            f"unsatisfied {name} dependency {req}",
                        )
                verified += 1
    require(verified == 32, "incomplete combinations")
    return verified


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    print(check_pins(parser.parse_args().inputs), "co-installation checks passed")
