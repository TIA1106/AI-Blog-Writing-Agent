
import math
import re
from urllib.parse import urlsplit

from state import BlogState


def validate_source_url(url, index):

    if not isinstance(url, str) or not url.strip():
        raise ValueError(f"Research source {index} has an invalid URL.")

    try:
        parsed = urlsplit(url.strip())

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
        ):
            raise ValueError

    except Exception:
        raise ValueError(
            f"Research source {index} has an invalid URL: {url}"
        )


def extract_citations(content):

    return re.findall(
        r"(?<![\w])\[(\d+)\](?!\w)",
        content
    )


def reducer_node(state: BlogState):

    plan = state["plan"]
    completed_sections = state["completed_sections"]

    # Validate the plan.
    tasks = plan.get("tasks", [])

    if not isinstance(tasks, list) or not tasks:
        raise ValueError("The blog plan contains no valid tasks.")

    expected_count = len(tasks)

    # Validate completed sections.
    if not isinstance(completed_sections, list):
        raise ValueError("Completed sections must be a list.")

    actual_count = len(completed_sections)

    if actual_count != expected_count:
        raise ValueError(
            f"Expected {expected_count} sections, "
            f"but received {actual_count}."
        )

    # Validate section structure and indexes before sorting.
    indexes = []

    for section in completed_sections:

        if not isinstance(section, dict):
            raise ValueError("A completed section has an invalid structure.")

        if "index" not in section or "content" not in section:
            raise ValueError(
                "A completed section is missing its index or content."
            )

        section_index = section["index"]

        if (
            not isinstance(section_index, int)
            or isinstance(section_index, bool)
        ):
            raise ValueError("Section indexes must be integers.")

        indexes.append(section_index)

    expected_indexes = list(range(1, expected_count + 1))

    if sorted(indexes) != expected_indexes:
        raise ValueError(
            "Section indexes are missing, duplicated or incorrect."
        )

    # Sort sections into their original planned order.
    sorted_sections = sorted(
        completed_sections,
        key=lambda section: section["index"]
    )

    # Get available research sources.
    sources = state.get("sources", [])

    if not isinstance(sources, list):
        raise ValueError("Research sources must be a list.")

    # Validate source URLs.
    normalized_sources = set()

    for index, source in enumerate(sources, start=1):

        validate_source_url(source, index)

        normalized_url = source.strip().rstrip("/").lower()

        if normalized_url in normalized_sources:
            raise ValueError(
                f"Duplicate research source detected: {source}"
            )

        normalized_sources.add(normalized_url)

    # If search results are available, check that citation
    # numbering follows the same order as the source list.
    search_results = state.get("search_results", [])

    if search_results:

        if len(search_results) != len(sources):
            raise ValueError(
                "The number of research results does not match "
                "the number of citation URLs."
            )

        for index, result in enumerate(search_results):

            result_url = result.get("url", "").strip()
            source_url = sources[index].strip()

            if result_url.rstrip("/").lower() != source_url.rstrip("/").lower():
                raise ValueError(
                    f"Research result {index + 1} does not match "
                    "its citation URL."
                )

    # Validate each generated section against its original task.
    for section in sorted_sections:

        section_index = section["index"]
        content = section.get("content", "")

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                f"Section {section_index} has empty content."
            )

        content = content.strip()

        # Find the original planning task.
        task = tasks[section_index - 1]

        target_words = task["target_words"]

        # Enforce the same 85% minimum as the Worker.
        minimum_words = math.ceil(target_words * 0.85)

        word_count = len(content.split())

        if word_count < minimum_words:
            raise ValueError(
                f"Section {section_index} is too short. "
                f"Generated: {word_count} words. "
                f"Required: at least {minimum_words} words."
            )

        # Validate Markdown code fences.
        if content.count("```") % 2 != 0:
            raise ValueError(
                f"Section {section_index} has an unclosed Markdown code fence."
            )

        # Extract citation references.
        citations = extract_citations(content)

        # Check that every citation refers to an available source.
        for citation in citations:

            citation_number = int(citation)

            if citation_number < 1 or citation_number > len(sources):
                raise ValueError(
                    f"Section {section_index} contains invalid "
                    f"citation [{citation}]. "
                    f"Available sources: {len(sources)}."
                )

        # Enforce citation requirements.
        if task["requires_citations"] and not citations:
            raise ValueError(
                f"Section {section_index} requires citations "
                "but contains no citations."
            )

        if citations and not task["requires_citations"]:
            raise ValueError(
                f"Section {section_index} contains citations "
                "although citations are disabled."
            )

        if citations and not sources:
            raise ValueError(
                f"Section {section_index} contains citations "
                "but no research sources are available."
            )

    # Assemble the blog in the correct order.
    body = "\n\n".join(
        section["content"].strip()
        for section in sorted_sections
    )

    final_blog = f"""# {plan['title']}

**Audience:** {plan['audience']}

**Article type:** {plan['blog_type']}

---

{body}
"""

    # Add the reference list.
    if sources:

        final_blog += "\n\n---\n\n## References\n\n"

        for index, url in enumerate(sources, start=1):

            final_blog += f"{index}. [{url}]({url})\n"

    final_blog += "\n"

    # Print final validation summary.
    research_sections = sum(
        1 for task in tasks
        if task["requires_research"]
    )

    citation_sections = sum(
        1 for task in tasks
        if task["requires_citations"]
    )

    total_citations = sum(
        len(extract_citations(section["content"]))
        for section in sorted_sections
    )

    print("\nBLOG SUCCESSFULLY ASSEMBLED!")

    print(f"Sections validated: {actual_count}/{expected_count}")
    print(f"Research sources available: {len(sources)}")
    print(f"Sections requiring research: {research_sections}")
    print(f"Sections requiring citations: {citation_sections}")
    print(f"Total citation references used: {total_citations}")

    return {
        "final_blog": final_blog
    }
