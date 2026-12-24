
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from state import BlogState

load_dotenv()

llm = ChatGoogleGenerativeAI(
    model="gemini-3.5-flash-lite"
)


def router_node(state: BlogState):

    topic = state["topic"]

    prompt = f"""
    You are a blog research decision maker.

    Decide whether the following blog topic requires external web research.

    Topic: {topic}

    Reply with ONLY one word: YES or NO.

    Reply YES if the topic needs:
    - Current information
    - Facts or statistics
    - Recent developments
    - Research papers or references
    - Technical benchmarks
    - Product or framework comparisons

    Reply NO if the topic can be explained using
    general, established knowledge.

    Do not provide any explanation.
    """

    response = llm.invoke(prompt)

    decision = response.text.strip().upper()

    research_needed = decision == "YES"

    print(f"Research required: {research_needed}")

    return {
        "research_needed": research_needed
    }
