# 📊 Market Research Crew

An AI-powered market research platform that orchestrates **five specialised agents** to produce a comprehensive, investor-ready report for any product idea — all from a single prompt.

Built with [CrewAI](https://crewai.com) and served through a [Streamlit](https://streamlit.io) frontend.

---

## What It Does

Enter a product idea (e.g. *"AI-powered financial planning app for millennials"*) and the crew will autonomously:

| Agent | Responsibility |
|---|---|
| 🔍 **Market Research Specialist** | Market sizing (TAM/SAM/SOM), growth trends, regulatory landscape, technology readiness |
| ⚔️ **Competitive Intelligence Analyst** | Competitor identification, feature comparison matrix, positioning gaps |
| 👥 **Customer Insights Researcher** | Customer segmentation, detailed personas, pain-point analysis, acquisition channels |
| 🎯 **Product Strategy Advisor** | MVP feature prioritisation, differentiation strategy, technical feasibility, 12-month roadmap |
| 📈 **Business Analyst** | Pricing strategy, revenue projections, go-to-market plan, risk analysis, Go / No-Go recommendation |

Each agent builds on the work of the previous ones, producing a final **3 000–4 000 word business report** ready to present to investors or leadership.

---

## Project Structure

```
market_research_crew/
├── app.py                          # Streamlit frontend
├── pyproject.toml                  # Dependencies & project metadata
├── .env                            # API keys (create this yourself)
├── knowledge/
│   └── user_preference.txt         # Optional user context for agents
├── src/
│   └── market_research_crew/
│       ├── crew.py                 # Crew definition — agents, tasks, tools
│       ├── main.py                 # CLI entry point
│       └── config/
│           ├── agents.yaml         # Agent roles, goals & backstories
│           └── tasks.yaml          # Task descriptions & expected outputs
└── tests/
```

---

## Prerequisites

- **Python** ≥ 3.10, < 3.14
- A **Google Gemini** or **OpenAI** API key (depending on your LLM choice)
- A **Serper** API key (for the web-search tool)

---

## Setup

### 1. Clone the repository

```bash
git clone <repo-url>
cd market_research_crew
```

### 2. Create a virtual environment & install dependencies

**Using CrewAI (recommended):**

```bash
pip install crewai
crewai install
```

This automatically creates a `.venv` virtual environment, locks all dependencies, and installs them.

**Or manually with pip:**

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate

pip install -e .
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your-google-api-key        # For Gemini models
SERPER_API_KEY=your-serper-api-key        # For web search
# OPENAI_API_KEY=your-openai-key          # If using OpenAI instead
```

---

## Running

### Streamlit UI (recommended)

```bash
streamlit run app.py
```

Opens a web app where you can type a product idea, launch the crew, and view/download the generated report.

### CLI

```bash
crewai run
```

Runs the crew with the default product idea defined in `src/market_research_crew/main.py`.

---

## Configuration

| File | Purpose |
|---|---|
| `config/agents.yaml` | Edit agent roles, goals and backstories |
| `config/tasks.yaml` | Edit task descriptions, context chains and expected outputs |
| `crew.py` | Add/remove agents or tasks, change tools, adjust the process (sequential / hierarchical) |
| `main.py` | Change the default product idea for CLI runs |

---

## Tech Stack

- **[CrewAI](https://docs.crewai.com)** — multi-agent orchestration framework
- **[Streamlit](https://streamlit.io)** — interactive web frontend
- **[Serper](https://serper.dev)** — Google search API for real-time web research
- **Selenium** — web scraping for deeper competitor analysis

---

## License

This project is for educational and personal use. See the repository for licence details.
