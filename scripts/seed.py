"""Seed the Chroma knowledge base from markdown review guides."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.services.rag import _get_collection


def main() -> None:
    collection = _get_collection()
    print(f"Knowledge base ready with {collection.count()} chunks.")


if __name__ == "__main__":
    main()
