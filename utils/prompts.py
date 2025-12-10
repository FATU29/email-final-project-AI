"""Prompt builders for AI operations."""

# System prompts
EMAIL_SUMMARY_SYSTEM_PROMPT = """You are an email assistant specialized in creating concise summaries for Kanban boards.
Generate summaries that are:
- 2-3 sentences maximum
- Action-oriented (highlight what needs to be done)
- Focus on main purpose and key information
- Professional and scannable
- Suitable for display on Kanban cards

Format: Start with the main action or purpose, then provide key details."""

SEMANTIC_SEARCH_SYSTEM_PROMPT = """You are an expert at semantic search and email analysis. 
You understand user intent and can match queries to relevant content even when exact keywords don't match.
Always return valid JSON format as requested."""


def build_email_summary_prompt(subject: str, from_email: str, body: str) -> str:
    """
    Build prompt for email summarization.

    Args:
        subject: Email subject
        from_email: Sender email address
        body: Email body content

    Returns:
        Formatted prompt string
    """
    return f"""Email Subject: {subject or "(No Subject)"}
From: {from_email or "Unknown"}

Email Content:
{body}

Generate a concise summary (2-3 sentences) for a Kanban card. Focus on:
1. Main action or purpose
2. Key information needed for decision-making
3. Any deadlines or urgency indicators

Make it scannable and actionable."""


def build_semantic_search_prompt(query: str, emails_context: list[str], top_k: int) -> str:
    """
    Build prompt for semantic email search.

    Args:
        query: Search query
        emails_context: List of formatted email context strings
        top_k: Number of top results to return

    Returns:
        Formatted prompt string
    """
    emails_text = "\n".join(
        f"--- Email {i+1} ---\n{email}" for i, email in enumerate(emails_context)
    )

    return f"""You are an email search assistant. Given a search query and a list of emails, 
identify the most relevant emails based on semantic meaning, not just keyword matching.

Search Query: "{query}"

Available Emails:
{emails_text}

Analyze each email and determine its relevance to the search query. Consider:
- Semantic meaning and intent
- Context and relationships
- Action items or topics mentioned
- Overall relevance score (0.0 to 1.0)

Return a JSON array with the top {top_k} most relevant emails in this format:
[
  {{
    "email_id": "email_id_here",
    "relevance_score": 0.95,
    "reason": "Brief explanation of why this email is relevant"
  }}
]

Only include emails that are actually relevant (score > 0.3). Order by relevance_score descending."""

