#!/usr/bin/env python3

import argparse
import subprocess
import sys
from pathlib import Path


def main():
    p = argparse.ArgumentParser(
        description="Batch-build Bookworm fingerprints from text files"
    )
    p.add_argument("source", help="Directory containing .txt files")
    p.add_argument(
        "--output",
        default="fingerprints/corpus30",
        help="Fingerprint output directory"
    )
    p.add_argument(
        "--limit",
        type=int,
        default=30,
        help="Maximum number of texts to process"
    )
    args = p.parse_args()

    source = Path(args.source)
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)

    files = sorted(source.glob("*.txt"))[:args.limit]

    if not files:
        raise SystemExit(f"No .txt files found in {source}")

    print()
    print("📚 BOOKWORM BATCH")
    print("=" * 64)
    print(f"Source: {source}")
    print(f"Output: {output}")
    print(f"Texts:  {len(files)}")
    print()

    success = 0
    failed = []

    for i, text in enumerate(files, 1):
        name = text.stem
        outfile = output / f"{name}.json"

        print(f"[{i:02}/{len(files):02}] {name}")

        cmd = [
            sys.executable,
            "bookworm_py/fingerprint.py",
            str(text),
            "--name",
            name,
            "--output",
            str(outfile),
        ]

        try:
            subprocess.run(
                cmd,
                check=True,
                stdout=subprocess.DEVNULL
            )
            success += 1
            print("      ✓ fingerprinted")
        except subprocess.CalledProcessError:
            failed.append(str(text))
            print("      ✗ FAILED")

    print()
    print("=" * 64)
    print(f"Successful: {success}")
    print(f"Failed:     {len(failed)}")

    if failed:
        print("\nFailed files:")
        for f in failed:
            print(f"  {f}")

    print()
    print("Next:")
    print(
        f"  python3 bookworm_py/corpus.py {output}"
    )


if __name__ == "__main__":
    main()
