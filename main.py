
from graph import app


def generate_blog(topic: str):

    if not topic or not topic.strip():
        raise ValueError("Please enter a valid blog topic.")

    result = app.invoke({
        "topic": topic.strip()
    })

    return result["final_blog"]


if __name__ == "__main__":

    topic = input("\nEnter your blog topic: ").strip()

    try:
        blog = generate_blog(topic)

        print("\n========== GENERATED BLOG ==========\n")
        print(blog)

        # Save the generated blog
        with open("generated_blog.md", "w", encoding="utf-8") as file:
            file.write(blog)

        print("\nBlog saved as generated_blog.md")

    except Exception as error:
        print(f"\nBlog generation failed: {error}")
