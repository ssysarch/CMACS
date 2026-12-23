import argparse
import json
import os
import shutil
from pathlib import Path
from uuid import uuid4

import common


def _resolve_executable(value):
    """Resolve a command name or filesystem path to an executable path."""
    # Accept either a PATH-resolvable command such as "openssl" or an explicit
    # filesystem path; metadata stores the resolved executable path.
    candidate = shutil.which(value)
    if candidate:
        return candidate
    return str(Path(value).expanduser().resolve())


class Arguments:
    """Validated, run-ready configuration derived from CLI arguments."""

    def __init__(self, argv=None):
        """Parse, validate, and materialize run directories."""
        parser = argparse.ArgumentParser(
            prog="ccsca run",
            description="Concrete Cache Side-Channel Analyzer",
        )
        parser.add_argument("-t", "--threads", "--thread", type=int, default=1)
        parser.add_argument("-d", "--duration", type=int, default=1000)
        parser.add_argument("-l", "--length", type=int, default=8)
        parser.add_argument("--output-dir", default=str(common.DATA_PATH))
        parser.add_argument("--run-id", "--name", default=None)
        parser.add_argument("--seed", type=int, default=None)
        parser.add_argument("--cleanup-logs", action="store_true")
        parser.add_argument("--gem5-bin", default=os.environ.get("CCSCA_GEM5_BIN"))
        parser.add_argument("--gem5-script", default=os.environ.get("CCSCA_GEM5_SCRIPT"))
        parser.add_argument("--cpu-type", default=common.CPU_TYPE)
        parser.add_argument("--mem-type", default=common.MEMORY_TYPE)

        target = parser.add_mutually_exclusive_group(required=True)
        target.add_argument("-b", "--binary", help="Binary to analyze")
        target.add_argument(
            "-i",
            "--openssl-index",
            type=int,
            help="Run one built-in OpenSSL enc algorithm by index",
        )

        parser.add_argument(
            "-f",
            "--functions",
            nargs="+",
            help="Function names to analyze for a generic binary",
        )
        parser.add_argument("--openssl-bin", default=os.environ.get("CCSCA_OPENSSL_BIN"))
        parser.add_argument("--openssl-message", default=common.OPENSSL_MESSAGE)
        parser.add_argument(
            "--openssl-function",
            default="enc_main",
            help="OpenSSL function to analyze",
        )
        parser.add_argument(
            "--keep-binary-copy",
            action="store_true",
            help="Copy generic binaries into the run directory",
        )
        self.args = parser.parse_args(argv)

        self._validate()
        self._configure()
        self._create_directories()
        self._copy_binary_if_requested()

        print(self.UUID)

    def _validate(self):
        """Reject invalid argument combinations before creating run state."""
        if self.args.threads < 1:
            raise SystemExit("--threads must be >= 1")
        if self.args.duration < 1:
            raise SystemExit("--duration must be >= 1")
        if self.args.length < 1:
            raise SystemExit("--length must be >= 1")
        if self.args.binary and not self.args.functions:
            raise SystemExit("--functions is required with --binary")
        if self.args.openssl_index is not None:
            if not 0 <= self.args.openssl_index < len(common.OPENSSL_ALGORITHMS):
                raise SystemExit(
                    f"--openssl-index must be 0-{len(common.OPENSSL_ALGORITHMS) - 1}"
                )
            if not self.args.openssl_bin:
                raise SystemExit("--openssl-bin or CCSCA_OPENSSL_BIN is required")

    def _configure(self):
        """Normalize CLI options into attributes consumed by the runner."""
        # Mutate the shared path root before any common path helpers are used.
        common.DATA_PATH = Path(self.args.output_dir)
        self.UUID = self.args.run_id or str(uuid4())
        self.THREADS = self.args.threads
        self.INPUT_LENGTH = self.args.length
        self.DURATION = self.args.duration
        self.SEED = self.args.seed
        self.CLEANUP_LOGS = self.args.cleanup_logs
        self.GEM5 = str(Path(self.args.gem5_bin or common.DEFAULT_GEM5).expanduser())
        self.GEM5_SCRIPT = str(
            Path(self.args.gem5_script or common.DEFAULT_GEM5_SCRIPT).expanduser()
        )
        self.CPU_TYPE = self.args.cpu_type
        self.MEMORY_TYPE = self.args.mem_type
        self.KEEP_BINARY_COPY = self.args.keep_binary_copy

        if self.args.openssl_index is None:
            # Generic mode leaves stdin generation and function selection fully
            # caller-controlled.
            self.TARGET = "generic"
            self.BINARY = str(Path(self.args.binary).expanduser().resolve())
            self.FUNCTIONS = self.args.functions
            self.STDIN_MODE = "text"
            self.STDIN_PAYLOAD = None
            self.OPTIONS = None
            self.INDEX = None
        else:
            # OpenSSL mode is a convenience target built from the random-branch
            # experiment: a generated hex key is passed through openssl enc -K.
            algorithm = common.OPENSSL_ALGORITHMS[self.args.openssl_index]
            algorithm_name = algorithm[1].lstrip("-")
            if self.args.run_id is None:
                self.UUID = f"{algorithm_name}-{self.UUID}-raw"
            self.TARGET = "openssl"
            self.BINARY = _resolve_executable(self.args.openssl_bin)
            self.FUNCTIONS = [self.args.openssl_function]
            self.STDIN_MODE = "hex"
            self.STDIN_PAYLOAD = self.args.openssl_message.encode()
            self.OPTIONS = ["enc", *algorithm]
            self.INDEX = self.args.openssl_index

    def _create_directories(self):
        """Create the output directory tree for this run."""
        for directory in (
            common.DATA_PATH,
            common.UUID_PATH(self.UUID),
            common.LOG_PATH(self.UUID),
            common.STDOUT_PATH(self.UUID),
            common.STDERR_PATH(self.UUID),
        ):
            common.CREATE_FOLDER(directory)

    def _copy_binary_if_requested(self):
        """Validate external tools and optionally snapshot a generic binary."""
        if self.TARGET == "generic" and self.KEEP_BINARY_COPY:
            # Copying is optional because large system binaries are often better
            # referenced by path, while small research targets may be archived.
            if not Path(self.BINARY).is_file():
                raise SystemExit(f"binary does not exist: {self.BINARY}")
            common.COPY_FILE_TO_UUID_PATH(self.UUID, self.BINARY)
            self.BINARY = common.BINARY_PATH(self.UUID)
        elif self.TARGET == "openssl":
            if not Path(self.BINARY).is_file():
                raise SystemExit(f"OpenSSL binary does not exist: {self.BINARY}")
        elif not Path(self.BINARY).is_file():
            raise SystemExit(f"binary does not exist: {self.BINARY}")

        if not Path(self.GEM5).is_file():
            raise SystemExit(f"gem5 binary does not exist: {self.GEM5}")
        if not Path(self.GEM5_SCRIPT).is_file():
            raise SystemExit(f"gem5 script does not exist: {self.GEM5_SCRIPT}")
        if not shutil.which("objdump"):
            raise SystemExit("objdump is required but was not found on PATH")

    def save(self):
        """Persist reproducibility metadata for the completed run."""
        # The JSON metadata is intentionally enough to reproduce the command
        # shape without reverse-engineering filenames.
        metadata = {
            "uuid": self.UUID,
            "target": self.TARGET,
            "binary": self.BINARY,
            "functions": self.FUNCTIONS,
            "duration": self.DURATION,
            "threads": self.THREADS,
            "input_length": self.INPUT_LENGTH,
            "seed": self.SEED,
            "gem5": self.GEM5,
            "gem5_script": self.GEM5_SCRIPT,
            "openssl_index": self.INDEX,
            "openssl_options": self.OPTIONS,
        }
        with open(common.FILE_PATH(self.UUID, "arguments.json"), "w") as file:
            json.dump(metadata, file, indent=2)
            file.write("\n")
