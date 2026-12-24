
import re

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from state import WorkerState

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite",
    max_output_tokens=4096
)


def extract_response_text(response):
    """Extract text safely from Gemini's response."""

    if isinstance(response.content, str):
        return response.content.strip()

    if isinstance(response.content, list):
        return "".join(
            block.get("text", "")
            for block in response.content
            if isinstance(block, dict) and block.get("type") == "text"
        ).strip()

    raise ValueError("Gemini returned an unsupported response format.")


def clean_content(content, section):

    content = content.strip()
    lines = content.splitlines()

    # Remove a duplicate section heading if the model adds one.
    for i, line in enumerate(lines):

        if line.strip():

            heading = line.strip().lstrip("#").strip()

            if heading.casefold() == section.casefold():
                content = "\n".join(lines[i + 1:]).strip()

            break

    return content


def is_complete(content, target_words):

    words = content.split()

    if len(words) < target_words * 0.85:
        return False

    # Markdown code fences must be properly closed.
    if content.count("```") % 2 != 0:
        return False

    lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    if not lines:
        return False

    last_line = lines[-1]

    if last_line == "```":

        if len(lines) < 2:
            return False

        last_line = lines[-2]

    if not last_line.endswith(
        (".", "!", "?", ")", "]", "}", "|", ":")
    ):
        return False

    return True


def validate_citations(content, source_count, task_id):

    citations = re.findall(
        r"(?<![\w])\[(\d+)\](?!\w)",
        content
    )

    for citation in citations:

        number = int(citation)

        if number < 1 or number > source_count:
            raise ValueError(
                f"Section {task_id} contains invalid citation "
                f"[{citation}]. Available sources: {source_count}."
            )

    return citations


def check_citation_evidence(content, search_results, task_id):
    """
    Lightweight keyword-based citation check.
    Produces warnings only; never blocks generation.
    """

    citation_pattern = r"(?<![\w])\[(\d+)\](?!\w)"

    sentences = re.split(r'(?<=[.!?])\s+', content)

    for sentence in sentences:

        citations = re.findall(citation_pattern, sentence)

        if not citations:
            continue

        # Remove citation markers before extracting keywords.
        claim = re.sub(citation_pattern, "", sentence)

        keywords = {
            word.lower()
            for word in re.findall(r"\b[a-zA-Z]{4,}\b", claim)
            if word.lower() not in {
                "this", "that", "these", "those", "with",
                "from", "have", "been", "were", "they",
                "their", "which", "where", "when", "what",
                "about", "into", "than", "then", "also",
                "such", "because", "while", "using"
            }
        }

        for citation in citations:

            source_number = int(citation)

            if source_number < 1 or source_number > len(search_results):
                continue

            source = search_results[source_number - 1]

            source_text = (
                source.get("title", "") + " " +
                source.get("content", "")
            ).lower()

            matched_keywords = sum(
                1 for word in keywords
                if word in source_text
            )

            if len(keywords) >= 5:
                match_ratio = matched_keywords / len(keywords)

                if match_ratio < 0.15:
                    print(
                        f"\nWARNING: Weak citation match "
                        f"in section {task_id}: [{citation}]"
                        f"\nClaim: {claim[:180]}"
                        f"\nSource: {source.get('title', 'Unknown')}"
                    )


def prepare_research_context(search_results):

    research_context = ""

    for index, result in enumerate(search_results, start=1):

        source_type = result.get("source_type", "unclassified")
        primary_candidate = result.get("is_primary_candidate", False)

        if source_type == "research_repository":
            quality_guidance = (
                "Research repository or academic publication. "
                "Inspect the supplied content to determine whether "
                "it presents original research or summarizes other work."
            )

        elif source_type == "government":
            quality_guidance = (
                "Government source. Potentially authoritative for "
                "official statistics, policies and public information. "
                "Check the actual content before relying on it."
            )

        elif source_type == "academic_institution":
            quality_guidance = (
                "Academic institution source. Potentially useful for "
                "expert information and research, but not automatically "
                "an original research publication."
            )

        elif source_type == "official_vendor":
            quality_guidance = (
                "Official organization or vendor source. Useful for "
                "its own products, policies and published information, "
                "but not automatically independent evidence."
            )

        elif source_type == "code_repository":
            quality_guidance = (
                "Code repository. Check whether it contains original "
                "implementation, research, documentation or a curated list."
            )

        else:
            quality_guidance = (
                "Secondary source. Treat its claims as reported "
                "information unless supported by reliable evidence."
            )

        research_context += f"""
SOURCE [{index}]

Title: {result.get("title", "Unknown")}
Domain: {result.get("domain", "Unknown")}
URL: {result.get("url", "")}

Source type: {source_type}
Primary-source candidate: {primary_candidate}
Original relevance score: {result.get("score", "Unknown")}

Source guidance:
{quality_guidance}

Content:
{result.get("content", "")[:1800]}

---

"""

    return research_context


def worker_node(state: WorkerState):

    topic = state["topic"]
    task = state["task"]

    search_results = state.get("search_results", [])

    # Extract task details.
    task_id = task["id"]
    section = task["title"]
    goal = task["goal"]
    bullets = task["bullets"]
    target_words = task["target_words"]

    requires_research = task["requires_research"]
    requires_citations = task["requires_citations"]
    requires_code = task["requires_code"]

    # Prepare research material with source-quality metadata.
    research_context = ""

    if requires_research and search_results:
        research_context = prepare_research_context(search_results)

    # Code instructions.
    if requires_code:

        code_instruction = """
- Include complete and relevant code examples.
- Specify the programming language.
- Explain the implementation step by step.
- Explain important functions, parameters and logic.
- Include expected output where useful.
- Prefer runnable code over pseudocode.
- Do not invent library functions or APIs.
- Clearly mention assumptions and dependencies.
"""

    else:

        code_instruction = """
- Do not force programming code into this section.
- Use practical scenarios, examples, analogies or real-world situations where useful.
"""

    # Evidence and citation instructions.
    if requires_research and requires_citations and research_context:

        citation_instruction = """
EVIDENCE AND CITATION RULES:

1. Use the supplied research as evidence candidates, not unquestionable truth.

2. Prefer original research, official records, government data,
   credible surveys, expert sources and other primary evidence
   when appropriate for the topic.

3. Choose source types according to the subject.
   For example:
   - Psychology and sociology: peer-reviewed studies and credible surveys.
   - History: historical records and reputable historical scholarship.
   - Technology: official documentation, research papers and technical reports.
   - Business: financial reports, industry research and credible market data.
   - Health and science: peer-reviewed research and recognized health institutions.
   - Culture and lifestyle: credible journalism, surveys and expert commentary.

4. An official organization or vendor source may be authoritative
   for its own information, but is not automatically independent evidence.

5. Treat ordinary blogs, opinion articles and summaries as secondary sources.

6. A research repository or academic domain does not automatically
   mean that a page contains original research. Inspect the supplied content.

7. Cite a source immediately after the specific factual claim
   that it supports.

8. Use only the supplied numbered sources.

9. Never invent statistics, dates, benchmark scores, studies,
   quotations, organizations or research findings.

10. Do not present a possibility, prediction or reported claim
    as an established fact.

11. If a source makes a claim but the supplied content does not
    provide enough supporting detail, qualify the claim or omit it.

12. If evidence is insufficient, explicitly explain the limitation
    instead of guessing.

13. Do not attach one citation to a paragraph containing several
    unrelated factual claims.

14. Preserve important qualifications and limitations.

15. Use citation notation exactly like [1] or [2].

16. Do not fabricate citations to make the section look researched.
"""

    elif requires_research and research_context:

        citation_instruction = """
EVIDENCE RULES:

- Use the supplied sources to understand the topic.
- Prefer reliable primary evidence when appropriate.
- Treat secondary sources as reported information.
- Do not invent statistics, findings, dates or factual claims.
- Do not make claims that contradict the supplied evidence.
- If evidence is insufficient, explain the uncertainty.
- Do not invent citation references.
"""

    else:

        citation_instruction = """
GENERAL KNOWLEDGE RULES:

- Explain established concepts accurately.
- Do not invent research findings or statistics.
- Avoid unsupported claims about current developments.
- Clearly distinguish hypothetical examples from real events.
- Do not invent citations or references.
"""

    prompt = f"""
You are an expert general-purpose writer, subject-matter researcher,
and educational content creator.

You write high-quality articles across different subjects.
You must adapt your writing style and depth to the actual topic.

You are writing one section of a larger publication-quality blog.

BLOG TOPIC:
{topic}

SECTION:
{section}

LEARNING OBJECTIVE:
{goal}

MANDATORY CONTENT:
{bullets}

TARGET LENGTH:
Approximately {target_words} words.
Minimum acceptable length: {int(target_words * 0.85)} words.

RESEARCH MATERIAL:
{research_context if research_context else "No external research supplied."}

WRITING STANDARDS:

1. Understand the actual subject before writing.
2. Adapt your vocabulary, tone, examples and explanations to the topic.
3. Explain the subject in depth, not as short notes.
4. Assume the reader genuinely wants to understand the topic.
5. Explain unfamiliar terminology before using advanced concepts.
6. Explain WHY and HOW, not just WHAT.
7. Use clear paragraphs with logical transitions.
8. Use Markdown headings and subheadings when appropriate.
9. Include concrete examples that clarify difficult concepts.
10. Use tables only when they improve understanding.
11. Avoid repetitive introductions and conclusions.
12. Do not repeat content that belongs in another section.
13. Cover every mandatory content point.
14. Maintain factual, conceptual and subject-specific accuracy.
15. Explain technical mechanisms only when the topic requires them.
16. Include meaningful reasoning, examples and practical context.
17. Finish the section with a complete explanation.
18. Never stop in the middle of a sentence or code example.
19. Do not use generic statements to artificially increase word count.
20. Avoid forcing technical language or an academic tone onto
    subjects that are better explained conversationally.

CODE REQUIREMENTS:
{code_instruction}

EVIDENCE REQUIREMENTS:
{citation_instruction}

OUTPUT RULES:

- Return only Markdown content.
- Do not include the section title as the first heading.
- Do not write the introduction or conclusion of the entire blog
  unless that is your assigned section.
- Do not mention these instructions.
- Do not write about unrelated topics.
- Aim for the requested word count.
- Ensure the final paragraph is complete.

Write the complete section now.
"""

    # First generation attempt.
    response = llm.invoke(prompt)

    content = extract_response_text(response)
    content = clean_content(content, section)

    # Retry once if the section appears incomplete.
    if not is_complete(content, target_words):

        print(f"\nRetrying incomplete section: {section}")

        retry_prompt = prompt + f"""

IMPORTANT — PREVIOUS ATTEMPT FAILED VALIDATION.

Generate the ENTIRE section again from the beginning.

STRICT REQUIREMENTS:

- Target length: approximately {target_words} words.
- Minimum acceptable length: {int(target_words * 0.85)} words.
- Explain EVERY mandatory content point in meaningful detail.
- Expand explanations with examples, reasoning and practical context.
- Do not use repetitive sentences to increase word count.
- Follow all evidence and citation requirements.
- Finish every paragraph and code example completely.
- Never return an outline or summary instead of the full section.

Return only the complete Markdown section.
"""

        response = llm.invoke(retry_prompt)

        content = extract_response_text(response)
        content = clean_content(content, section)

    # Never silently accept an incomplete section.
    if not is_complete(content, target_words):

        raise ValueError(
            f"Section '{section}' is still incomplete after retry. "
            f"Generated words: {len(content.split())}. "
            f"Expected at least {int(target_words * 0.85)} words. "
            "Please retry blog generation."
        )

    # Check that generated citation numbers exist.
    citations = []

    if requires_citations:

        citations = validate_citations(
            content,
            len(search_results),
            task_id
        )

        if not citations:
            raise ValueError(
                f"Section '{section}' requires citations "
                "but contains no citations."
            )

        if citations:
            check_citation_evidence(
                content,
                search_results,
                task_id
            )

    completed_section = f"## {section}\n\n{content}"

    print(
        f"Section completed: {section} "
        f"({len(content.split())} words)"
    )

    print(
        f"Citations used in section {task_id}: "
        f"{len(citations)}"
    )

    return {
        "completed_sections": [
            {
                "index": task_id,
                "content": completed_section,
                "requires_code": requires_code
            }
        ]
    }
