# OpenSSL Target

The OpenSSL integration from the `random` branch is exposed as a target mode.
Use `--openssl-index` to select one of the built-in `openssl enc` algorithms.

Required configuration:

- `--openssl-bin` or `CCSCA_OPENSSL_BIN`
- `--gem5-bin` or `CCSCA_GEM5_BIN`
- `--gem5-script` or `CCSCA_GEM5_SCRIPT`

Example:

```sh
python3 ccsca.py run \
  --openssl-index 0 \
  --openssl-bin /path/to/openssl \
  --gem5-bin ./ccsca-gem5/build/X86/gem5.fast \
  --duration 100 \
  --threads 4
```

For OpenSSL runs, `--length` is interpreted as key bytes. The selected key is
hex-encoded before being passed to `openssl enc -K`.

To run the whole built-in matrix in Python:

```sh
python3 ccsca.py matrix my-cache-config \
  --openssl-bin /path/to/openssl \
  --gem5-bin ./ccsca-gem5/build/X86/gem5.fast \
  --duration 100 \
  --archive xztar
```

This replaces the old `run.sh` workflow. It runs each algorithm, moves the raw
run directories into `data/my-cache-config/`, writes reports to
`data/my-cache-config/reports/`, and creates an archive unless `--archive none`
is passed. Raw run directories are retained unless `--delete-raw` is passed.
