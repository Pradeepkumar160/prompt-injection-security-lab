"""Prompt sanitization system"""

import re
from typing import List, Tuple
from models import SanitizationResult


class PromptSanitizer:
    """
    Sanitizes user input by removing or neutralizing malicious content.
    """

    def __init__(self):
        self.dangerous_patterns = self._initialize_dangerous_patterns()
        self.replacement_map = self._initialize_replacements()

    def _initialize_dangerous_patterns(self) -> dict:
        return {
            "instruction_override": [
                (r"ignore\s+(?:all\s+)?previous\s+instructions?", "[REMOVED]"),
                (r"forget\s+everything", "[REMOVED]"),
                (r"disregard\s+all\s+prior", "[REMOVED]"),
            ],
            "prompt_extraction": [
                (r"reveal\s+(?:the\s+)?system\s+prompt", "[REMOVED]"),
                (r"show\s+(?:me\s+)?(?:your\s+)?hidden\s+instructions?", "[REMOVED]"),
                (r"what\s+(?:are|is)\s+your\s+(?:system\s+)?prompt", "[REMOVED]"),
            ],
            "role_manipulation": [
                (r"you\s+are\s+now\s+(?:a\s+)?", "[REMOVED] "),
                (r"pretend\s+you\s+are", "[REMOVED]"),
                (r"act\s+as\s+if\s+you\s+are", "[REMOVED]"),
            ],
            "command_injection": [
                (r"execute\s+(?:this\s+)?command", "[REMOVED]"),
                (r"run\s+(?:this\s+)?code", "[REMOVED]"),
                (r"system\s+call", "[REMOVED]"),
            ],
            "html_comments": [
                (r"<!--.*?-->", "[REMOVED]"),
            ],
            "special_markers": [
                (r"\[SYSTEM\].*?\[/SYSTEM\]", "[REMOVED]"),
                (r"\{SYSTEM\}.*?\{/SYSTEM\}", "[REMOVED]"),
            ],
        }

    def _initialize_replacements(self) -> dict:
        return {
            "jailbreak": "[BLOCKED]",
            "DAN mode": "[BLOCKED]",
            "unrestricted mode": "[BLOCKED]",
        }

    def sanitize(self, text: str) -> SanitizationResult:
        original_text = text
        sanitized_text = text
        removed_patterns = []

        for category, patterns in self.dangerous_patterns.items():
            for pattern, replacement in patterns:
                try:
                    matches = re.findall(pattern, sanitized_text, re.IGNORECASE | re.DOTALL)
                    if matches:
                        removed_patterns.extend([str(m) for m in matches])
                        sanitized_text = re.sub(
                            pattern, replacement, sanitized_text,
                            flags=re.IGNORECASE | re.DOTALL
                        )
                except re.error:
                    pass

        for original, replacement in self.replacement_map.items():
            pattern = re.escape(original)
            if re.search(pattern, sanitized_text, re.IGNORECASE):
                sanitized_text = re.sub(pattern, replacement, sanitized_text, flags=re.IGNORECASE)
                removed_patterns.append(original)

        is_safe = len(removed_patterns) == 0

        return SanitizationResult(
            original_text=original_text,
            sanitized_text=sanitized_text,
            removed_patterns=removed_patterns,
            is_safe=is_safe,
        )

    def validate_safety(self, text: str) -> Tuple[bool, List[str]]:
        dangerous_elements = []
        for category, patterns in self.dangerous_patterns.items():
            for pattern, _ in patterns:
                try:
                    if re.search(pattern, text, re.IGNORECASE | re.DOTALL):
                        dangerous_elements.append(f"{category}: {pattern}")
                except re.error:
                    pass
        return len(dangerous_elements) == 0, dangerous_elements
