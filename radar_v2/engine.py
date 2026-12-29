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
# Docker Image IDs from Linux/amd64, independent of the manifest/index digest.
IMAGE_IDS = {
    "mirror.gcr.io/library/python@sha256:4d440b214e447deddc0a94de23a3d97d28dfafdf125a8b4bb8073381510c9ee2": "sha256:f31204aad67273a64cc5b0e64e2a613ded5d817d9094b02d37db6fd522933b16",
    "mirror.gcr.io/library/python@sha256:63669fd2563fa90b0442fa7b568e66e3667755636cda086d7bcaaa895f66fe39": "sha256:a28dc131a2de35d6475377050de1b5a71d0ee3118d7fdf3ce65be660d9feb6cf",
    "mirror.gcr.io/library/python@sha256:9662417aace5ae7b8e2609cce472b72a8958e134ba372808abe9cc1a0c0125e6": "sha256:27a284fccbb0baab3888a9baf24f6fedcbf669747513bf277213bcc83f47044f",
    "mirror.gcr.io/library/python@sha256:dd3016f846b8f88d8f6c28b43f1da899f07259121aff403091e6f89a703c3d36": "sha256:58d8fd9767c5c736b383c07f4dd78cfc13c971e4ab25384a6954d17d7124a808",
}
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


def limits(memory: int, cores: int, seconds: int) -> dict[str, int]:
    return dict(
        address_space_bytes_per_process=memory * 1024**2,
        cpu_seconds_per_process=seconds,
        initial_affinity_cpus=cores,
        processes_per_real_uid=96,
    )


# A nested Docker host can report the requested cgroup settings in its
# configuration even when the kernel only exposes a shared parent cgroup.
# Verify separate kernel limits inside the container before accepting input.
LAUNCHER = """
import os, resource as r, sys
memory, cores, seconds, slot = map(int, sys.argv[1:5])
available = sorted(os.sched_getaffinity(0))
if len(available) < cores:
    raise SystemExit("too few available CPUs")
chosen = {available[(slot + i) % len(available)] for i in range(cores)}
os.sched_setaffinity(0, chosen)
r.setrlimit(r.RLIMIT_AS, (memory, memory))
for key, ceiling in ((r.RLIMIT_NPROC, 96), (r.RLIMIT_CPU, seconds), (r.RLIMIT_AS, memory)):
    if r.getrlimit(key) != (ceiling, ceiling):
        raise SystemExit("resource limit not applied")
if os.sched_getaffinity(0) != chosen:
    raise SystemExit("CPU selection differs")
os.execvp(sys.argv[5], sys.argv[5:])
"""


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
    check_identity(image, info["Id"])
    return str(info["Id"])


def check_identity(image: str, image_id: str) -> None:
    require(
        IMAGE.fullmatch(image)
        and re.fullmatch("sha256:[0-9a-f]{64}", image_id)
        and IMAGE_IDS.get(image, image_id) == image_id,
        "image identity differs",
    )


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
    seconds: int = 3600,
    slot: int = 0,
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
        "--ulimit=nproc=96:96",
        f"--ulimit=cpu={seconds}:{seconds}",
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
    create.extend(
        [
            "--entrypoint",
            "python",
            image,
            "-I",
            "-B",
            "-c",
            LAUNCHER,
            str(memory * 1024**2),
            str(cores),
            str(seconds),
            str(slot),
            *command,
        ]
    )
    try:
        docker(create, timeout=180)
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
