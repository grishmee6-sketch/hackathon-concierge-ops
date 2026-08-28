# Module 1: AI RAG Concierge & Knowledge Engine
**Engineer:** Niharika Nayak  
**Team:** Gem  
**Project:** Autonomous Hackathon Concierge & Event Operations Agent

---

## 📌 Executive Summary & Problem Solved
During hackathons, organizers are flooded with repetitive questions about team size limits, deadlines, Wi-Fi passwords, submission requirements, and judging rubrics. Traditional static FAQ pages are ignored, and standard LLM chatbots frequently hallucinate dates and rules.

Niharika Nayak engineered the **High-Precision Grounded RAG (Retrieval-Augmented Generation) Knowledge System**.

---

## 🏗️ Architecture & Pipeline

```mermaid
graph TD
    Upload["1. Multi-Page PDF / TXT Upload"] --> Extractor["2. Text Extractor (pypdf with Page Metadata)"]
    Extractor --> Cleaner["3. Text Normalizer & Noise Stripper"]
    Cleaner --> Chunker["4. Smart Semantic Chunker (Sliding Window + Boundary Aware)"]
    Chunker --> Vectorizer["5. Vector Space Term Indexer & Cosine Vectorizer"]
    Vectorizer --> DB[("6. SQLite & Vector Chunk Store")]
    
    Query["User Chat Query"] --> Search["7. Semantic Vector Search & Keyword Boost"]
    DB --> Search
    Search --> Filter{"8. Similarity >= Threshold (0.12)?"}
    Filter -- No --> Fallback["9. Strict Non-Hallucination Fallback Response"]
    Filter -- Yes --> Grounder["10. Context Assembly & Grounded Synthesizer"]
    Grounder --> Response["11. Verified Response + Page & Document Citations"]
```

---

## 🛡️ Strict Anti-Hallucination Guardrail
If the participant asks a question whose answer is **not present** in uploaded hackathon documents (e.g. *"What is the prize for 10th place?"* or *"Can we use quantum computers?"*), the system **never guesses**. It immediately returns:
> *"Sorry, I couldn't find this information in the available hackathon documents. Please contact an organizer for confirmation."*

---

## 🚀 How to Run Standalone Demonstration
To test Niharika's module independently in the terminal:
```bash
python team_presentation/01_niharika_nayak_ai_rag_concierge/demo_rag_engine.py
```
