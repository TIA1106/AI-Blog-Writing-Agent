
from graph import app

result = app.invoke({
    "topic": "Impact of AI on healthcare"
})

print("\n========== FINAL BLOG ==========\n")
print(result["final_blog"])

print("\n========== SOURCES ==========\n")

for source in result.get("sources", []):
    print(source)
