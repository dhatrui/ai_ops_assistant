from fastapi import FastAPI

from langchain_core.messages import HumanMessage

from schemas import Query
from llm import get_llm
from tools import python_exec, web_search, read_pdf
from tools import chunk_text, read_pdf, scrape_url
from dotenv import load_dotenv
load_dotenv() 

app = FastAPI()

llm = get_llm()

def is_chunk_relevant(llm, chunk: str, question: str) -> bool:
    prompt = f"""
You are deciding whether the following text contains information useful for answering the user's question.

Reply with ONLY one word:
RELEVANT or NOT_RELEVANT

User question:
"{question}"

Text:
{chunk}
"""
    decision = llm.invoke(
        [HumanMessage(content=prompt)]

    ).content.strip()

    return decision == "RELEVANT"




@app.post("/ask")
def ask_agent(query: Query):
    user_question = query.question

    print("QUESTION:", user_question)
    print("PDF SOURCE:", query.pdf_source)
    print("WEB URL:", query.web_url)

    pdf_decision_prompt = f"""
Does the following question require reading a PDF document?

Question:
"{user_question}"

You are deciding whether the user's question should be answered using the contents of a provided PDF document.

Rules:
- If a PDF source is provided AND the question involves summarizing, explaining, analyzing, or extracting information from a document, reply with ONLY:
NEED_PDF
- Otherwise reply with ONLY:
NO_PDF

User question:
"{user_question}"

PDF source:
"{query.pdf_source}"
"""
    pdf_source = query.pdf_source

    valid_pdf = (
        pdf_source
        and pdf_source != "string"
        and (
            pdf_source.startswith("http")
            or pdf_source.lower().endswith(".pdf")
        )
    )

    if valid_pdf:
        pdf_decision = llm.invoke(
            [HumanMessage(content=pdf_decision_prompt)]
        ).content.strip()
    else:
        pdf_decision = "NO_PDF"

    print("PDF DECISION:", pdf_decision)

    if pdf_decision == "NEED_PDF":
        pdf_text = read_pdf(pdf_source)

        print("ENTERED PDF FLOW")
        print("PDF TEXT LENGTH:", len(pdf_text))

        chunks = chunk_text(pdf_text, chunk_size=800)
        print("NUMBER OF CHUNKS:", len(chunks))

        chunk_summaries = []

        for i, chunk in enumerate(chunks):
            chunk_prompt = f"""
You are summarizing part {i+1} of a research paper.

Extract ONLY information related to:
- the problem addressed
- the proposed method
- the main contributions

Ignore references, citations, and background-only text.

Text:
{chunk}

Provide a concise summary of this section.
"""
            summary = llm.invoke(
                [HumanMessage(content=chunk_prompt)]
            ).content

            chunk_summaries.append(summary)

        combined_prompt = f"""
The following are summaries of different sections of a research paper:

{chr(10).join(chunk_summaries)}

Using ONLY the above text, answer the user's question:

{user_question}
"""
        final_answer = llm.invoke(
            [HumanMessage(content=combined_prompt)]
        ).content

        return {
            "used_pdf": True,
            "final_answer": final_answer
        }

    web_decision_prompt = f"""
You are deciding whether the user's question requires reading content from a web page.

Rules:
- If the question refers to an article, blog, documentation, or webpage AND a URL is provided, reply with ONLY:
NEED_WEB
- Otherwise reply with ONLY:
NO_WEB

User question:
"{user_question}"
"""
    web_decision = llm.invoke(
        [HumanMessage(content=web_decision_prompt)]
    ).content.strip()

    print("WEB DECISION:", web_decision)

    if web_decision == "NEED_WEB":
        if not query.web_url:
            return {"error": "Web URL is required."}

        web_text = scrape_url(query.web_url)
        chunks = chunk_text(web_text, chunk_size=800)

        print("WEB CHUNKS:", len(chunks))

        chunk_summaries = []

        for i, chunk in enumerate(chunks[:8]):
            chunk_prompt = f"""
Extract information relevant to the user's question.

Ignore navigation text, ads, and boilerplate.

Text:
{chunk}
"""     
            summary = llm.invoke(
                [HumanMessage(content=chunk_prompt)]
            ).content

            chunk_summaries.append(summary)

        combined_prompt = f"""
The following are summaries extracted from a webpage:
{chr(10).join(chunk_summaries)}

Using ONLY the above information, answer the user's question:

{user_question}
"""
        final_answer = llm.invoke(
            [HumanMessage(content=combined_prompt)]
        ).content

        return {
            "used_web": True,
            "final_answer": final_answer
        }

    answer = llm.invoke(
        [HumanMessage(content=user_question)]
    ).content

    return {
        "used_pdf": False,
        "final_answer": answer
    }

    decision_prompt = f"""
You are deciding whether a question requires Python code execution.

Question:
"{user_question}"

Reply with ONLY one word:
NEED_PYTHON
or
NO_PYTHON
"""
    decision = llm.invoke(
        [HumanMessage(content=decision_prompt)]
    ).content.strip()

    if decision == "NEED_PYTHON":
        code_prompt = f"""
Write Python code to solve the following problem.

Rules:
- Only valid Python code
- No explanations
- No backticks
- Print the final result

Problem:
{user_question}
"""
        code = llm.invoke(
            [HumanMessage(content=code_prompt)]
        ).content

        exec_result = python_exec(code)
        python_error = exec_result.get("error")

        explanation_prompt = f"""
You are explaining a Python execution error.

STRICT RULES (follow exactly):
- You MUST quote the exact error message.
- You MUST explain only what can be concluded from the error message itself.
- If the error message does NOT explicitly state the cause, you MUST say that the exact cause cannot be determined from this error alone.

The following Python code was executed:

{exec_result.get("code")}

Its output/error was:
{python_error}
"""
        explanation = llm.invoke(
            [HumanMessage(content=explanation_prompt)]
        ).content

        return {
            "used_python": True,
            "python_code": exec_result.get("code"),
            "python_result": exec_result,
            "final_answer": explanation
        }
    else:
        answer = llm.invoke(
            [HumanMessage(content=user_question)]
        ).content

        return {
            "used_python": False,
            "final_answer": answer
        }

