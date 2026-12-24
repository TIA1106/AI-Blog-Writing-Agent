
from nodes.reducer import reducer_node


# Dummy section content: no AI API calls required.
sample_content = """
Artificial intelligence is changing how modern systems process information
and solve problems. To understand these systems, it is important to examine
the underlying concepts, practical applications, technical challenges and
design considerations.

A successful implementation requires more than simply selecting a model.
Developers must understand the input data, processing pipeline, system
architecture and expected output. Each component has a specific role, and
the interaction between these components determines how the overall system
behaves.

For example, a practical application might collect information from users,
process that information using an appropriate algorithm and present the
results through an interface. During this process, developers must consider
accuracy, reliability, efficiency and maintainability.

Another important consideration is the quality of the available evidence.
Technical decisions should be based on reliable documentation, experiments
and research findings rather than unsupported assumptions. Relevant research
can help explain why a particular approach works and where its limitations
might appear.

However, even a well-designed system can encounter unexpected situations.
Input quality, computational constraints, implementation mistakes and
changing requirements can affect its performance. Developers should
therefore test their systems carefully and evaluate their limitations.

Understanding these foundations helps readers evaluate real-world
implementations and make informed technical decisions. It also provides
a useful starting point for exploring more advanced techniques, comparing
different approaches and designing reliable solutions.
"""


sections = []

for index in range(1, 7):

    sections.append({
        "index": index,
        "content": f"## Section {index}\n\n{sample_content} [1]"
    })


# Match the structure produced by the Orchestrator.
test_state = {
    "plan": {
        "title": "Test Blog",
        "audience": "Beginners",
        "blog_type": "technical_explainer",
        "tasks": [
    {
        "id": i,
        "target_words": 250,
        "requires_research": True,
        "requires_citations": True
    }
    for i in range(1, 7)
]
    },
    "completed_sections": sections,
    "sources": [
        "https://example.com/research"
    ]
}


# TEST 1: Valid blog.
result = reducer_node(test_state)

assert "## References" in result["final_blog"]
assert "https://example.com/research" in result["final_blog"]

print("\nTEST 1 PASSED: Valid blog assembled.")


# TEST 2: Invalid citation.
invalid_state = {
    **test_state,
    "completed_sections": [
        {
            **section,
            "content": section["content"].replace("[1]", "[2]")
        }
        for section in sections
    ]
}

try:
    reducer_node(invalid_state)
    raise AssertionError("Invalid citation was not detected!")

except ValueError as error:
    print("\nTEST 2 PASSED:", error)


# TEST 3: Empty section.
empty_state = {
    **test_state,
    "completed_sections": [
        *sections[:5],
        {
            "index": 6,
            "content": ""
        }
    ]
}

try:
    reducer_node(empty_state)
    raise AssertionError("Empty section was not detected!")

except ValueError as error:
    print("\nTEST 3 PASSED:", error)


# TEST 4: Missing required citation.
missing_citation_state = {
    **test_state,
    "completed_sections": [
        {
            **section,
            "content": section["content"].replace("[1]", "")
        }
        for section in sections
    ]
}

try:
    reducer_node(missing_citation_state)
    raise AssertionError("Missing required citation was not detected!")

except ValueError as error:
    print("\nTEST 4 PASSED:", error)


print("\nALL FOUR REDUCER VALIDATION TESTS PASSED!")
