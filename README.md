# AI Operations Assistant

An AI-powered assistant that accepts natural language tasks, decides which tools to use, and returns structured answers.

## Features
- Natural language task handling
- PDF document analysis
- Web scraping
- Python code execution
- Local LLM usage via Ollama
- FastAPI backend

## Tech Stack
- Python
- FastAPI
- LangChain
- Ollama
- Requests, BeautifulSoup
- pdfplumber

## Running Locally

```bash
pip install -r requirements.txt
uvicorn main:app --reload 