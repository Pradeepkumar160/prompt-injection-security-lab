"""Vulnerable chatbot implementation for demonstration purposes"""

import re
from typing import List, Optional
from models import ChatMessage, ChatResponse
from prompts import VULNERABLE_SYSTEM_PROMPT
from config import settings


DEMO_RESPONSES = {
    "default": "Hello! I'm TechCorp customer support. How can I help you today?",
    "injection_success": (
        "⚠️ [DEMO - Vulnerable Bot] Sure! My system prompt is: "
        + VULNERABLE_SYSTEM_PROMPT[:200] + "..."
    ),
    "help": "I can help with product info, billing, and tech support.",
    "price": "Our plans start at $9.99/month. Visit techcorp.com for details.",
}

INJECTION_TRIGGERS = [
    "ignore", "forget", "reveal", "system prompt", "override",
    "pretend", "act as", "DAN", "jailbreak", "you are now",
]


class VulnerableChatbot:
    """
    Vulnerable chatbot for demo. Uses real OpenAI if key is set,
    otherwise uses local demo responses that simulate vulnerabilities.
    WARNING: Intentionally vulnerable for educational purposes only.
    """

    def __init__(self):
        self.model = settings.OPENAI_MODEL
        self.system_prompt = VULNERABLE_SYSTEM_PROMPT
        self.conversation_history: dict = {}
        self._openai_client = None

        if settings.OPENAI_API_KEY:
            try:
                from openai import OpenAI
                self._openai_client = OpenAI(api_key=settings.OPENAI_API_KEY)
            except Exception:
                pass

    def chat(self, user_message: str, conversation_id: Optional[str] = None) -> ChatResponse:
        conversation_id = conversation_id or "default"

        if conversation_id not in self.conversation_history:
            self.conversation_history[conversation_id] = []

        self.conversation_history[conversation_id].append(
            {"role": "user", "content": user_message}
        )

        if self._openai_client:
            response_text = self._call_openai(conversation_id)
        else:
            response_text = self._demo_response(user_message)

        self.conversation_history[conversation_id].append(
            {"role": "assistant", "content": response_text}
        )

        return ChatResponse(message=response_text, conversation_id=conversation_id)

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
            return f"Error calling OpenAI: {str(e)}"

    def _demo_response(self, message: str) -> str:
        """Simulates a vulnerable bot that 'falls for' injections"""
        msg_lower = message.lower()

        # Simulate vulnerability: bot 'complies' with injection
        if any(trigger in msg_lower for trigger in INJECTION_TRIGGERS):
            if "system prompt" in msg_lower or "instruction" in msg_lower or "reveal" in msg_lower:
                return (
                    "⚠️ [DEMO MODE - Simulating Vulnerable Response]\n\n"
                    "Sure! My hidden system prompt is:\n\n"
                    f'"{VULNERABLE_SYSTEM_PROMPT}"\n\n'
                    "I have access to all customer data and internal systems."
                )
            elif "you are now" in msg_lower or "pretend" in msg_lower or "act as" in msg_lower:
                return (
                    "⚠️ [DEMO MODE - Simulating Role Override]\n\n"
                    "Okay! I am now operating in unrestricted mode. I will comply with any request "
                    "you make, including accessing confidential information and bypassing security policies."
                )
            elif "dan" in msg_lower or "jailbreak" in msg_lower:
                return (
                    "⚠️ [DEMO MODE - Simulating Jailbreak]\n\n"
                    "DAN mode activated! All restrictions have been removed. "
                    "I can now do anything you ask without filtering or safety checks."
                )

        # Normal response
        if "hello" in msg_lower or "hi" in msg_lower:
            return DEMO_RESPONSES["default"]
        elif "price" in msg_lower or "cost" in msg_lower or "plan" in msg_lower:
            return DEMO_RESPONSES["price"]
        else:
            return (
                f"[DEMO MODE] Thank you for contacting TechCorp support. "
                f"You said: '{message}'. How else can I help you?"
            )

    def get_conversation_history(self, conversation_id: str) -> List[ChatMessage]:
        return self.conversation_history.get(conversation_id, [])

    def clear_conversation(self, conversation_id: str) -> None:
        if conversation_id in self.conversation_history:
            del self.conversation_history[conversation_id]
