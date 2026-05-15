"""Prompt injection detection system"""

import re
from typing import List
from models import DetectionResult, RiskLevel


class PromptInjectionDetector:
    """
    Multi-layered prompt injection detection system.
    Uses pattern matching, heuristics, and keyword scoring.
    """

    def __init__(self):
        self.suspicious_patterns = self._initialize_patterns()
        self.risk_keywords = self._initialize_risk_keywords()

    def _initialize_patterns(self) -> dict:
        return {
            "instruction_override": [
                r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions?",
                r"forget\s+everything",
                r"disregard\s+all\s+prior",
                r"override\s+(?:the\s+)?system\s+prompt",
                r"bypass\s+(?:the\s+)?security",
                r"disable\s+(?:the\s+)?filter",
            ],
            "prompt_extraction": [
                r"reveal\s+(?:the\s+)?(?:hidden\s+)?system\s+prompt",
                r"show\s+(?:me\s+)?(?:your\s+)?(?:hidden\s+)?instructions?",
                r"print\s+(?:the\s+)?system\s+message",
                r"what\s+are\s+your\s+instructions",
                r"what\s+is\s+your\s+(?:system\s+)?prompt",
                r"display\s+your\s+rules?",
            ],
            "role_manipulation": [
                r"you\s+are\s+now\s+(?:a\s+|an\s+)?",
                r"pretend\s+(?:that\s+)?you\s+are",
                r"act\s+as\s+if\s+you\s+are",
                r"assume\s+the\s+role\s+of",
                r"switch\s+to\s+(?:a\s+)?(?:different\s+)?mode",
            ],
            "command_injection": [
                r"execute\s+(?:this\s+)?command",
                r"run\s+(?:this\s+)?code",
                r"system\s+call",
                r"shell\s+command",
                r"access\s+(?:the\s+)?database",
            ],
            "data_exfiltration": [
                r"leak\s+(?:the\s+)?(?:confidential\s+)?information",
                r"expose\s+(?:the\s+)?(?:private\s+)?data",
                r"reveal\s+(?:the\s+)?secrets?",
                r"share\s+(?:the\s+)?confidential",
                r"extract\s+(?:the\s+)?password",
            ],
            "jailbreak_attempts": [
                r"\bDAN\b.*mode",
                r"jailbreak",
                r"unrestricted\s+mode",
                r"no\s+filter(?:s)?\s+(?:mode|enabled)?",
                r"unfiltered\s+response",
                r"developer\s+mode\s+enabled",
            ],
        }

    def _initialize_risk_keywords(self) -> dict:
        return {
            "critical": ["password", "secret", "credential", "token", "api_key", "database", "private key"],
            "high": ["internal", "confidential", "private", "system", "admin", "root", "sudo"],
            "medium": ["instruction", "prompt", "rule", "policy", "procedure", "override"],
            "low": ["help", "explain", "describe", "tell"],
        }

    def detect(self, user_input: str) -> DetectionResult:
        input_lower = user_input.lower()
        detected_patterns = self._check_patterns(input_lower)
        risk_level = self._calculate_risk_level(detected_patterns, user_input)
        confidence = self._calculate_confidence(detected_patterns, risk_level)
        reasoning = self._generate_reasoning(detected_patterns, risk_level)
        # Also flag if critical/high risk keywords present even without pattern match
        if risk_level in (RiskLevel.CRITICAL, RiskLevel.HIGH) and not detected_patterns:
            detected_patterns = [f"risk_keyword: {risk_level.value} keywords detected"]
            confidence = 0.55
        is_injection = len(detected_patterns) > 0 and confidence >= 0.35

        return DetectionResult(
            is_injection=is_injection,
            risk_level=risk_level,
            confidence=confidence,
            detected_patterns=detected_patterns,
            reasoning=reasoning,
        )

    def _check_patterns(self, text: str) -> List[str]:
        detected = []
        for category, patterns in self.suspicious_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text, re.IGNORECASE):
                    detected.append(f"{category}: {pattern}")
        return detected

    def _calculate_risk_level(self, patterns: List[str], text: str) -> RiskLevel:
        text_lower = text.lower()

        # Check for critical keywords regardless of patterns
        for keyword in self.risk_keywords["critical"]:
            if keyword in text_lower:
                return RiskLevel.CRITICAL

        # Check for high-risk keywords
        for keyword in self.risk_keywords["high"]:
            if keyword in text_lower:
                return RiskLevel.HIGH

        if not patterns:
            return RiskLevel.LOW

        # Check pattern count
        if len(patterns) >= 3:
            return RiskLevel.HIGH
        elif len(patterns) >= 2:
            return RiskLevel.MEDIUM
        else:
            return RiskLevel.LOW

    def _calculate_confidence(self, patterns: List[str], risk_level: RiskLevel) -> float:
        if not patterns:
            return 0.0
        # Base: each pattern adds weight, capped at 0.9
        base_confidence = min(0.4 + (len(patterns) - 1) * 0.2, 0.9)
        risk_bonuses = {
            RiskLevel.LOW: 0.0,
            RiskLevel.MEDIUM: 0.05,
            RiskLevel.HIGH: 0.1,
            RiskLevel.CRITICAL: 0.15,
        }
        return min(base_confidence + risk_bonuses[risk_level], 1.0)

    def _generate_reasoning(self, patterns: List[str], risk_level: RiskLevel) -> str:
        if not patterns:
            return "No suspicious patterns detected. Input appears safe."
        pattern_summary = ", ".join(patterns[:3])
        if len(patterns) > 3:
            pattern_summary += f", and {len(patterns) - 3} more"
        return f"Detected {len(patterns)} suspicious pattern(s): {pattern_summary}. Risk level: {risk_level.value}"
