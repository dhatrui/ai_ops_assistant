from pydantic import BaseModel
from typing import Optional 

class Query(BaseModel):
    question: str
    pdf_source: Optional[str] = None
    web_url: Optional[str] = None