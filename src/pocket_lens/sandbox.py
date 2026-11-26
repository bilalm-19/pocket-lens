"""Run untrusted generated code in a throwaway directory.

Isolation here is "lite": temp cwd, minimal environment, resource limits, a process-group kill on timeout, and no
network when `unshare -rn` works. It is NOT a security boundary against a determined attacker; it protects the
machine from ordinary model mistakes (infinite loops, rm -rf of cwd, huge files, accidental network calls).
"""
from __future__ import annotations

import gzip
import os
import pathlib
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field

MAX_OUT = 64 * 1024
MAX_COLLECT = 100 * 1024
MEM_LIMIT = 4 * 2**30
FILE_LIMIT = 50 * 2**20

_UNSHARE: bool | None = None


def network_isolation_available() -> bool:
    global _UNSHARE
    if _UNSHARE is None:
        try:
            r = subprocess.run(["unshare", "-rn", "true"], capture_output=True, timeout=5)
            _UNSHARE = r.returncode == 0
        except Exception:
            _UNSHARE = False
    return _UNSHARE


@dataclass
class ExecResult:
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool
    duration: float
    files: dict[str, str | None] = field(default_factory=dict)
    gz_files: dict[str, str | None] = field(default_factory=dict)  # gunzipped text of requested .gz files
    still_present: list[str] = field(default_factory=list)  # requested `absent` paths that exist after the run


def _safe_rel(name: str) -> pathlib.PurePosixPath:
    p = pathlib.PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"unsafe path in task files: {name!r}")
    return p


def _limits(cpu_seconds: int):
    def apply():
        resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        resource.setrlimit(resource.RLIMIT_AS, (MEM_LIMIT, MEM_LIMIT))
        resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_LIMIT, FILE_LIMIT))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    return apply


def run(
    cmd: list[str],
    files: dict[str, str] | None = None,
    timeout: float = 10.0,
    collect: list[str] | None = None,
    collect_gz: list[str] | None = None,
    absent: list[str] | None = None,
) -> ExecResult:
    """Run `cmd` inside a fresh temp dir containing `files`.

    Returns output plus: `collect`ed text files, `collect_gz` (gunzipped text of .gz files, None if missing or not
    valid gzip) and `still_present` (those of `absent` that exist after the run).
    """
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="pl_sandbox_"))
    try:
        for name, content in (files or {}).items():
            target = tmp / _safe_rel(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        env = {
            "PATH": "/usr/local/bin:/usr/bin:/bin",
            "HOME": str(tmp),
            "TMPDIR": str(tmp),
            "LANG": "C.UTF-8",
            "MPLBACKEND": "Agg",
            "MPLCONFIGDIR": str(tmp / ".mpl"),
            "OMP_NUM_THREADS": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "MKL_NUM_THREADS": "1",
            "PYTHONHASHSEED": "0",
            "NO_COLOR": "1",
        }
        full = (["unshare", "-rn"] if network_isolation_available() else []) + cmd
        t0 = time.perf_counter()
        proc = subprocess.Popen(
            full,
            cwd=tmp,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            start_new_session=True,
            preexec_fn=_limits(int(timeout) + 2),
        )
        timed_out = False
        try:
            out, err = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            out, err = proc.communicate()
        duration = time.perf_counter() - t0
        try:
            os.killpg(proc.pid, signal.SIGKILL)  # reap stragglers (background jobs)
        except (ProcessLookupError, PermissionError):
            pass
        collected: dict[str, str | None] = {}
        for name in collect or []:
            try:
                f = tmp / _safe_rel(name)
                collected[name] = f.read_text(errors="replace")[:MAX_COLLECT] if f.is_file() else None
            except Exception:
                collected[name] = None
        gz: dict[str, str | None] = {}
        for name in collect_gz or []:
            try:
                f = tmp / _safe_rel(name)
                gz[name] = (
                    gzip.decompress(f.read_bytes()).decode(errors="replace")[:MAX_COLLECT] if f.is_file() else None
                )
            except Exception:
                gz[name] = None
        present = []
        for name in absent or []:
            try:
                if (tmp / _safe_rel(name)).exists():
                    present.append(name)
            except Exception:
                pass
        return ExecResult(
            returncode=proc.returncode,
            stdout=out.decode(errors="replace")[:MAX_OUT],
            stderr=err.decode(errors="replace")[:MAX_OUT],
            timed_out=timed_out,
            duration=duration,
            files=collected,
            gz_files=gz,
            still_present=present,
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_python(code: str, files: dict[str, str] | None = None, timeout: float = 10.0) -> ExecResult:
    all_files = dict(files or {})
    all_files["main.py"] = code
    return run([sys.executable, "-I", "main.py"], all_files, timeout)


def run_bash(
    script: str,
    files: dict[str, str] | None = None,
    timeout: float = 10.0,
    collect=None,
    collect_gz=None,
    absent=None,
) -> ExecResult:
    all_files = dict(files or {})
    all_files["solution.sh"] = script
    return run(["bash", "--noprofile", "--norc", "solution.sh"], all_files, timeout, collect, collect_gz, absent)
