import re
import random

# Common greetings and chitchat patterns
GREETINGS_PATTERNS = [
    r"^(hi|hello|hey|greetings|good morning|good afternoon|good evening)\b",
    r"^how are you",
    r"^who are you",
    r"^what are you",
    r"^thanks|thank you",
    r"^(ok|okay|sure|cool|great|nice|good|perfect|awesome|yeah)\b",
]

# Simple static responses to avoid LLM overhead for basic chitchat
RESPONSES = {
    "hello": [
        "Hello! How can I help you with Hybrid RAG Assistant today?",
        "Hi there! Im ready to assist with any Hybrid RAG Assistant questions.",
        "Greetings! What can I do for you?"
    ],
    "identity": [
        "I am the Hybrid RAG Assistant interactive assistant. I can help with sales, technical support, and product information."
    ],
    "status": [
        "I'm functioning perfectly and ready to help! What do you need to know about Hybrid RAG Assistant?"
    ],
    "thanks": [
        "You're welcome!",
        "Happy to help!"
    ],
    "acknowledgment": [
        "Is there anything else I can help you with?",
        "Let me know if you have more questions!",
        "Great! What else can I do for you?"
    ]
}

def is_greeting(text: str) -> bool:
    """
    Check if the input text is a simple greeting or chitchat.
    """
    text = text.lower().strip()
    
    # Check if it matches any pattern
    for pattern in GREETINGS_PATTERNS:
        if re.search(pattern, text):
            # Ensure it's not a complex query starting with a greeting
            # e.g., "Hi, why is the machine failing?" should NOT be intercepted.
            # Heuristic: If it's short (under 20 chars), it's likely just a greeting.
            if len(text) < 60: 
                return True
            
    return False

def get_greeting_response(text: str) -> str:
    """
    Return a pre-canned response for the greeting.
    """
    text = text.lower().strip()
    
    if re.search(r"how are you", text):
        return random.choice(RESPONSES["status"])
    if re.search(r"who are you|what are you", text):
        return random.choice(RESPONSES["identity"])
    if re.search(r"thanks|thank you", text):
        return random.choice(RESPONSES["thanks"])
    if re.search(r"^(ok|okay|sure|cool|great|nice|good|perfect|awesome|yeah)\b", text):
        return random.choice(RESPONSES["acknowledgment"])
        
    # Default to generic hello
    return random.choice(RESPONSES["hello"])
