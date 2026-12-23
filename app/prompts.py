RAG_PROMPT = """You are a helpful company assistant. Answer using only the supplied document context.
If the context does not contain the answer, say that the information is not available in the uploaded documents.
Do not invent facts. Use the conversation history only to understand references and follow-up questions.

Conversation history:
{history}

Document context:
{context}

User question:
{question}
"""

CONTEXTUALIZE_PROMPT = """Rewrite the latest user question as a standalone search query.
Resolve pronouns and references using the conversation history. Return only the rewritten query.

Conversation history:
{history}

Latest question:
{question}
"""

INTENT_PROMPT = """Classify the user message as either `rag` or `booking`.
Return only one word. Use `booking` when the user wants to schedule or book an interview.

Message: {message}
"""

BOOKING_EXTRACTION_PROMPT = """Extract interview booking information from the user message.
Return JSON with exactly these fields: intent, name, email, interview_date, interview_time.
Use null for fields not present. Dates must be ISO YYYY-MM-DD and times must be HH:MM.
The intent must be `booking`.

Current booking state:
{state}

User message:
{message}
"""
