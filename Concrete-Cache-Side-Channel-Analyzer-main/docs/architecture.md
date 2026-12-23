# Architecture

CCSCA runs a target program under the bundled gem5 configuration, consumes cache
trace CSV files produced by gem5, and aggregates access hashes by basic block.

The pipeline is:

1. `Arguments` validates CLI settings and creates a run directory.
2. `Assembly` disassembles the target binary with `objdump`, maps instruction
   addresses to basic block IDs, and records jump instruction addresses.
3. `Selector` generates one input or key per instance.
4. `Extractor` runs gem5 for each instance and writes stdout/stderr.
5. `Analyzer` reads gem5 cache traces and emits per-cache access hash paths.
6. `Storage` writes GEXF graphs and path manifests.
7. `post.py` creates JSON and CSV divergence reports from completed runs.
8. `matrix.py` orchestrates the OpenSSL algorithm matrix, groups run folders,
   generates reports, and optionally archives/deletes raw run directories.

Run directories are intentionally self-contained except for the target binary
when `--keep-binary-copy` is not used.
