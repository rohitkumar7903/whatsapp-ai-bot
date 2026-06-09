"""
scripts/ingest_faqs.py
Run this once (and after any FAQ update) to upload FAQs to Pinecone.

Usage:
    python scripts/ingest_faqs.py
    python scripts/ingest_faqs.py --file data/faqs.json
    python scripts/ingest_faqs.py --query "how do I return a product"
"""

import argparse
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from dotenv import load_dotenv
load_dotenv()

import logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

from bot.rag import ingest_faqs, query_faqs


def main():
    parser = argparse.ArgumentParser(description="Pinecone FAQ ingestion tool")
    parser.add_argument("--file", default="data/faqs.json", help="Path to FAQs JSON file")
    parser.add_argument("--query", help="Test a retrieval query after ingestion")
    parser.add_argument("--top-k", type=int, default=3, help="Number of results for test query")
    args = parser.parse_args()

    print(f"\n📂  Loading FAQs from: {args.file}")
    ingest_faqs(args.file)
    print("✅  FAQs ingested successfully!\n")

    if args.query:
        print(f"🔍  Testing retrieval for: '{args.query}'")
        results = query_faqs(args.query, top_k=args.top_k)
        for i, r in enumerate(results, 1):
            print(f"\n  Result {i} (score: {r['score']})")
            print(f"  Q: {r['question']}")
            print(f"  A: {r['answer']}")


if __name__ == "__main__":
    main()
