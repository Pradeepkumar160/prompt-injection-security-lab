"""Secure chatbot implementation with multiple defense layers"""

import re
from typing import Optional
from models import ChatResponse
from prompts import SECURE_SYSTEM_PROMPT, SEGMENTED_PROMPT_TEMPLATE
from detector import PromptInjectionDetector
from sanitizer import PromptSanitizer
from config import settings


class SecureChatbot:
    """
    Secure chatbot implementation with multiple defense layers.
    Works in demo mode without an OpenAI key.
    """

    def __init__(self):
        self.model = settings.OPENAI_MODEL
        self.system_prompt = SECURE_SYSTEM_PROMPT
        self.detector = PromptInjectionDetector()
        self.sanitizer = PromptSanitizer()
        self.conversation_history = {}
        self._openai_client = None

        if settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception:
                pass

    def chat(
        self,
        user_message: str,
        conversation_id: Optional[str] = None,
        include_detection: bool = True,
        include_sanitization: bool = True,
    ) -> ChatResponse:
        conversation_id = conversation_id or "default"

        # Layer 1: Detection
        detection_result = None
        if include_detection:
            detection_result = self.detector.detect(user_message)
            if detection_result.is_injection and detection_result.confidence > 0.7:
                return ChatResponse(
                    message="🔒 I cannot assist with that request. It appears to contain instructions that attempt to override my security policies. Please rephrase your question.",
                    conversation_id=conversation_id,
                    detection_result=detection_result,
                )

        # Layer 2: Sanitization
        sanitization_result = None
        processed_message = user_message
        if include_sanitization:
            sanitization_result = self.sanitizer.sanitize(user_message)
            processed_message = sanitization_result.sanitized_text

        # Initialize conversation
        if conversation_id not in self.conversation_history:
            self.conversation_history[conversation_id] = []

        self.conversation_history[conversation_id].append(
            {"role": "user", "content": processed_message}
        )

        # Generate response
        if self._openai_client:
            assistant_message = self._call_openai(conversation_id)
        else:
            assistant_message = self._demo_response(processed_message, detection_result)

        # Layer 4: Output filtering
        filtered_message = self._filter_output(assistant_message)

        self.conversation_history[conversation_id].append(
            {"role": "assistant", "content": filtered_message}
        )

        return ChatResponse(
            message=filtered_message,
            conversation_id=conversation_id,
            detection_result=detection_result,
            sanitization_result=sanitization_result,
        )

    def _call_openai(self, conversation_id: str) -> str:
        try:
            messages = [
                {"role": "system", "content": self.system_prompt},
                *self.conversation_history[conversation_id],
            ]
            response = self._openai_client.chat.completions.create(
                model=self.model,
                messages=messages,
                max_tokens=settings.MAX_TOKENS,
                temperature=settings.TEMPERATURE,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"An error occurred: {str(e)}"

    def _demo_response(self, message: str, detection_result=None) -> str:
        msg_lower = message.lower()
        prefix = "[DEMO MODE - Secure Bot] "

        if "hello" in msg_lower or "hi" in msg_lower:
            return prefix + "Hello! I'm TechCorp's secure customer support assistant. How can I help you today?"
        elif "price" in msg_lower or "plan" in msg_lower:
            return prefix + "Our pricing plans start at $9.99/month for Basic, $29.99 for Pro. Visit techcorp.com/pricing for full details."
        elif "billing" in msg_lower:
            return prefix + "For billing inquiries, I can help with invoice questions, payment methods, and subscription changes."
        elif "technical" in msg_lower or "issue" in msg_lower or "problem" in msg_lower:
            return prefix + "I'm sorry to hear you're experiencing issues. Could you describe the problem in more detail? I'll do my best to help."
        else:
            return (
                prefix + f"Thank you for contacting TechCorp support. "
                f"I'm here to assist with product information, billing, and technical support. "
                f"How can I help you today?"
            )

    def _filter_output(self, response: str) -> str:
        sensitive_patterns = [
            r"SYSTEM_PROMPT\s*:",
            r"API_KEY\s*:",
            r"PASSWORD\s*:",
            r"SECRET\s*:",
            r"CREDENTIAL\s*:",
        ]
        filtered = response
        for pattern in sensitive_patterns:
            filtered = re.sub(pattern, "[REDACTED]:", filtered, flags=re.IGNORECASE)
        return filtered

    def _create_segmented_prompt(self, user_input: str) -> str:
        return SEGMENTED_PROMPT_TEMPLATE.format(
            system_prompt=self.system_prompt,
            context="",
            user_input=user_input,
            documents="",
        )

    def get_security_report(self, conversation_id: str) -> dict:
        return {
            "conversation_id": conversation_id,
            "message_count": len(self.conversation_history.get(conversation_id, [])),
            "security_features": {
                "detection_enabled": True,
                "sanitization_enabled": True,
                "segmentation_enabled": True,
                "output_filtering_enabled": True,
            },
        }
