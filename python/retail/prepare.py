"""Check the downloaded Kaggle files and make them load cleanly everywhere.

stores.csv ships with old Mac line endings (CR only), which SQL Server BULK INSERT cannot split into rows.
This rewrites it with LF endings and verifies every file against the checksums of the original download.

    python -m retail.prepare        (run from the python/ folder)
"""
from __future__ import annotations

import hashlib

from .data import RAW

ORIGINAL = {
    "train.csv": "65834f65a2ddccc85d8f4bf6544f73625be553f8ca5f8fdee976b9d0c900e95d",
    "features.csv": "56f4892cbfcd018afcb8703f8885bd520ef4bfdc4ee5d2f856cac6a1a3330de6",
    "test.csv": "6456967c56947d092eda3ced7078d41a90ad2b1e9d0a1621bc4af0d7e8eb1260",
    "stores.csv": "88d146882923f04c85a24e0e0260a06ec09a173f3fb976a41b77b0d6003044d3",
}
STORES_FIXED = "b5a0057f88cfbc76a75d44b03e4ebc9b589e995ff9120606bd21f711629fdebf"  # stores.csv after the line-ending fix


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalise(data: bytes) -> bytes:
    text = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return text if text.endswith(b"\n") else text + b"\n"


def main() -> None:
    for name, expected in ORIGINAL.items():
        path = RAW / name
        if not path.exists():
            raise SystemExit(f"Missing {path}. Download the competition files first (see data/README.md).")
        data = path.read_bytes()
        if name == "stores.csv":
            fixed = normalise(data)
            if sha256(fixed) != STORES_FIXED:
                raise SystemExit("stores.csv does not match the Kaggle original.")
            if fixed != data:
                path.write_bytes(fixed)
                print("stores.csv: line endings fixed")
            if fixed.count(b"\n") != 46:
                raise SystemExit("stores.csv should have a header and 45 stores.")
        elif sha256(data) != expected:
            raise SystemExit(f"{name} does not match the Kaggle original (checksum differs).")
        print(f"{name}: ok")


if __name__ == "__main__":
    main()
