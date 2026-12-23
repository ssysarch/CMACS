import shlex
import subprocess
from pathlib import Path

import common


class Extractor:
    """Run one concrete input/key through gem5 and collect raw trace files."""

    def __init__(self, arguments, index, selected_input):
        """Bind a run configuration to a single instance index and input."""
        self.arguments = arguments
        self.index = index
        self.selected_input = selected_input

    def run(self):
        """Invoke gem5 and verify that expected cache traces were emitted."""
        # gem5 receives the target executable through --cmd and emits the cache
        # CSV traces in the per-instance working directory.
        cmd = [
            self.arguments.GEM5,
            self.arguments.GEM5_SCRIPT,
            self.arguments.CPU_TYPE,
            common.L1_CACHE,
            common.L2_CACHE,
            self.arguments.MEMORY_TYPE,
            f"--cmd={self.arguments.BINARY}",
        ]

        if self.arguments.TARGET == "openssl":
            # OpenSSL uses simulator stdin for the message and command-line
            # options for the generated key/material.
            options = [*self.arguments.OPTIONS, "-K", self.selected_input]
            cmd.append("--options=" + " ".join(shlex.quote(option) for option in options))

        stdin = self.arguments.STDIN_PAYLOAD
        if stdin is None:
            stdin = self.selected_input.encode()

        result = subprocess.run(
            cmd,
            input=stdin,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=common.INDEX_PATH(self.arguments.UUID, self.index),
            check=False,
        )

        Path(common.STDOUT_PATH(self.arguments.UUID), str(self.index)).write_bytes(
            result.stdout
        )
        Path(common.STDERR_PATH(self.arguments.UUID), str(self.index)).write_bytes(
            result.stderr
        )

        # Fail here while stdout/stderr are still preserved beside the run.
        if result.returncode != 0:
            raise RuntimeError(
                f"gem5 failed for instance {self.index} with exit code {result.returncode}"
            )

        for filename in common.TARGET_CACHE_FILES.values():
            # Missing traces usually mean gem5 finished but the instrumentation
            # did not run as expected.
            trace = Path(common.FILE_INDEX_PATH(self.arguments.UUID, self.index, filename))
            if not trace.exists():
                raise FileNotFoundError(f"expected gem5 trace was not created: {trace}")
