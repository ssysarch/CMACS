#!/usr/bin/env python3

import argparse
from collections import defaultdict
from pathlib import Path


def load_basic_blocks(path):
    """Load basic block IDs and instruction addresses from basic_blocks.txt."""
    blocks = defaultdict(list)
    with open(path, "r") as file:
        for line in file:
            parts = line.rstrip("\n").split(",")
            if len(parts) < 2:
                continue
            block_id = int(parts[0])
            blocks[block_id].extend(int(pc) for pc in parts[1:] if pc)
    return blocks


def main(argv=None):
    """CLI entry point for translating basic-block IDs to hex addresses."""
    parser = argparse.ArgumentParser(
        prog="ccsca translate-blocks",
        description="Translate CCSCA basic block indexes to instruction addresses"
    )
    parser.add_argument("basic_blocks", help="Path to basic_blocks.txt")
    parser.add_argument("indexes", nargs="*", type=int, help="Basic block indexes")
    args = parser.parse_args(argv)

    blocks = load_basic_blocks(Path(args.basic_blocks))
    indexes = args.indexes or sorted(blocks)
    for index in indexes:
        addresses = " ".join(f"0x{address:x}" for address in sorted(blocks[index]))
        print(f"{index}: {addresses}")


if __name__ == "__main__":
    main()
