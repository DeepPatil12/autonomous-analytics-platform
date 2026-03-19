"""
Pydantic schemas for the Storyline API.
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class StoryNode(BaseModel):
    position:    int
    type:        str                    # metric | trend | anomaly | etc.
    title:       str
    value:       str
    detail:      str
    score:       float
    severity:    str                    # critical | high | medium | low
    narration:   str                    # LLM-generated 1-sentence narrative


class StorylineResponse(BaseModel):
    session_id:       str
    filename:         str
    headline:         str               # LLM-generated 1-line summary
    narrative_intro:  str               # LLM-generated opening paragraph
    nodes:            List[StoryNode]
    narrative_outro:  str               # LLM-generated closing paragraph
    total_nodes:      int
    generated_at:     str


class StorylineRequest(BaseModel):
    session_id:   str
    analysis_id:  Optional[str] = None
    max_nodes:    int = Field(default=7, ge=3, le=10)
