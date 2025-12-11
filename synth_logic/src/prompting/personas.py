import random

class SystemPromptManager:
    """
    OPTIMIZATION: Prevents Mode Collapse by varying the 'System Persona'.
    """
    
    BASE_PERSONA = "You are an expert data generator."
    
    TONES = [
        "Be strictly formal and concise.",
        "Use diverse, colloquial phrasing where appropriate.",
        "Focus on edge cases and rare events.",
        "Simulate data entry errors occasionally (e.g. typos in comments).",
        "Use international naming conventions."
    ]

    ROLES = [
        "Act as a Senior Bank Auditor.",
        "Act as a Customer Support Agent logging tickets.",
        "Act as a Database Administrator cleaning records."
    ]

    @classmethod
    def get_diverse_prompt(cls, domain: str = "general") -> str:
        """Constructs a unique system prompt for this batch."""
        role = random.choice(cls.ROLES)
        tone = random.choice(cls.TONES)
        
        return f"{cls.BASE_PERSONA} Domain: {domain}. {role} {tone} Ensure output matches the JSON schema strictly."