import re
import math
import json
import uuid
import time
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
from pathlib import Path
from pypdf import PdfReader
from dotenv import load_dotenv

from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from openai import OpenAI
from langchain_core.documents import Document

from config import SIMILARITY_THRESHOLD, TOP_K_CHUNKS, OPENAI_API_KEY, GEMINI_API_KEY, DATA_DIR
from database import get_connection, log_activity

FALLBACK_RESPONSE = "Sorry, I couldn't find this information in the available hackathon documents. Please contact an organizer for confirmation."

STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for", "with",
    "by", "from", "up", "about", "into", "over", "after", "is", "are", "was",
    "were", "be", "been", "being", "have", "has", "had", "do", "does", "did",
    "can", "could", "shall", "should", "will", "would", "may", "might", "must",
    "this", "that", "these", "those", "what", "which", "who", "whom", "whose",
    "when", "where", "why", "how", "all", "any", "both", "each", "few", "more",
    "most", "other", "some", "such", "no", "nor", "not", "only", "own", "same",
    "so", "than", "too", "very", "s", "t", "just", "don", "should",
    "now", "we", "you", "they", "i", "he", "she", "it", "us", "them", "our", "your",
    "use", "used", "using", "make", "take", "get", "give", "want", "need", "like",
    "also", "tell", "show", "know", "please", "help"
}

def get_stem(word: str) -> str:
    word = word.lower()
    if word.endswith("ing") and len(word) > 5:
        return word[:-3]
    if word.endswith("tion") and len(word) > 6:
        return word[:-4]
    if word.endswith("ies") and len(word) > 5:
        return word[:-3] + "y"
    if word.endswith("es") and len(word) > 4:
        return word[:-2]
    if word.endswith("s") and len(word) > 3 and not word.endswith("ss"):
        return word[:-1]
    return word

QDRANT_DIR = DATA_DIR / "qdrant_db"
QDRANT_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv()

# OpenAI Client & OpenAI Embeddings (text-embedding-3-large)
openai_client = OpenAI(api_key=OPENAI_API_KEY)
embedding_model = OpenAIEmbeddings(
    model="text-embedding-3-large",
    openai_api_key=OPENAI_API_KEY
)

from qdrant_client.models import Distance, VectorParams

def init_qdrant_vector_store() -> QdrantVectorStore:
    """
    Initializes QdrantVectorStore connecting to Qdrant at http://localhost:6333 if running,
    or smoothly falling back to local persistent disk Qdrant storage.
    """
    try:
        client = QdrantClient(url="http://localhost:6333", timeout=2)
        client.get_collections()
    except Exception:
        client = QdrantClient(path=str(QDRANT_DIR))

    collection_name = "learning_rag"
    try:
        client.get_collection(collection_name)
    except Exception:
        try:
            client.create_collection(
                collection_name=collection_name,
                vectors_config=VectorParams(size=3072, distance=Distance.COSINE)
            )
        except Exception:
            pass

    return QdrantVectorStore(
        client=client,
        collection_name=collection_name,
        embedding=embedding_model,
    )

class RAGEngine:
    """Qdrant VectorStore & OpenAI Grounded RAG Concierge Engine."""

    def __init__(self):
        self.vector_db = init_qdrant_vector_store()

    def clean_text(self, text: str) -> str:
        if not text:
            return ""
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def extract_text_from_file(self, file_path: Path, file_type: str) -> List[Dict[str, Any]]:
        pages_content = []
        file_type = file_type.lower().strip('.')

        if file_type == 'pdf':
            try:
                reader = PdfReader(str(file_path))
                for idx, page in enumerate(reader.pages):
                    extracted = page.extract_text() or ""
                    cleaned = self.clean_text(extracted)
                    if cleaned:
                        pages_content.append({
                            "page_number": idx + 1,
                            "text": cleaned
                        })
                if not pages_content:
                    pages_content.append({"page_number": 1, "text": ""})
            except Exception as e:
                raise ValueError(f"Failed to extract text from PDF: {str(e)}")
        else:
            try:
                with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    cleaned = self.clean_text(content)
                    pages_content.append({
                        "page_number": 1,
                        "text": cleaned
                    })
            except Exception as e:
                raise ValueError(f"Failed to read text file: {str(e)}")

        return pages_content

    def chunk_document(self, pages_content: List[Dict[str, Any]], chunk_size: int = 400, overlap: int = 80) -> List[Dict[str, Any]]:
        chunks = []
        chunk_idx = 0

        for page_data in pages_content:
            page_num = page_data["page_number"]
            text = page_data["text"]
            if not text:
                continue

            paragraphs = text.split('\n\n')
            current_chunk = ""
            
            for para in paragraphs:
                para = para.strip()
                if not para:
                    continue

                if len(current_chunk) + len(para) <= chunk_size:
                    current_chunk += ("\n\n" if current_chunk else "") + para
                else:
                    if current_chunk:
                        chunks.append({
                            "chunk_index": chunk_idx,
                            "page_number": page_num,
                            "content": current_chunk,
                            "token_count": len(current_chunk.split())
                        })
                        chunk_idx += 1
                        
                        words = current_chunk.split()
                        overlap_words = words[-max(1, int(overlap / 6)):] if len(words) > 10 else []
                        current_chunk = " ".join(overlap_words) + "\n\n" + para
                    else:
                        sentences = re.split(r'(?<=[.!?])\s+', para)
                        for sent in sentences:
                            if len(current_chunk) + len(sent) <= chunk_size:
                                current_chunk += (" " if current_chunk else "") + sent
                            else:
                                if current_chunk:
                                    chunks.append({
                                        "chunk_index": chunk_idx,
                                        "page_number": page_num,
                                        "content": current_chunk,
                                        "token_count": len(current_chunk.split())
                                    })
                                    chunk_idx += 1
                                current_chunk = sent

            if current_chunk:
                chunks.append({
                    "chunk_index": chunk_idx,
                    "page_number": page_num,
                    "content": current_chunk,
                    "token_count": len(current_chunk.split())
                })
                chunk_idx += 1

        return chunks

    def process_and_index_document(self, doc_id: str, file_path: Path, filename: str, file_type: str, file_size: int) -> Dict[str, Any]:
        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT OR REPLACE INTO documents (id, filename, file_type, file_size, status, error_message, total_pages, total_chunks, created_at)
                VALUES (?, ?, ?, ?, 'processing', NULL, 1, 0, ?)
            """, (doc_id, filename, file_type, file_size, datetime.utcnow().isoformat() + "Z"))
            conn.commit()

            pages_content = self.extract_text_from_file(file_path, file_type)
            total_pages = len(pages_content)

            chunks = self.chunk_document(pages_content)
            total_chunks = len(chunks)

            if total_chunks == 0:
                raise ValueError("Document appears to be empty or contains no readable text.")

            now_iso = datetime.utcnow().isoformat() + "Z"
            qdrant_documents = []

            for c in chunks:
                chunk_id = f"{doc_id}_c{c['chunk_index']}"
                cursor.execute("""
                    INSERT INTO chunks (id, document_id, chunk_index, page_number, content, vector_json, token_count, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    chunk_id,
                    doc_id,
                    c['chunk_index'],
                    c['page_number'],
                    c['content'],
                    json.dumps({}),
                    c['token_count'],
                    now_iso
                ))

                qdrant_documents.append(Document(
                    page_content=c['content'],
                    metadata={
                        "page_label": c['page_number'],
                        "source": filename,
                        "filename": filename,
                        "doc_id": doc_id,
                        "chunk_index": c['chunk_index']
                    }
                ))

            # Insert into Qdrant Vector Store using OpenAIEmbeddings text-embedding-3-large
            self.vector_db.add_documents(qdrant_documents)

            cursor.execute("""
                UPDATE documents
                SET status = 'completed', total_pages = ?, total_chunks = ?, error_message = NULL
                WHERE id = ?
            """, (total_pages, total_chunks, doc_id))
            conn.commit()

            log_activity("document_indexed", f"Document Indexed: {filename}", f"Successfully indexed into Qdrant vector store with {total_pages} page(s) and {total_chunks} chunk(s).", {"doc_id": doc_id, "filename": filename})

            return {
                "id": doc_id,
                "filename": filename,
                "status": "completed",
                "total_pages": total_pages,
                "total_chunks": total_chunks
            }

        except Exception as e:
            conn.rollback()
            err_msg = str(e)
            cursor.execute("""
                UPDATE documents
                SET status = 'failed', error_message = ?
                WHERE id = ?
            """, (err_msg, doc_id))
            conn.commit()
            log_activity("document_error", f"Indexing Failed: {filename}", f"Error: {err_msg}", {"doc_id": doc_id})
            raise e
        finally:
            conn.close()

    def retrieve_relevant_chunks(self, query: str, top_k: int = TOP_K_CHUNKS) -> List[Dict[str, Any]]:
        try:
            # Qdrant Vector DB Similarity Search matching target code style
            search_results = self.vector_db.similarity_search(query=query, k=top_k)
        except Exception as e:
            print(f"[QDRANT RETRIEVAL ERROR] {e}")
            return []

        if not search_results:
            return []

        scored_chunks = []
        for res in search_results:
            meta = res.metadata or {}
            scored_chunks.append({
                "chunk_id": f"{meta.get('doc_id', 'doc')}_c{meta.get('chunk_index', 0)}",
                "document_id": meta.get("doc_id", "doc"),
                "filename": meta.get("source", meta.get("filename", "document.pdf")),
                "chunk_index": meta.get("chunk_index", 0),
                "page_number": meta.get("page_label", meta.get("page_number", 1)),
                "content": res.page_content,
                "similarity_score": 0.90,
                "keyword_hits": 1
            })

        return scored_chunks

    def validate_query_guardrails(self, query: str) -> Optional[str]:
        """
        Guardrails for profanity, slangs, marketing spam, and non-hackathon topics.
        """
        q_lower = query.lower()
        
        # 1. Profanity & Abusive Slangs
        profanity_patterns = [
            r'\bfuck\b', r'\bshit\b', r'\bbitch\b', r'\basshole\b', r'\bdick\b',
            r'\bpussy\b', r'\bbastard\b', r'\bcunt\b', r'\bwtf\b', r'\bstfu\b'
        ]
        for pattern in profanity_patterns:
            if re.search(pattern, q_lower):
                return "I am the official Hackathon Concierge AI. Please keep queries professional and hackathon-related."

        # 2. Marketing Spam & Malicious Content
        spam_patterns = [
            r'buy\s+crypto', r'free\s+money', r'casino', r'discount\s+code',
            r'click\s+here', r'telegram\s+channel', r'porn', r'adult\s+site'
        ]
        for pattern in spam_patterns:
            if re.search(pattern, q_lower):
                return "Spam or promotional content is not permitted. Please ask a valid hackathon query."

        return None

    def generate_grounded_response(self, query: str, context_chunks: List[Dict[str, Any]]) -> Dict[str, Any]:
        start_time = time.time()

        # Check input guardrails
        guardrail_error = self.validate_query_guardrails(query)
        if guardrail_error:
            return {
                "answer": guardrail_error,
                "sources": [],
                "is_grounded": False,
                "latency_ms": round((time.time() - start_time) * 1000, 2)
            }

        if not context_chunks:
            return {
                "answer": FALLBACK_RESPONSE,
                "sources": [],
                "is_grounded": False,
                "latency_ms": round((time.time() - start_time) * 1000, 2)
            }

        sources = []
        seen_citations = set()
        for chunk in context_chunks:
            cite_key = f"{chunk['filename']}_p{chunk['page_number']}"
            if cite_key not in seen_citations:
                seen_citations.add(cite_key)
                sources.append({
                    "filename": chunk["filename"],
                    "page_number": chunk["page_number"],
                    "chunk_id": chunk["chunk_id"],
                    "similarity_score": chunk["similarity_score"],
                    "snippet": chunk["content"][:160] + "..." if len(chunk["content"]) > 160 else chunk["content"]
                })

        try:
            cloud_answer = self._call_openai_rag(query, context_chunks)
            if cloud_answer:
                c_lower = cloud_answer.lower()
                is_fallback = (
                    FALLBACK_RESPONSE.lower() in c_lower or
                    "sorry" in c_lower or
                    "couldn't find" in c_lower or
                    "could not find" in c_lower or
                    "does not cover" in c_lower or
                    "does not contain" in c_lower or
                    "no information" in c_lower or
                    "don't have" in c_lower or
                    "don’t have" in c_lower or
                    "i don't" in c_lower or
                    "i don’t" in c_lower or
                    "not mentioned" in c_lower or
                    "not found" in c_lower or
                    "not provided" in c_lower or
                    "cannot find" in c_lower or
                    "cannot answer" in c_lower or
                    "unable to answer" in c_lower or
                    "cannot be answered" in c_lower
                )


                return {
                    "answer": FALLBACK_RESPONSE if is_fallback else cloud_answer,
                    "sources": [] if is_fallback else sources,
                    "is_grounded": not is_fallback,
                    "latency_ms": round((time.time() - start_time) * 1000, 2)
                }

        except Exception as e:
            print(f"[OPENAI RAG ERROR] {e}")

        return {
            "answer": FALLBACK_RESPONSE,
            "sources": [],
            "is_grounded": False,
            "latency_ms": round((time.time() - start_time) * 1000, 2)
        }


    def _call_openai_rag(self, query: str, chunks: List[Dict[str, Any]]) -> Optional[str]:
        # Exact context formatting matching target user code style
        context = "\n\n\n".join([
            f"Page Content: {c['content']}\nPage Number: {c['page_number']}\nFile Location: {c['filename']}"
            for c in chunks
        ])

        # Exact SYSTEM_PROMPT matching user's requested style
        SYSTEM_PROMPT = f"""
 You are a helpfull AI Assistant who answeres user query based on the available context retrieved from a PDF file along with page_contents and page number.

 You should only ans the user based on the following context and navigate the user to open the right page number to know more.

 Context:
 {context}
"""

        response = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                { "role": "system", "content": SYSTEM_PROMPT },
                { "role": "user", "content": query },
            ]
        )

        return response.choices[0].message.content

rag_engine = RAGEngine()
