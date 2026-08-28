# Presentation Notes & Speaker Script: Niharika Nayak

## 🎤 2-Minute Presentation Script
"Hello judges, my name is **Niharika Nayak**, and I led the development of the **RAG Knowledge System & AI Concierge Engine**.

During major hackathons, organizers waste hundreds of hours answering the same questions: *'What is the max team size?'*, *'What time is the submission?'*, *'Where is the Wi-Fi password?'*.

To solve this, I built a zero-hallucination RAG pipeline:
1. **Multi-Document Ingestion**: Organizers drop PDF rulebooks, schedules, and guidelines. Our system extracts text while preserving exact page boundaries and paragraph structure.
2. **Contextual Semantic Chunking & Vectorization**: Documents are indexed into subword and term-frequency vectors stored directly in our high-speed database.
3. **Strict Citation & Non-Hallucination Guardrails**: When a participant asks a question, our cosine search retrieves the top matching chunks. If a question is not in the official documents, our agent NEVER guesses—it returns a clear fallback notice redirecting them to organizers.
4. **Transparent Source Citations**: Every answer highlights the exact document name and page number."

---

## 💡 Potential Judges Questions & Suggested Answers
- **Q: How do you prevent hallucinations?**  
  *Answer:* "We employ a strict similarity threshold cutoff (0.12). If the retrieved vector score fails the confidence boundary, or if relevant sentence overlap is empty, the fallback handler automatically returns the organizer contact message."
- **Q: Can it run completely offline?**  
  *Answer:* "Yes! The local vectorizer and extractive synthesis engine run with zero external API dependencies, while seamlessly supporting cloud LLMs like Gemini 1.5 if an API key is provided."
