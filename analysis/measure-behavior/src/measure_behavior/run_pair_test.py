import json
import os
import resource
import signal
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from measure_behavior.run_pair import DRIVERS, MEMORY_LIMIT_GIB, TIMEOUT_SECONDS, run_pair

IMPLEMENTATION = Path("/impl")


@pytest.fixture
def popen():
    with patch("measure_behavior.run_pair.subprocess.Popen", autospec=True) as m:
        yield m


@pytest.fixture
def killpg():
    with patch("measure_behavior.run_pair.os.killpg", autospec=True) as m:
        yield m


def answer(popen, returncode=0, stdout="", stderr=""):
    process = popen.return_value
    process.pid = 42
    process.returncode = returncode
    process.communicate.return_value = (stdout, stderr)
    return process


def accepted(popen):
    return answer(popen, stdout=json.dumps({"outcome": "accept", "error": None}))


def describe_run_pair():
    def it_returns_the_drivers_outcome(popen):
        answer(popen, stdout=json.dumps({"outcome": "reject", "error": "InputParseError: x"}))
        assert run_pair("python", IMPLEMENTATION, "g", "i") == {"outcome": "reject", "error": "InputParseError: x"}

    def it_sends_the_pair_on_stdin_with_the_per_pair_timeout(popen):
        process = accepted(popen)
        run_pair("python", IMPLEMENTATION, 'root ::= "a"', "a")
        assert json.loads(process.communicate.call_args.args[0]) == {"grammar": 'root ::= "a"', "input": "a"}
        assert process.communicate.call_args.kwargs["timeout"] == TIMEOUT_SECONDS

    def it_hands_the_implementation_to_the_python_driver_without_writing_bytecode(popen):
        accepted(popen)
        run_pair("python", IMPLEMENTATION, "g", "i")
        assert popen.call_args.args[0] == [sys.executable, "-B", str(DRIVERS / "driver.py"), str(IMPLEMENTATION)]

    def it_runs_the_python_driver_in_the_inherited_environment(popen):
        accepted(popen)
        run_pair("python", IMPLEMENTATION, "g", "i")
        assert "env" not in popen.call_args.kwargs

    def it_caps_the_python_drivers_address_space(popen):
        accepted(popen)
        run_pair("python", IMPLEMENTATION, "g", "i")
        with patch("measure_behavior.run_pair.resource.setrlimit", autospec=True) as setrlimit:
            popen.call_args.kwargs["preexec_fn"]()
        limit = MEMORY_LIMIT_GIB * 2**30
        setrlimit.assert_called_once_with(resource.RLIMIT_AS, (limit, limit))

    def it_caps_the_node_heap_keeping_existing_node_options(popen, monkeypatch):
        monkeypatch.setenv("NODE_OPTIONS", "--enable-source-maps")
        accepted(popen)
        run_pair("typescript", IMPLEMENTATION, "g", "i")
        env = popen.call_args.kwargs["env"]
        assert env["NODE_OPTIONS"] == f"--enable-source-maps --max-old-space-size={MEMORY_LIMIT_GIB * 1024}"
        assert env["PATH"] == os.environ["PATH"]

    def it_hands_the_typescript_entry_to_the_driver(popen):
        accepted(popen)
        run_pair("typescript", IMPLEMENTATION, "g", "i")
        assert popen.call_args.args[0][-1] == str(IMPLEMENTATION / "src" / "index.ts")

    def it_runs_the_driver_in_its_own_session(popen):
        accepted(popen)
        run_pair("typescript", IMPLEMENTATION, "g", "i")
        assert popen.call_args.kwargs["start_new_session"] is True

    def it_kills_the_whole_session_and_calls_a_timeout_a_crash(popen, killpg):
        process = answer(popen)
        process.communicate.side_effect = [subprocess.TimeoutExpired(cmd=[], timeout=TIMEOUT_SECONDS), ("", "")]
        assert run_pair("python", IMPLEMENTATION, "g", "i") == {
            "outcome": "crash",
            "error": f"timed out after {TIMEOUT_SECONDS}s",
        }
        killpg.assert_called_once_with(42, signal.SIGKILL)

    def it_calls_a_non_zero_exit_a_crash_with_the_stderr(popen):
        answer(popen, returncode=1, stderr="Traceback\nModuleNotFoundError: gbnf\n")
        assert run_pair("python", IMPLEMENTATION, "g", "i") == {
            "outcome": "crash",
            "error": "Traceback\nModuleNotFoundError: gbnf",
        }

    @pytest.mark.parametrize("stderr", ["Traceback\nMemoryError\n", "FATAL ERROR: Reached heap limit Allocation failed - JavaScript heap out of memory\n"])
    def it_calls_an_out_of_memory_exit_a_crash_at_the_memory_limit(popen, stderr):
        answer(popen, returncode=134, stderr=stderr)
        assert run_pair("python", IMPLEMENTATION, "g", "i") == {
            "outcome": "crash",
            "error": f"exceeded {MEMORY_LIMIT_GIB} GiB memory limit",
        }

    def it_calls_an_exit_without_an_outcome_a_crash(popen):
        answer(popen)
        assert run_pair("python", IMPLEMENTATION, "g", "i")["outcome"] == "crash"
