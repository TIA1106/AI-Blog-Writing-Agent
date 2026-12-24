import json
import re

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from state import BlogState

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_output_tokens=4096,
    response_mime_type="application/json"
)


def extract_response_text(response):
    """Safely extract text from Gemini's response."""

    if isinstance(response.content, str):
        return response.content.strip()

    if isinstance(response.content, list):
        return "".join(
            block.get("text", "")
            for block in response.content
            if isinstance(block, dict) and block.get("type") == "text"
        ).strip()

    raise ValueError("Gemini returned an unsupported response format.")


def validate_plan(plan, source_count):

    required_plan_fields = [
        "title",
        "audience",
        "tone",
        "blog_type",
        "tasks"
    ]

    for field in required_plan_fields:
        if field not in plan:
            raise ValueError(f"Missing plan field: {field}")

    if not isinstance(plan["tasks"], list) or len(plan["tasks"]) != 6:
        raise ValueError("The planner must generate exactly 6 tasks.")

    required_task_fields = [
        "id",
        "title",
        "goal",
        "bullets",
        "target_words",
        "requires_research",
        "requires_citations",
        "requires_code"
    ]

    for index, task in enumerate(plan["tasks"], start=1):

        if not isinstance(task, dict):
            raise ValueError(f"Task {index} must be a JSON object.")

        for field in required_task_fields:
            if field not in task:
                raise ValueError(
                    f"Task {index} is missing field: {field}"
                )

        if task["id"] != index:
            raise ValueError("Task IDs must be sequential.")

        if not isinstance(task["title"], str) or not task["title"].strip():
            raise ValueError(f"Task {index} has an invalid title.")

        if not isinstance(task["goal"], str) or not task["goal"].strip():
            raise ValueError(f"Task {index} has an invalid goal.")

        if (
            not isinstance(task["bullets"], list)
            or not 3 <= len(task["bullets"]) <= 5
        ):
            raise ValueError(
                f"Task {index} must contain 3 to 5 content bullets."
            )

        if not all(
            isinstance(item, str) and item.strip()
            for item in task["bullets"]
        ):
            raise ValueError(f"Task {index} contains an invalid bullet.")

        if (
            not isinstance(task["target_words"], int)
            or isinstance(task["target_words"], bool)
            or not 250 <= task["target_words"] <= 350
        ):
            raise ValueError(
                f"Task {index} must have a target of 250 to 350 words."
            )

        for field in [
            "requires_research",
            "requires_citations",
            "requires_code"
        ]:
            if not isinstance(task[field], bool):
                raise ValueError(
                    f"Task {index}: {field} must be true or false."
                )

        if task["requires_citations"] and not task["requires_research"]:
            raise ValueError(
                f"Task {index} requires citations but research is disabled."
            )

        if source_count == 0 and task["requires_citations"]:
            raise ValueError(
                f"Task {index} requests citations, but no sources are available."
            )

        task_text = " ".join(
            [task["title"], task["goal"]] + task["bullets"]
        )

        citations = re.findall(
            r"(?<![\w])\[(\d+)\](?!\w)",
            task_text
        )

        for citation in citations:

            number = int(citation)

            if number < 1 or number > source_count:
                raise ValueError(
                    f"Task {index} contains invalid source [{number}]. "
                    f"Available sources: {source_count}."
                )

        if citations and not task["requires_citations"]:
            raise ValueError(
                f"Task {index} mentions sources but citations are disabled."
            )

    return plan


def orchestrator_node(state: BlogState):

    topic = state["topic"]
    search_results = state.get("search_results", [])

    # Include the strategy generated for this topic.
    research_strategy = state.get("research_strategy", {})

    strategy_context = json.dumps(
        research_strategy,
        indent=2
    ) if research_strategy else "No research strategy available."

    # Prepare research material with source-quality metadata.
    research_context = ""

    for index, result in enumerate(search_results, start=1):

        research_context += f"""
SOURCE [{index}]

Title: {result.get("title", "Unknown")}
Domain: {result.get("domain", "Unknown")}
URL: {result.get("url", "")}

Source type: {result.get("source_type", "unclassified")}
Primary-source candidate: {result.get("is_primary_candidate", False)}

Tavily relevance score: {result.get("score", "Unknown")}

Content:
{result.get("content", "")[:1800]}

---
"""

    if search_results:

        research_instruction = """
EXTERNAL RESEARCH IS AVAILABLE.

Study the supplied sources before designing the blog.

SOURCE QUALITY RULES:

1. Prefer original research papers, official documentation,
   benchmark repositories and primary technical reports.

2. Treat ordinary blogs, opinion articles and summaries
   as secondary sources.

3. GitHub repositories are not automatically research papers.
   Examine whether a repository contains original code,
   an original paper, a curated collection or merely references.

4. A source classified as a primary-source candidate
   is NOT automatically verified or trustworthy.

5. Do not assume that a source supports a claim simply
   because its title contains matching keywords.

6. Do not present a secondary-source claim as independently
   established research.

7. If evidence is weak, plan the section around established
   concepts instead of inventing specific findings.

RESEARCH ALLOCATION:

Set requires_research = true when a section discusses:
- Recent developments or announcements.
- Current frameworks or model capabilities.
- Numerical claims or statistics.
- Benchmark results.
- Research findings.
- Specific real-world deployments.
- Current comparisons.

Set requires_citations = true when the section uses
specific factual claims from supplied sources.

Foundational explanations can use general knowledge,
provided they avoid unsupported current claims.

EVIDENCE-BASED PLANNING:

- Use the supplied evidence to decide which specific claims
  are suitable for the article.
- Do not invent benchmark names, framework versions,
  organizations, statistics or performance figures.
- Do not create a section around an obscure benchmark
  merely because one secondary article mentions it.
- Avoid unsupported claims about large-scale deployments.
- Do not exaggerate what multi-agent systems can achieve.
- Include important limitations and conflicting evidence.
- If evidence is missing, use a section about evaluation
  methodology, design principles or known trade-offs.

SOURCE NUMBER RULES:

- Use only supplied source numbers.
- Add source numbers to bullets only when the source
  appears directly relevant to that specific point.
- Never invent source references.
- Do not cite a source based only on its title.
- A source number is a research pointer, not proof
  that every statement in the section is supported.
"""

    else:

        research_instruction = """
NO EXTERNAL RESEARCH IS AVAILABLE.

Plan an educational article using established general knowledge.

- Do not invent research findings, statistics or references.
- Set requires_research = false for every task.
- Set requires_citations = false for every task.
- Do not include numbered source references.
- Avoid unsupported claims about current developments.
"""

    prompt = f"""
You are an expert blog architect and senior content editor.

Your responsibility is to design an accurate,
engaging, publication-quality blog for the given topic.

The blog agent supports ALL kinds of topics, including:
technology, relationships, psychology, business, finance,
history, culture, health, science, lifestyle,
entertainment, education and productivity.

Do not assume every topic is technical.

TOPIC:
{topic}

RESEARCH STRATEGY:
{strategy_context}

AVAILABLE RESEARCH:
{research_context if research_context else "No external research available."}

RESEARCH INSTRUCTIONS:
{research_instruction}

PLANNING PROCESS:

1. Understand the topic and its important subtopics.
2. Use the research strategy to guide the article's focus.
3. Identify the intended audience.
4. Choose the most appropriate blog type.
5. Create exactly 6 logical sections.
6. Give every section a distinct learning objective.
7. Include 3 to 5 specific content points per section.
8. Assign 250 to 350 target words per section.
9. Arrange sections in a logical learning sequence.
10. Avoid repetition across sections.

CONTENT QUALITY:

- Explain foundational concepts before advanced concepts.
- Explain WHY and HOW, not just WHAT.
- Technical topics should cover architecture,
  internal working and practical examples.
- Relationship and psychology topics should explore
  real human experiences, social context and evidence.
- Historical topics should distinguish established facts
  from interpretations.
- Lifestyle and entertainment topics should be engaging
  and relevant to the intended audience.
- Tutorials should follow logical steps.
- Comparisons should use meaningful evaluation criteria.
- Research articles should distinguish findings
  from opinions and predictions.
- Include code only when it genuinely helps.
- Avoid generic filler.
- Conclusions should summarize important insights.

EVIDENCE QUALITY:

- Research snippets are evidence candidates, not guaranteed truth.
- Never invent benchmark scores, dates, statistics or quotations.
- Never invent framework versions or product capabilities.
- Do not confuse a model's capabilities with independently
  verified benchmark performance.
- Do not turn a reported claim into an established fact.
- If evidence is incomplete, plan a qualified explanation.
- Prefer accurate limitations over exaggerated claims.

RETURN ONLY VALID JSON.

Use exactly this structure:

{{
  "title": "Specific and informative blog title",
  "audience": "Target audience",
  "tone": "Writing tone",
  "blog_type": "Appropriate blog type",
  "tasks": [
    {{
      "id": 1,
      "title": "Section title",
      "goal": "What the reader should understand after this section",
      "bullets": [
        "Specific concept to explain",
        "Important detail to cover",
        "Practical example or insight"
      ],
      "target_words": 300,
      "requires_research": true,
      "requires_citations": true,
      "requires_code": false
    }}
  ]
}}

FINAL REQUIREMENTS:

- Exactly 6 tasks.
- IDs must be sequential, starting from 1.
- Every task must contain all required fields.
- Use boolean values for true and false.
- Do not include Markdown fences.
- Do not add extra JSON properties.
"""

    response = llm.invoke(prompt)

    raw_response = extract_response_text(response)

    try:
        plan = json.loads(raw_response)

    except json.JSONDecodeError as error:

        raise ValueError(
            f"Orchestrator returned invalid JSON: {error}"
        ) from error

    validate_plan(plan, len(search_results))

    print("\nGENERATED BLOG PLAN:")
    print(json.dumps(plan, indent=4))

    research_tasks = sum(
        1 for task in plan["tasks"]
        if task["requires_research"]
    )

    citation_tasks = sum(
        1 for task in plan["tasks"]
        if task["requires_citations"]
    )

    print("\nRESEARCH ALLOCATION:")
    print(f"Sections requiring research: {research_tasks}/6")
    print(f"Sections requiring citations: {citation_tasks}/6")

    return {
        "plan": plan
    }
