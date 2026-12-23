#!/usr/bin/env python3

import argparse
import sys
from multiprocessing import Pool
from shutil import rmtree
from time import sleep, time

import common
from arguments import Arguments
from assembly import Assembly
from instance import Instance
from selector import Selector


class CCSCA:
    """Coordinate one CCSCA run from input generation through graph output."""

    def __init__(self, arguments):
        """Create run-scoped workers, assembly metadata, and cache storages."""
        self.arguments = arguments
        # Each instance is a full gem5 invocation, so the pool bounds simulator
        # concurrency rather than CPU-only post-processing work.
        self.pool = Pool(processes=self.arguments.THREADS)
        self.results = []
        self.instances = []
        self.activeThreads = 0
        self.completedThreads = 0
        self.selector = Selector(arguments)
        self.assembly = Assembly(arguments)
        self.storages = {}
        # Storage imports networkx lazily so CLI help and validation work before
        # optional runtime dependencies are installed.
        from storage import Storage

        for cacheLevel in common.TARGET_CACHE_FILES.keys():
            self.storages[cacheLevel] = Storage(self.arguments)

    def __cleanUp(self):
        """Write final run artifacts and optionally remove raw gem5 logs."""
        # Persist aggregate artifacts only after all workers have reported back;
        # per-instance traces may be kept for reproducibility/debugging.
        for k, v in self.storages.items():
            v.save(k)
        self.selector.save()
        self.assembly.save()
        self.arguments.save()

        if self.arguments.CLEANUP_LOGS:
            rmtree(common.LOG_PATH(self.arguments.UUID))

    def run(self):
        """Execute gem5 instances until the configured duration is reached."""
        try:
            while self.completedThreads != self.arguments.DURATION:
                # Fill open worker slots with fresh concrete inputs/keys.
                while (
                    self.activeThreads < self.arguments.THREADS
                    and self.completedThreads + self.activeThreads
                    < self.arguments.DURATION
                ):
                    index, stdin = self.selector.select()
                    instance = Instance(self.arguments, self.assembly, stdin, index)
                    self.instances.append(instance)
                    self.results.append(self.pool.apply_async(instance.run))
                    self.activeThreads += 1

                for result in list(self.results):
                    if result.ready():
                        # Worker returns are folded into cache-level graphs in
                        # the parent process to avoid cross-process graph writes.
                        index, hashListDict = result.get()
                        self.results.remove(result)
                        for k, v in hashListDict.items():
                            self.storages[k].store(index, v)
                        self.activeThreads -= 1
                        self.completedThreads += 1

                        for instance in list(self.instances):
                            if instance.index == index:
                                if self.arguments.CLEANUP_LOGS:
                                    instance.delete()
                                self.instances.remove(instance)

                sleep(0.01)
        finally:
            self.pool.close()
            self.pool.join()

        self.__cleanUp()


def run(argv=None):
    """Run a single generic-binary or OpenSSL target analysis."""
    startTime = time()
    arguments = Arguments(argv)
    ccsca = CCSCA(arguments)
    ccsca.run()
    endTime = time()
    print(f"elapsed_seconds={endTime - startTime:.3f}")


def _print_root_help():
    """Print the top-level subcommand overview."""
    parser = argparse.ArgumentParser(
        prog="ccsca",
        description="Concrete Cache Side-Channel Analyzer",
    )
    subparsers = parser.add_subparsers(dest="command", metavar="command")
    subparsers.add_parser("run", help="run one generic binary or OpenSSL analysis")
    subparsers.add_parser("matrix", help="run the built-in OpenSSL matrix")
    subparsers.add_parser("post", help="generate reports from completed runs")
    subparsers.add_parser(
        "translate-blocks",
        help="translate basic block IDs to instruction addresses",
    )
    parser.print_help()


def main(argv=None):
    """Dispatch the unified ccsca CLI to the requested subcommand."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("-h", "--help"):
        _print_root_help()
        return

    command = argv[0]
    command_argv = argv[1:]
    if command == "run":
        return run(command_argv)
    if command == "matrix":
        from matrix import main as matrix_main

        return matrix_main(command_argv)
    if command == "post":
        from post import main as post_main

        return post_main(command_argv)
    if command in ("translate", "translate-blocks"):
        from assemblyTranslate import main as translate_main

        return translate_main(command_argv)

    # Backward-compatible alias for the previous one-shot run CLI:
    # python3 ccsca.py --binary ... or python3 ccsca.py --openssl-index ...
    return run(argv)


if __name__ == "__main__":
    main()
