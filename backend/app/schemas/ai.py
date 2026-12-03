from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from app.schemas.products import ProductOut


class ParsedQueryIntent(BaseModel):
    raw_query: str
    normalized_query: str
    keywords: List[str] = []
    detected_category: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    sort_hint: Optional[str] = None


class SearchResultItem(BaseModel):
    product: ProductOut
    relevance_score: float
    match_reasons: List[str] = []


class SearchResponse(BaseModel):
    mode: Literal["keyword_nl", "voice", "image"]
    intent: ParsedQueryIntent
    total_results: int
    results: List[SearchResultItem]
    detected_labels: List[str] = []


class VoiceSearchRequest(BaseModel):
    transcript: str = Field(..., min_length=1, max_length=300)
    language: Literal["en", "hi", "bn"] = "en"


class RecommendationItemOut(BaseModel):
    product: ProductOut
    score: float
    strategy: Literal["hybrid", "content_based", "collaborative", "popular_fallback", "budget_alternative"]
    reason: str


class RecommendationResponse(BaseModel):
    personalized: bool
    fallback_used: bool
    fallback_reason: Optional[str] = None
    items: List[RecommendationItemOut]


class InteractionCreateRequest(BaseModel):
    product_id: Optional[int] = None
    event_type: Literal["view", "click", "compare", "chat_recommend_click"]
    metadata_json: Dict[str, Any] = {}


class ChatSessionCreateRequest(BaseModel):
    title: Optional[str] = Field(default="Shopping Assistant", max_length=150)
    language: Literal["en", "hi", "bn"] = "en"


class ChatMessageCreateRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=1000)
    language: Optional[Literal["en", "hi", "bn"]] = None
    simulate_timeout: bool = False


class ChatProductLink(BaseModel):
    id: int
    title: str
    price: float
    url: str
    image_url: str


class ChatMessageOut(BaseModel):
    id: int
    session_id: int
    sender: str
    content: str
    intent: Optional[str] = None
    suggested_product_ids_json: List[int] = []
    suggested_products: List[ChatProductLink] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class ChatSessionOut(BaseModel):
    id: int
    user_id: Optional[int] = None
    title: str
    language: str
    escalated_to_human: bool
    created_at: datetime
    messages: List[ChatMessageOut] = []

    model_config = {"from_attributes": True}


class ChatReplyResponse(BaseModel):
    session_id: int
    escalated_to_human: bool
    fallback_used: bool
    user_message: ChatMessageOut
    assistant_message: ChatMessageOut
