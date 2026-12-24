
from nodes.orchestrator import orchestrator_node

state = {
    "topic": "Impact of AI on healthcare",
    "search_results": [
        {
            "content": "AI helps doctors with diagnosis, "
                       "medical imaging, drug discovery "
                       "and patient monitoring."
        }
    ]
}

result = orchestrator_node(state)

print("BLOG OUTLINE:")
for i, section in enumerate(result["sections"], 1):
    print(f"{i}. {section}")
