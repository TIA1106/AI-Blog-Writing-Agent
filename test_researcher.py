
from nodes.researcher import researcher_node

state = {
    "topic": "Impact of AI on healthcare"
}

result = researcher_node(state)

print("SEARCH RESULTS:")
for item in result["search_results"]:
    print(item["title"])
    print(item["content"][:200])
    print()

print("SOURCES:")
for source in result["sources"]:
    print(source)
