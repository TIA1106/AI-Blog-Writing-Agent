
from nodes.worker import worker_node

state = {
    "topic": "Impact of AI on healthcare",

    "section": "AI in Medical Diagnosis",

    "search_results": [
        {
            "content": "AI helps doctors analyse medical images, "
                       "detect diseases and improve diagnostic "
                       "accuracy."
        }
    ]
}

result = worker_node(state)

print("\nGENERATED SECTION:\n")
print(result["completed_sections"][0])
