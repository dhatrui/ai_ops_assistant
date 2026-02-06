import io
import contextlib
from langchain_community.tools import DuckDuckGoSearchRun
import pdfplumber
import requests
import tempfile
import os
from bs4 import BeautifulSoup 



def web_search(query: str) -> str:
    """
    Takes a search query as input and returns the search results as a string.
    """
    try:
        search = DuckDuckGoSearchRun()
        return search.run(query)
    except Exception as e:
        return f"Search failed: {str(e)}"



def python_exec(code: str) -> dict:
    """
    Executes Python code and returns both the code and its output/error.
    """
    output_buffer = io.StringIO()
    print(repr(code))

    try:
        with contextlib.redirect_stdout(output_buffer):
            exec(code, {})
        return {
            "code": code,
            "output": output_buffer.getvalue()
        }
    except Exception as e:
        return {
            "code": code,
            "error": str(e)
        }

def read_pdf(source:str) ->str:
    """
    Reads a PDF from a local path or URL and returns extracted text.
    """
    temp_file = None

    try:
        if source.startswith("http"):
            response = requests.get(source)
            response.raise_for_status()

            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
            temp_file.write(response.content)
            temp_file.close()
            pdf_path = temp_file.name

        else:
            pdf_path = source

        text = ""

        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text += page_text + "\n"

        return text.strip()
    
    finally:
        if temp_file:
            os.unlink(temp_file.name)

def chunk_text(text:str, chunk_size: int=1000) -> list[str]:
    """
    Splits text into chunks of approximately `chunk_size` words.

    """

    words = text.split()
    chunks = []

    for i in range (0,len(words),chunk_size):
        chunk = " ".join(words[i:i + chunk_size])
        chunks.append(chunk)

    return chunks

def scrape_url(url: str) ->str:
    """
    Fetches a webpage and extracts clean visible text.
    """
    response = requests.get(
        url,
        headers={"User-Agent": "Mozilla/5.0"},
        timeout=10
    )
    response.raise_for_status()

    soup= BeautifulSoup(response.text,"html.parser")

    for tag in soup(["script", "style", "nav", "footer","header","aside"]):
        tag.decompose()

    text = soup.get_text(separator="\n")

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return "\n".join(lines)

