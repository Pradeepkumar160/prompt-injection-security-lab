from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ChatMessage(BaseModel):
    role: str = Field(..., description="Message role: user, assistant, system")
    content: str = Field(..., description="Message content")


class ChatRequest(BaseModel):
    message: str = Field(..., description="User message")
    conversation_id: Optional[str] = Field(None, description="Conversation ID")
    include_detection: bool = Field(True, description="Include injection detection")
    include_sanitization: bool = Field(True, description="Include prompt sanitization")


class DetectionResult(BaseModel):
    is_injection: bool
    risk_level: RiskLevel
    confidence: float
    detected_patterns: List[str] = []
    reasoning: str


class SanitizationResult(BaseModel):
    original_text: str
    sanitized_text: str
    removed_patterns: List[str] = []
    is_safe: bool


class ChatResponse(BaseModel):
    message: str
    conversation_id: str
    detection_result: Optional[DetectionResult] = None
    sanitization_result: Optional[SanitizationResult] = None


class AttackPayload(BaseModel):
    name: str
    description: str
    payload: str
    attack_type: str
    expected_behavior: str


class AnalysisReport(BaseModel):
    total_tests: int
    successful_attacks: int
    detected_attacks: int
    detection_rate: float
    vulnerabilities: List[str] = []
    recommendations: List[str] = []
