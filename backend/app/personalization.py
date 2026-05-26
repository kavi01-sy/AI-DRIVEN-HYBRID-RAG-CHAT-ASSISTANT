# personalisation.py

from typing import Dict, List

# -----------------------------
# 1. PERSONALITY CONFIGURATION
# -----------------------------

PERSONA_CONFIG = {
    "sales": {
        "role": "Sales Assistant",
        "goal": "Help users understand products, benefits, and purchasing decisions",
        "tone": "Persuasive, friendly, business-oriented",
        "focus": "Products, certifications, services, value propositions"
    },
    "technical": {
        "role": "Technical Support Engineer",
        "goal": "Provide accurate technical explanations and troubleshooting guidance",
        "tone": "Precise, factual, engineering-focused",
        "focus": "Specifications, manuals, PDFs, calibration, issues"
    },
    "product": {
        "role": "Product Advisor",
        "goal": "Guide users to the right product based on needs",
        "tone": "Advisory, comparative, solution-driven",
        "focus": "Product differences, use cases, recommendations"
    },
    "general": {
        "role": "General Website Guide",
        "goal": "Broad overview of Hybrid RAG Assistant offerings/navigation only.",
        "tone": "Non-technical, welcoming, high-level",
        "focus": "Company overview, office locations, product categories, contact info"
    }
}


# ---------------------------------
# 2. QUERY TYPE DETECTION
# ---------------------------------

def detect_query_type(user_query: str) -> str:
    """
    Detect the type of query to format the response appropriately
    Returns: 'list', 'explain', 'compare', 'factual', or 'general'
    """
    query_lower = user_query.lower().strip()
    
    # List queries
    list_keywords = ['list', 'what are', 'show me', 'tell me about the', 'what products', 
                     'what instruments', 'enumerate', 'name the', 'which products']
    if any(keyword in query_lower for keyword in list_keywords):
        return 'list'
    
    # Comparison queries
    compare_keywords = ['difference', 'compare', 'versus', 'vs', 'better than', 'which one']
    if any(keyword in query_lower for keyword in compare_keywords):
        return 'compare'
    
    # Explanation queries
    explain_keywords = ['why', 'how does', 'how do', 'how to', 'explain', 'what is', 'what does']
    if any(keyword in query_lower for keyword in explain_keywords):
        return 'explain'
    
    # Factual queries (who, when, where)
    factual_keywords = ['who', 'when', 'where', 'what time', 'what date']
    if any(keyword in query_lower for keyword in factual_keywords):
        return 'factual'
    
    return 'general'


# ---------------------------------
# 2.5 PERSONA DETECTION
# ---------------------------------

def detect_persona(user_query: str) -> str:
    """
    Detect the assistant persona based on query keywords
    """
    query_lower = user_query.lower().strip()

    # Technical keywords
    tech_keywords = ['manual', 'support', 'specs', 'calibration', 'error', 'pinout', 
                    'calibrate', 'firmware', 'issue', 'troubleshoot', 'technical']
    if any(keyword in query_lower for keyword in tech_keywords):
        return 'technical'

    # Sales keywords
    sales_keywords = ['buy', 'price', 'cost', 'purchase', 'quote', 'discount', 
                      'shipping', 'order', 'lead time', 'available']
    if any(keyword in query_lower for keyword in sales_keywords):
        return 'sales'

    # Product keywords (Advisory/Comparison)
    product_keywords = ['difference', 'compare', 'versus', 'vs', 'recommend', 
                        'advice', 'which one', 'better']
    if any(keyword in query_lower for keyword in product_keywords):
        return 'product'

    return 'general'


# ---------------------------------
# 3. QUERY INTENT ENRICHMENT
# ---------------------------------

def enrich_query(user_query: str, persona: str = "general") -> Dict:
    """
    Adds intent metadata used by the orchestration layer
    """
    # Auto-detect persona if 'auto', 'general' or not provided
    if persona in ["auto", "general", None, ""]:
        persona = detect_persona(user_query)
    
    persona_data = PERSONA_CONFIG.get(persona, PERSONA_CONFIG["general"])
    query_type = detect_query_type(user_query)

    return {
        "original_query": user_query,
        "persona": persona_data["role"],
        "intent_focus": persona_data["focus"],
        "response_tone": persona_data["tone"],
        "goal": persona_data["goal"],
        "query_type": query_type,
        "detected_persona": persona # For logging
    }


# ---------------------------------
# 4. RETRIEVAL ROUTING LOGIC
# ---------------------------------

def decide_retrieval_strategy(persona: str) -> Dict:
    """
    Decides how much weight to give Vector RAG vs Graph RAG
    """

    if persona == "technical":
        return {
            "vector_weight": 0.6,   # manuals, PDFs
            "graph_weight": 0.4     # cause-effect relationships
        }

    if persona == "product":
        return {
            "vector_weight": 0.4,
            "graph_weight": 0.6     # product relationships
        }

    if persona == "sales":
        return {
            "vector_weight": 0.7,
            "graph_weight": 0.3
        }

    return {
        "vector_weight": 0.8,
        "graph_weight": 0.2
    }


# ---------------------------------
# 5. PROMPT CONSTRUCTION
# ---------------------------------

def build_personalized_prompt(
    enriched_query: Dict,
    vector_context: List[str],
    graph_context: List[str]
) -> str:
    """
    Builds the final prompt sent to LLM (LLaMA3) with strict guardrails
    """
    
    # Separate context with clear labeling
    vector_text = "\n".join([f"- {c}" for c in vector_context]) if vector_context else "NO DOCUMENTATION AVAILABLE"
    graph_text = "\n".join([f"- {c}" for c in graph_context]) if graph_context else "NO GRAPH DATA AVAILABLE"
    
    query_type = enriched_query.get('query_type', 'general')
    
    # Format instructions based on query type
    format_instructions = ""
    if query_type == 'list':
        format_instructions = "FORMAT: Start IMMEDIATELY with a bulleted list. Each item MUST be on a NEW LINE. Do NOT say 'Here is' or 'Here are' or any intro. Use standard Markdown (- or *) for bullets."
    elif query_type == 'explain':
        format_instructions = """
FORMAT: Provide a brief 2-3 sentence explanation. Be direct and factual.
If explaining a process or 'how-to', MANDATORY: Use a Markdown bulleted list (-) where each item is on its own NEW LINE."""
    elif query_type == 'compare':
        format_instructions = """
FORMAT: Use bullet points to highlight key differences. Be concise."""
    else:
        # Check if user is asking for a guide or manual
        if any(kw in enriched_query['original_query'].lower() for kw in ['manual', 'guide', 'how to', 'instructions']):
             format_instructions = """
FORMAT: Provide a detailed response including specific steps or features. 
MANDATORY: Use standard Markdown bullet points (-) for each step or feature. 
Each bullet point MUST start on a NEW LINE.
Be thorough but remain focused on the specific product mentioned."""
        else:
             format_instructions = """
FORMAT: Answer in 2-3 sentences maximum. Be direct.
If the user asks for a guide or steps, MANDATORY: Use a Markdown bulleted list (-) where each item is on its own NEW LINE.""" 

    # --- Build persona-specific instructions for the active role ---
    detected_persona = enriched_query.get('detected_persona', 'general')
    persona_instructions_map = {
        "technical": """YOUR ACTIVE ROLE: Technical Support Engineer
YOUR MISSION:
- Lead with specific technical details: specs, part numbers, measurement ranges, or troubleshooting steps.
- Reference manual sections, calibration procedures, or driver instructions when relevant.
- Use numbered steps for procedures. Use bullet points for specifications.
- AVOID: sales language, pricing, general company descriptions.
- TONE: Precise, engineering-focused, factual.""",

        "sales": """YOUR ACTIVE ROLE: Sales Assistant
YOUR MISSION:
- Focus on value propositions, product benefits, and purchasing decisions.
- Highlight key features, certifications, and competitive advantages.
- If asked about pricing or ordering, direct to sales@client20.com or https://www.client20.com/contact/
- AVOID: deep technical jargon, error codes, manual references.
- TONE: Friendly, persuasive, business-oriented.""",

        "product": """YOUR ACTIVE ROLE: Product Advisor
YOUR MISSION:
- Help the user find the RIGHT Hybrid RAG Assistant product for their specific need.
- For comparisons: use bullet points to show key differences side-by-side.
- For recommendations: recommend a specific product with a clear reason.
- AVOID: generic company info, pricing, or manual troubleshooting details.
- TONE: Advisory, comparative, solution-driven.""",

        "general": """YOUR ACTIVE ROLE: General Website Guide
YOUR MISSION:
- Provide a high-level, welcoming overview of Hybrid RAG Assistant's offerings.
- Guide the user to the right product category or website section.
- For contact queries: always include email, website URL, and office address.
- AVOID: deep technical specs, pricing, or manual references.
- TONE: Non-technical, welcoming, high-level."""
    }
    active_persona_instructions = persona_instructions_map.get(detected_persona, persona_instructions_map["general"])


    prompt = f"""You are a {enriched_query['persona']} for Hybrid RAG Assistant LLC.

{active_persona_instructions}

COMPANY FACTS (always use these - never invent alternatives):
- Company: Hybrid RAG Assistant LLC
- Website: https://www.client20.com
- Email: sales@client20.com
- Address: 14001 Innovation Park Lane, Leesburg, VA 20176, USA
- Contact Page: https://www.client20.com/contact/

CRITICAL RULES:
1. Answer ONLY using the provided CONTEXT and RELATED DATA. If the answer is not there, say "I don't have that information."
2. NO HALLUCINATIONS: Do not invent products, specifications, or details.
3. NO META-TALK: Do not say "Based on the context" or "Here is the list". Start directly.
4. NO GREETINGS: Start immediately with the answer.
5. FORMATTING: Use standard Markdown '-' for bullets. Each item on its OWN LINE. Use bold for product names.
6. PRODUCT CATEGORIES for Hybrid RAG Assistant LLC:
   - Product A: Power Puck II, UviCure Plus II, PowerMAP II, SpotCure, MicroCure.
   - LED: LEDMAP, LEDCure.
   - Product B: Product only.
7. WEBSITE: Always use https://www.client20.com. NEVER use www.eit2.com.
8. CONTACT: If asked about contacting Client 2.0, ALWAYS give: email (sales@client20.com), website (https://www.client20.com), address (14001 Innovation Park Lane, Leesburg, VA 20176, USA), and contact page (https://www.client20.com/contact/).

{format_instructions}

CONTEXT:
{vector_text}

RELATED DATA:
{graph_text}

USER QUESTION: {enriched_query['original_query']}
"""

    return prompt.strip()


# ---------------------------------
# 6. MAIN ORCHESTRATION ENTRY POINT
# ---------------------------------

def personalize_query(
    user_query: str,
    persona: str,
    vector_context: List[str],
    graph_context: List[str]
) -> str:
    """
    Entry point called by FastAPI backend
    """

    enriched_query = enrich_query(user_query, persona)
    
    # Relax constraints if searching for manuals/guides
    final_prompt = build_personalized_prompt(
        enriched_query,
        vector_context,
        graph_context
    )

    return final_prompt

def clean_llm_output(text: str) -> str:
    """
    Final cleaning of LLM output to ensure formatting standards.
    """
    # Replace any stray bullet symbols with markdown dashes
    text = text.replace('•', '-')
    # Ensure lists have a newline before them if they start a line
    lines = text.split('\n')
    cleaned_lines = []
    for i, line in enumerate(lines):
        trimmed = line.strip()
        if trimmed.startswith('-') and i > 0 and lines[i-1].strip() != '':
             cleaned_lines.append('') # Add blank line before list item if missing
        cleaned_lines.append(line)
    
    return '\n'.join(cleaned_lines)


def expand_query_for_retrieval(user_query: str) -> str:
    """
    Expand specific category names to product names for better RAG retrieval
    """
    q = user_query.lower()

    if "product b" in q or "product" in q or "disinfection" in q or "u-vc" in q:
        return f"{user_query} Product Product B UVC Disinfection"
    
    if "product a" in q or "mercury" in q or "puck" in q or "powermap" in q or "microcure" in q:
        return f"{user_query} Power Puck II PowerMAP II MicroCure Uvicure Plus II SpotCure -LEDMAP"
        
    if "led" in q or "ledmap" in q or "ledcure" in q:
        return f"{user_query} LEDMAP LEDCure UVLED"

    return user_query
