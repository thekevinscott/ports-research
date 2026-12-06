import json
import os
import resource
import signal
import subprocess
import sys
from pathlib import Path

DRIVERS = Path(__file__).resolve().parents[2] / "drivers"
TIMEOUT_SECONDS = 10
MEMORY_LIMIT_GIB = 4
OUT_OF_MEMORY = ("MemoryError", "JavaScript heap out of memory")
TSX = "tsx@4.19.2"


def run_pair(language: str, implementation: Path, grammar: str, text: str) -> dict:
    if language == "python":
        command = [sys.executable, "-B", str(DRIVERS / "driver.py"), str(implementation)]
        limit = MEMORY_LIMIT_GIB * 2**30
        cap = {"preexec_fn": lambda: resource.setrlimit(resource.RLIMIT_AS, (limit, limit))}
    else:
        command = ["pnpm", "--silent", "dlx", TSX, str(DRIVERS / "driver.mts"), str(implementation / "src" / "index.ts")]
        # RLIMIT_AS breaks Node's startup reservations, so cap the heap instead.
        node_options = f"{os.environ.get('NODE_OPTIONS', '')} --max-old-space-size={MEMORY_LIMIT_GIB * 1024}".strip()
        cap = {"env": {**os.environ, "NODE_OPTIONS": node_options}}
    # Its own session, so a timeout kills pnpm's node child along with pnpm.
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
        **cap,
    )
    try:
        stdout, stderr = process.communicate(json.dumps({"grammar": grammar, "input": text}), timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        return {"outcome": "crash", "error": f"timed out after {TIMEOUT_SECONDS}s"}
    if process.returncode != 0 and any(marker in stderr for marker in OUT_OF_MEMORY):
        return {"outcome": "crash", "error": f"exceeded {MEMORY_LIMIT_GIB} GiB memory limit"}
    if process.returncode != 0 or not stdout.strip():
        return {"outcome": "crash", "error": stderr.strip() or f"exit {process.returncode} with no outcome"}
    return json.loads(stdout)
