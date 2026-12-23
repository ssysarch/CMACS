#!/usr/bin/env python3

import argparse
import shutil
from pathlib import Path

import common
from ccsca import run as run_ccsca
from post import Analysis, iter_run_dirs


def _optional_arg(argv, flag, value):
    """Append an optional CLI flag/value pair when a value is present."""
    if value is not None:
        argv.extend([flag, str(value)])


def _run_openssl_index(args, index, output_dir):
    """Run one OpenSSL matrix index into a staging directory."""
    # Matrix runs intentionally call the same single-run implementation used by
    # the CLI, so OpenSSL-specific behavior stays in one execution path.
    algorithm_name = common.GET_TEST_PLAIN(index).lstrip("-")
    run_id = f"{algorithm_name}-{index}-raw"
    argv = [
        "--openssl-index",
        str(index),
        "--run-id",
        run_id,
        "--output-dir",
        str(output_dir),
        "--threads",
        str(args.threads),
        "--duration",
        str(args.duration),
        "--length",
        str(args.length),
    ]
    if args.cleanup_logs:
        argv.append("--cleanup-logs")
    _optional_arg(argv, "--seed", args.seed)
    _optional_arg(argv, "--gem5-bin", args.gem5_bin)
    _optional_arg(argv, "--gem5-script", args.gem5_script)
    _optional_arg(argv, "--openssl-bin", args.openssl_bin)
    _optional_arg(argv, "--openssl-message", args.openssl_message)
    _optional_arg(argv, "--openssl-function", args.openssl_function)

    print(f"running OpenSSL algorithm {index}: {common.GET_TEST(index)}")
    run_ccsca(argv)
    return output_dir / run_id


def _write_reports(group_dir, reports_dir):
    """Generate reports for every completed run in a group directory."""
    reports_dir.mkdir(parents=True, exist_ok=True)
    for run_dir in iter_run_dirs(group_dir):
        analysis = Analysis(run_dir)
        json_path, csv_path = analysis.write_reports(reports_dir)
        print(f"wrote {json_path}")
        print(f"wrote {csv_path}")


def _archive(group_dir, archive_format):
    """Archive a grouped result directory unless archiving is disabled."""
    if archive_format == "none":
        return None

    # shutil keeps the archive implementation dependency-free and portable; xztar
    # is the default because these result directories are text-heavy.
    archive_path = shutil.make_archive(
        str(group_dir),
        archive_format,
        root_dir=group_dir.parent,
        base_dir=group_dir.name,
    )
    print(f"wrote {archive_path}")
    return archive_path


def _delete_raw_runs(group_dir):
    """Delete raw run directories from a grouped result directory."""
    for run_dir in iter_run_dirs(group_dir):
        print(f"deleting {run_dir}")
        shutil.rmtree(run_dir)


def main(argv=None):
    """Run the OpenSSL matrix, group outputs, report, and optionally archive."""
    parser = argparse.ArgumentParser(
        prog="ccsca matrix",
        description="Run the built-in OpenSSL matrix and post-process results"
    )
    parser.add_argument("name", help="Name for the grouped run directory")
    parser.add_argument("--output-dir", default=str(common.DATA_PATH))
    parser.add_argument("--threads", "--thread", type=int, default=1)
    parser.add_argument("--duration", type=int, default=1000)
    parser.add_argument("--length", type=int, default=8)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--cleanup-logs", action="store_true")
    parser.add_argument("--gem5-bin", default=None)
    parser.add_argument("--gem5-script", default=None)
    parser.add_argument("--openssl-bin", default=None)
    parser.add_argument("--openssl-message", default=common.OPENSSL_MESSAGE)
    parser.add_argument("--openssl-function", default="enc_main")
    parser.add_argument("--start-index", type=int, default=0)
    parser.add_argument("--end-index", type=int, default=len(common.OPENSSL_ALGORITHMS))
    parser.add_argument(
        "--archive",
        choices=("none", "zip", "gztar", "bztar", "xztar", "tar"),
        default="xztar",
        help="Archive format passed to shutil.make_archive",
    )
    parser.add_argument(
        "--delete-raw",
        action="store_true",
        help="Delete raw run directories after reports and archive are written",
    )
    args = parser.parse_args(argv)

    if args.start_index < 0 or args.end_index > len(common.OPENSSL_ALGORITHMS):
        raise SystemExit(
            f"index range must be within 0-{len(common.OPENSSL_ALGORITHMS)}"
        )
    if args.start_index >= args.end_index:
        raise SystemExit("--start-index must be less than --end-index")

    output_dir = Path(args.output_dir)
    staging_dir = output_dir / f".{args.name}-staging"
    group_dir = output_dir / args.name
    reports_dir = group_dir / "reports"
    output_dir.mkdir(parents=True, exist_ok=True)
    staging_dir.mkdir(parents=True, exist_ok=True)
    group_dir.mkdir(parents=True, exist_ok=True)

    for index in range(args.start_index, args.end_index):
        run_dir = _run_openssl_index(args, index, staging_dir)
        destination = group_dir / run_dir.name
        if destination.exists():
            raise SystemExit(f"run destination already exists: {destination}")
        # Stage first, then move into the named group only after a run completes.
        shutil.move(str(run_dir), destination)
        print(f"moved {run_dir} -> {destination}")

    if not any(staging_dir.iterdir()):
        staging_dir.rmdir()

    _write_reports(group_dir, reports_dir)
    _archive(group_dir, args.archive)

    if args.delete_raw:
        _delete_raw_runs(group_dir)


if __name__ == "__main__":
    main()
