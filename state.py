
from typing import Annotated, NotRequired, TypedDict
import operator


class BlogTask(TypedDict):
    id: int
    title: str
    goal: str
    bullets: list[str]
    target_words: int
    requires_research: bool
    requires_citations: bool
    requires_code: bool


class BlogPlan(TypedDict):
    title: str
    audience: str
    tone: str
    blog_type: str
    tasks: list[BlogTask]


class BlogState(TypedDict):
    topic: str

    research_needed: NotRequired[bool]
    research_strategy: NotRequired[dict]
    search_results: NotRequired[list[dict]]
    sources: NotRequired[list[str]]

    plan: NotRequired[BlogPlan]

    completed_sections: Annotated[list[dict], operator.add]

    final_blog: NotRequired[str]


class WorkerState(TypedDict):
    topic: str
    task: BlogTask
    search_results: NotRequired[list[dict]]
