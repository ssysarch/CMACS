# Output Format

Each run is written under `data/<run-id>/` by default.

- `arguments.json`: run metadata, CLI-derived configuration, and target details.
- `assembly`: raw `objdump -d` output for the analyzed binary.
- `basic_blocks.txt`: basic block ID followed by decimal instruction addresses.
- `stdins.txt`: generated inputs or OpenSSL keys used for each instance.
- `stdout/<index>` and `stderr/<index>`: captured gem5 target output.
- `logs/<index>/`: raw gem5 instance directory, preserved unless
  `--cleanup-logs` is used.
- `l1i`, `l1d`, `l2`: GEXF graphs for each cache level.
- `l1i_path.txt`, `l1d_path.txt`, `l2_path.txt`: discovered path manifests.

`ccsca post` writes:

- `<run-id>-summary.json`: machine-readable path and cache divergences.
- `<run-id>-cache-divergences.csv`: flat cache divergence table.
