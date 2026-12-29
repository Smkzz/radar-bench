"""One disposable Docker container per acquisition family or replay policy."""

from __future__ import annotations

from contextlib import contextmanager
import json
from pathlib import Path
import re
import secrets
import subprocess
from typing import Iterator, Sequence

from .files import Blocked, require

IMAGE = re.compile(r"[a-zA-Z0-9._:/-]+@sha256:[0-9a-f]{64}")
ENV = {
    "OPENBLAS_NUM_THREADS": "1",
    "MKL_NUM_THREADS": "1",
    "OMP_NUM_THREADS": "1",
    "NUMEXPR_NUM_THREADS": "1",
    "TZ": "UTC",
    "LC_ALL": "C.UTF-8",
    "LANG": "C.UTF-8",
    "HOME": "/work",
    "PIP_NO_INDEX": "1",
    "PYTHONDONTWRITEBYTECODE": "1",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "TOKENIZERS_PARALLELISM": "false",
}


def docker(args: Sequence[str], *, timeout: int = 60) -> str:
    p = subprocess.run(
        ["docker", *args], capture_output=True, timeout=timeout, check=False, text=True
    )
    require(p.returncode == 0, f"docker {args[0]} failed: {p.stderr[-450:]}")
    return p.stdout.strip()


def require_image(image: str, *, pull: bool = False) -> str:
    require(IMAGE.fullmatch(image), "pin the image by digest")
    if pull:
        docker(["pull", "--platform=linux/amd64", image], timeout=600)
    info = json.loads(docker(["image", "inspect", image]))[0]
    require(
        info["Os"] == "linux" and info["Architecture"] == "amd64",
        "Linux/amd64 image required",
    )
    require(
        any(s.endswith(image[image.index("@") :]) for s in info["RepoDigests"]),
        "image digest differs",
    )
    return str(info["Id"])


def verify_config(config, mounts, image_id, *, memory, cores):
    host = config["HostConfig"]
    require(config["Image"] == image_id, "wrong local image")
    require(
        config["Config"]["User"] == "65532:65532"
        and host["ReadonlyRootfs"] is True
        and not host["Privileged"],
        "container privilege policy",
    )
    require(
        host["NetworkMode"] == "none"
        and "ALL" in {x.upper().removeprefix("CAP_") for x in host["CapDrop"]},
        "isolation policy",
    )
    require(
        host["Memory"] == memory * 1024**2
        and host["NanoCpus"] == cores * 10**9
        and host["PidsLimit"] == 96,
        "container resource limits",
    )
    require("no-new-privileges" in " ".join(host["SecurityOpt"]), "privileges")
    require(
        {
            v["Destination"]: v["Source"]
            for v in config["Mounts"]
            if v["Type"] == "bind" and not v["RW"]
        }
        == {dst: str(src.resolve()) for dst, src in mounts.items()},
        "incorrect runtime bindings",
    )
    require(
        all(
            (v["Type"] == "bind" and not v["RW"]) or v["Type"] == "tmpfs"
            for v in config["Mounts"]
        ),
        "unexpected mount",
    )


@contextmanager
def isolated(
    image: str,
    command: Sequence[str],
    mounts: dict[str, Path],
    *,
    memory: int = 3072,
    cores: int = 1,
) -> Iterator[tuple[str, str]]:
    require(
        bool(command) and all(type(arg) is str for arg in command),
        "empty process command",
    )
    image_id = require_image(image)
    name = "radar-v2-" + secrets.token_hex(10)
    create = [
        "create",
        "--pull=never",
        "-i",
        "--name",
        name,
        "--platform=linux/amd64",
        "--network=none",
        "--read-only",
        "--user=65532:65532",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=96",
        f"--cpus={cores}",
        f"--memory={memory}m",
        "--workdir=/work",
        "--tmpfs=/work:rw,exec,nosuid,nodev,size=2048m,mode=1777",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=192m,mode=1777",
    ]
    for key, value in ENV.items():
        create.extend(["--env", f"{key}={value}"])
    for target, source in mounts.items():
        require(source.is_dir() and "," not in str(source), "runtime mount directory")
        create.extend(
            ["--mount", f"type=bind,src={source.resolve()},dst={target},readonly"]
        )
    create.extend(["--entrypoint", command[0], image, *command[1:]])
    try:
        docker(create)
        actual = json.loads(docker(["inspect", name]))[0]
        verify_config(actual, mounts, image_id, memory=memory, cores=cores)
        yield name, image_id
    finally:
        try:
            docker(["rm", "-f", name])
        except Blocked:
            # Creation can fail before allocating a container. Verify absence below.
            pass
        left = docker(["ps", "-aq", "--filter", "name=^/" + name + "$"])
        require(not left, "container cleanup incomplete")


def execute(name: str, data: bytes, *, timeout: int) -> bytes:
    p = subprocess.run(
        ["docker", "start", "-ai", name],
        input=data,
        capture_output=True,
        timeout=timeout,
        check=False,
    )
    require(
        p.returncode == 0,
        f"worker exited {p.returncode}: {p.stderr.decode('utf-8', 'replace')[-1300:]}",
    )
    require(
        len(p.stdout) < 1_000_000 and len(p.stderr) < 100_000, "worker output limit"
    )
    return p.stdout
