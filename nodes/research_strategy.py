
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from state import BlogState

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_output_tokens=2048,
    response_mime_type="application/json"
)


def extract_response_text(response):

    content = response.content

    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []

        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                text_parts.append(item.get("text", ""))

        return "\n".join(text_parts)

    return str(content)


def research_strategy_node(state: BlogState):

    topic = state["topic"]

    prompt = f"""
You are an expert research strategist for a general-purpose AI blog writing agent.

Your job is to understand the topic and decide the best way to research it.

The agent must support ALL kinds of topics, including:
- Technology and programming
- Relationships and psychology
- Business and finance
- History and culture
- Health and science
- Lifestyle and entertainment
- Education and productivity
- Any other subject

Do not assume the topic is technical.

TOPIC:
{topic}

Create a research strategy that identifies:

1. topic_nature:
   Describe what kind of subject this is in natural language.

2. research_focus:
   Explain the important aspects that research should investigate.

3. source_preferences:
   Identify the most suitable types of sources for this particular topic.
   Examples include academic studies, government reports, expert interviews,
   official documentation, historical records, surveys, credible journalism,
   industry reports, or other relevant evidence.

4. search_query:
   Write ONE natural, focused web search query that will find relevant,
   credible information about this exact topic.
   Do not blindly add technical terms such as documentation, benchmarks,
   or technical reports unless they genuinely fit the topic.

5. research_questions:
   Provide 4 to 6 specific questions that research should help answer.

Important rules:
- Be flexible. Do not force every topic into predefined categories.
- Prioritize relevance to the actual topic over the prestige of a website domain.
- Do not invent facts or research findings.
- Make the search query specific enough to avoid unrelated results.
- Return valid JSON only.

Required JSON structure:

{{
    "topic_nature": "string",
    "research_focus": ["string"],
    "source_preferences": ["string"],
    "search_query": "string",
    "research_questions": ["string"]
}}
"""

    response = llm.invoke(prompt)

    try:
        strategy = json.loads(extract_response_text(response))
    except (json.JSONDecodeError, TypeError):
        raise ValueError("Research Strategy Node returned invalid JSON.")

    required_fields = [
        "topic_nature",
        "research_focus",
        "source_preferences",
        "search_query",
        "research_questions"
    ]

    for field in required_fields:
        if field not in strategy or not strategy[field]:
            raise ValueError(
                f"Research strategy is missing or has an empty field: {field}"
            )

    print("\nRESEARCH STRATEGY GENERATED!")
    print("Topic nature:", strategy["topic_nature"])
    print("Search query:", strategy["search_query"])
    print("Source preferences:", strategy["source_preferences"])

    return {
        "research_strategy": strategy
    }
