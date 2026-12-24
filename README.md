# AI Blog Writing Agent

An AI-powered blog writing application that turns a topic into a structured, multi-section blog post. It uses LangGraph to coordinate topic routing, research, planning, parallel section writing, validation, and final assembly through a Streamlit interface.

## Features

- **Topic-independent writing:** Supports subjects such as technology, relationships, psychology, business, history, culture, lifestyle, and science.
- **Research routing:** Determines whether a topic needs external research.
- **Dynamic research strategy:** Creates a topic-specific research focus, source preferences, search query, and research questions.
- **Web research:** Uses Tavily to retrieve sources when research is required.
- **Structured planning:** Generates a six-section outline with audience, tone, article type, section goals, and writing requirements.
- **Parallel writing:** Uses LangGraph workers to write planned sections concurrently.
- **Validation and assembly:** Checks section completeness, word-count requirements, and citation-reference validity before assembling the article.
- **Streamlit interface:** Run the workflow through a browser-based application.
- **Exports:** Download generated blogs as PDF or Markdown.

## Workflow

```text
Topic
  |
  v
Router
  |
  +---- Research not needed ----------------------+
  |                                               |
  v                                               |
Research Strategy                                 |
  |                                               |
  v                                               |
Researcher (Tavily)                               |
  |                                               |
  +--------------------+--------------------------+
                       |
                       v
                  Orchestrator
                (six-section plan)
                       |
                       v
                Parallel Workers
                 (write sections)
                       |
                       v
                    Reducer
             (validate and assemble)
                       |
                       v
                   Final Blog
                (PDF / Markdown)
```

## Tech Stack

- Python
- Streamlit
- LangGraph
- LangChain Google GenAI
- Google Gemini
- Tavily Search API
- ReportLab (PDF generation)

## Project Structure

```text
AI-Blog-Writing-Agent/
├── app.py
├── graph.py
├── main.py
├── state.py
├── requirements.txt
├── nodes/
│   ├── router.py
│   ├── research_strategy.py
│   ├── researcher.py
│   ├── orchestrator.py
│   ├── worker.py
│   ├── reducer.py
│   ├── image_generator.py
│   └── image_jobs.py
├── generated_images/
└── test_*.py
```

## Setup

### 1. Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd AI-Blog-Writing-Agent
```

### 2. Create and activate a virtual environment

**Windows PowerShell**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
py -m pip install -r requirements.txt
```

On macOS / Linux, use `python -m pip install -r requirements.txt`.

### 4. Configure API keys

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Only the Google Gemini key and Tavily key are required by the current core workflow. Keep real credentials private. Never commit `.env` to GitHub.

### 5. Run the application

```powershell
py -m streamlit run app.py
```

Open the local URL printed by Streamlit, usually `http://localhost:8501`.

## How It Works

1. **Router:** Decides whether the topic requires external research.
2. **Research Strategy:** Builds a topic-specific research approach and search query.
3. **Researcher:** Retrieves and prepares web sources through Tavily.
4. **Orchestrator:** Creates the six-section blog plan and defines the audience, tone, and section requirements.
5. **Workers:** Generate the planned sections in parallel using Gemini and the available research context.
6. **Reducer:** Validates the generated sections and assembles the final blog.

## Validation

Run the reducer validation tests:

```powershell
py test_reducer_validation.py
```

Check syntax for the main workflow:

```powershell
py -m py_compile state.py graph.py main.py nodes/router.py nodes/research_strategy.py nodes/researcher.py nodes/orchestrator.py nodes/worker.py nodes/reducer.py
```

## Current Limitations

- Search results may include secondary or low-quality sources; retrieval does not guarantee that every source is authoritative.
- Citation validation checks reference validity and completeness, but does not guarantee that every citation fully supports its associated claim.
- Generated content should be reviewed and fact-checked before publication.
- The current core workflow focuses on text generation and document export; image generation is not presented as a completed end-to-end feature.

## Project Status

**Working MVP.** Topic-aware research, structured planning, parallel writing, validation, the Streamlit workflow, and PDF/Markdown export are implemented. Improving source credibility and semantic citation verification are future areas of work.

---

Built to explore multi-agent workflows, retrieval-augmented generation, and structured AI content creation.
