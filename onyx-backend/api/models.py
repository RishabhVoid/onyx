from typing import List, Optional
from pydantic import BaseModel, Field

class JobStatus(BaseModel):
    job_id: str
    project_id: str
    filename: str
    status: str
    chunks: int = 0
    error: Optional[str] = None
    started_at: float = 0.0
    finished_at: Optional[float] = None

class IngestRequest(BaseModel):
    project_id: str
    user_id: str
    sources: List[str]

class QueryRequest(BaseModel):
    project_id: str
    query: str
    top_k: int = 5

class AnswerRequest(BaseModel):
    project_id: str
    query: str
    top_k: int = 5
    system_prompt: Optional[str] = None
    history: List[dict] = Field(default_factory=list)

class CreateProjectRequest(BaseModel):
    user_id: str = "default_user"
