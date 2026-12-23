# Concrete Cache Side-Channel Analyzer

CCSCA runs executable binaries under a gem5 cache model, collects cache access
traces, and summarizes input-dependent behavior by basic block. The binary does
not have to be OpenSSL. OpenSSL `enc` is provided as a built-in target mode for
the experiment workflow brought over from the `random` branch; generic binaries
are supported with `--binary` and `--functions`.

## Requirements

- Python 3.10+
- `objdump` from binutils
- A built `ccsca-gem5` binary
- `networkx`
- OpenSSL only when using `--openssl-index`

Install Python dependencies:

```sh
python3 -m pip install -r requirements.txt
```

## gem5

By default, CCSCA looks for:

```text
ccsca-gem5/build/X86/gem5.fast
ccsca-gem5/configs/deprecated/example/se.py
```

Override those paths with:

```sh
export CCSCA_GEM5_BIN=/path/to/gem5.fast
export CCSCA_GEM5_SCRIPT=/path/to/se.py
```

or pass `--gem5-bin` and `--gem5-script`.

## Generic Binary Run

```sh
python3 ccsca.py run \
  --binary ./examples/target \
  --functions secret_lookup \
  --length 8 \
  --duration 100 \
  --threads 4
```

Use `--keep-binary-copy` to copy the target binary into the run directory.

## OpenSSL Run

```sh
python3 ccsca.py run \
  --openssl-index 0 \
  --openssl-bin /path/to/openssl \
  --length 8 \
  --duration 100 \
  --threads 4
```

`--openssl-index` selects one built-in `openssl enc` algorithm. For OpenSSL,
`--length` is the generated key length in bytes and keys are passed as hex via
`-K`.

To run all built-in OpenSSL algorithms, group the run folders, write reports,
and archive the grouped output:

```sh
python3 ccsca.py matrix my-cache-config \
  --openssl-bin /path/to/openssl \
  --duration 100
```

After installation, use the same subcommand through the `ccsca` console script:

```sh
ccsca matrix my-cache-config --openssl-bin /path/to/openssl --duration 100
```

By default this writes runs under `data/my-cache-config/`, writes reports under
`data/my-cache-config/reports/`, and creates `data/my-cache-config.tar.xz`.
Pass `--archive none` to skip compression. Pass `--delete-raw` only when you
want to remove the raw run directories after reports and the archive are written.

## Outputs

Runs are written to `data/<run-id>/` by default. Important files include:

- `arguments.json`: run metadata
- `assembly`: `objdump -d` output
- `basic_blocks.txt`: basic block to address mapping
- `stdins.txt`: generated inputs or keys
- `stdout/` and `stderr/`: captured per-instance process output
- `logs/`: raw gem5 instance directories
- `l1i`, `l1d`, `l2`: GEXF graphs
- `*_path.txt`: path manifests

Use `--cleanup-logs` to remove raw gem5 instance directories after analysis.

## Reports

Generate JSON and CSV divergence reports:

```sh
python3 ccsca.py post data/<run-id>
```

or, after installation:

```sh
ccsca post data/<run-id>
```

See `docs/output-format.md` for output details.

## Development

Install development tools:

```sh
python3 -m pip install -e ".[dev]"
```

Run static checks:

```sh
ruff check .
```

Most logic can be tested without gem5 by using small fixture traces. Full
integration runs require a built gem5 and an executable target binary.
