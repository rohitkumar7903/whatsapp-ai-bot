"""
bot/rag.py — Pinecone vector store: ingest FAQs and retrieve answers
Run this file directly to upload your FAQs:  python -m bot.rag
"""

import os
import json
import logging
from pathlib import Path
from dotenv import load_dotenv
from pinecone import Pinecone, ServerlessSpec
from langchain_openai import OpenAIEmbeddings

load_dotenv()
logger = logging.getLogger(__name__)


def get_pinecone_index():
    """Initialize and return the Pinecone index, creating it if needed."""
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index_name = os.getenv("PINECONE_INDEX", "faqs-index")

    existing = [idx.name for idx in pc.list_indexes()]
    if index_name not in existing:
        logger.info(f"Creating Pinecone index '{index_name}'...")
        pc.create_index(
            name=index_name,
            dimension=1536,          # text-embedding-3-small output size
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
        logger.info("Index created.")

    return pc.Index(index_name)


def ingest_faqs(faqs_path: str = "data/faqs.json") -> None:
    """
    Embed FAQ questions and upsert them into Pinecone.
    Each vector stores the answer as metadata for retrieval.
    """
    faqs_file = Path(faqs_path)
    if not faqs_file.exists():
        raise FileNotFoundError(f"FAQs file not found: {faqs_path}")

    with open(faqs_file) as f:
        faqs = json.load(f)

    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    index = get_pinecone_index()

    vectors = []
    for i, faq in enumerate(faqs):
        question = faq["question"]
        answer = faq["answer"]
        category = faq.get("category", "general")

        vector = embeddings.embed_query(question)
        vectors.append(
            (
                f"faq-{i}",
                vector,
                {
                    "question": question,
                    "answer": answer,
                    "category": category,
                    "text": f"Q: {question}\nA: {answer}",  # used by LangChain retriever
                },
            )
        )

    # Upsert in batches of 100
    batch_size = 100
    for batch_start in range(0, len(vectors), batch_size):
        batch = vectors[batch_start : batch_start + batch_size]
        index.upsert(vectors=batch)
        logger.info(f"Upserted {batch_start + len(batch)}/{len(vectors)} FAQs")

    logger.info(f"✅  Ingestion complete — {len(vectors)} FAQs uploaded to Pinecone.")


def query_faqs(question: str, top_k: int = 3) -> list[dict]:
    """
    Standalone retrieval: find the top-k most relevant FAQ answers for a question.
    Returns a list of dicts with 'question', 'answer', and 'score'.
    """
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")
    index = get_pinecone_index()

    vector = embeddings.embed_query(question)
    results = index.query(vector=vector, top_k=top_k, include_metadata=True)

    return [
        {
            "question": match["metadata"]["question"],
            "answer": match["metadata"]["answer"],
            "score": round(match["score"], 4),
        }
        for match in results["matches"]
    ]


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Ingesting FAQs into Pinecone...")
    ingest_faqs("data/faqs.json")
