#!/usr/bin/env python3

import argparse
import csv
import itertools
import json
from ast import literal_eval
from collections import defaultdict
from pathlib import Path


class Analysis:
    """Load one completed run and summarize path/cache divergences."""

    def __init__(self, run_dir):
        """Read graph and path artifacts from a run directory."""
        self.run_dir = Path(run_dir)
        self.cacheLevels = defaultdict(dict)
        self._load()

    def _load(self):
        """Load all cache-level graph and path files for a run."""
        # Reports consume the saved artifacts only; no gem5 or target binary is
        # needed once a run directory has been produced.
        import networkx as nx

        for file_path in self.run_dir.iterdir():
            if not file_path.name.startswith("l"):
                continue

            cache_level = file_path.name
            if file_path.name.endswith("_path.txt"):
                # Path manifests describe discovered control-flow sequences.
                cache_level = file_path.name.removesuffix("_path.txt")
                self.cacheLevels[cache_level]["path"] = self._load_paths(file_path)
            else:
                self.cacheLevels[cache_level]["data"] = {
                    "graph": nx.read_gexf(file_path)
                }

        for cache_level in self.cacheLevels:
            graph = self.cacheLevels[cache_level]["data"]["graph"]
            divergences = defaultdict(list)
            # A cache divergence is a path position where multiple access hashes
            # were observed for the same basic block.
            for basic_block_index in graph.nodes():
                node = graph.nodes[basic_block_index]
                for path_index in node:
                    if path_index == "label":
                        continue
                    path_node_data = literal_eval(node[path_index])
                    for counter in path_node_data:
                        if len(path_node_data[counter]) > 1:
                            divergences[path_index].append(
                                (counter, basic_block_index, len(path_node_data[counter]))
                            )
            for path_index in divergences:
                divergences[path_index].sort()
            self.cacheLevels[cache_level]["data"]["divergences"] = divergences

    def _load_paths(self, file_path):
        """Load a cache path manifest and compute path divergences."""
        with open(file_path, "r") as file:
            paths = [
                literal_eval(path.rstrip("\n"))[1]
                for path in file.readlines()
                if len(path) > 1
            ]

        path_divergences = []
        # Compare discovered paths column-wise to find the first positions where
        # control flow differs across concrete executions.
        for index, basic_blocks in enumerate(itertools.zip_longest(*paths)):
            if not all(basic_block == basic_blocks[0] for basic_block in basic_blocks):
                path_divergences.append((index, basic_blocks))

        return {
            "paths": len(paths),
            "basicBlockCount": [len(path) for path in paths],
            "divergences": path_divergences,
        }

    def to_dict(self):
        """Return a JSON-serializable report summary."""
        summary = {}
        for cache_level, cache_data in self.cacheLevels.items():
            summary[cache_level] = {
                "paths_discovered": cache_data["path"]["paths"],
                "basic_block_counts": cache_data["path"]["basicBlockCount"],
                "path_divergences": [
                    {"offset": offset, "basic_blocks": list(basic_blocks)}
                    for offset, basic_blocks in cache_data["path"]["divergences"]
                ],
                "cache_divergences": {
                    path_index: [
                        {
                            "offset": offset,
                            "basic_block": basic_block,
                            "distinct_hashes": distinct_hashes,
                        }
                        for offset, basic_block, distinct_hashes in divergences
                    ]
                    for path_index, divergences in cache_data["data"][
                        "divergences"
                    ].items()
                },
            }
        return summary

    def write_reports(self, output_dir):
        """Write JSON summary and flat cache-divergence CSV files."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        summary = self.to_dict()

        json_path = output_dir / f"{self.run_dir.name}-summary.json"
        with open(json_path, "w") as file:
            json.dump(summary, file, indent=2)
            file.write("\n")

        csv_path = output_dir / f"{self.run_dir.name}-cache-divergences.csv"
        with open(csv_path, "w", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=[
                    "cache_level",
                    "path_index",
                    "offset",
                    "basic_block",
                    "distinct_hashes",
                ],
            )
            writer.writeheader()
            for cache_level, cache_data in summary.items():
                for path_index, divergences in cache_data[
                    "cache_divergences"
                ].items():
                    for divergence in divergences:
                        writer.writerow(
                            {
                                "cache_level": cache_level,
                                "path_index": path_index,
                                **divergence,
                            }
                        )

        return json_path, csv_path


def iter_run_dirs(path):
    """Yield run directories from a run path or grouped result directory."""
    path = Path(path)
    if (path / "arguments.json").exists():
        yield path
        return

    for child in sorted(path.iterdir()):
        if child.is_dir() and (child / "arguments.json").exists():
            yield child


def main(argv=None):
    """CLI entry point for report generation."""
    parser = argparse.ArgumentParser(
        prog="ccsca post",
        description="Create CCSCA divergence reports",
    )
    parser.add_argument("path", help="Run directory or directory containing run directories")
    parser.add_argument("-o", "--output-dir", default=None)
    args = parser.parse_args(argv)

    base = Path(args.path)
    output_dir = Path(args.output_dir) if args.output_dir else base
    for run_dir in iter_run_dirs(base):
        analysis = Analysis(run_dir)
        json_path, csv_path = analysis.write_reports(output_dir)
        print(f"wrote {json_path}")
        print(f"wrote {csv_path}")


if __name__ == "__main__":
    main()
