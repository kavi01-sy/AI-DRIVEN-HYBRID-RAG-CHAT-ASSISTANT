from neo4j import GraphDatabase
import os

# -------------------------
# Neo4j configuration
# -------------------------
NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "eitchat2.0")

_driver = None

def get_driver():
    """Initialize and return a singleton Neo4j driver."""
    global _driver
    if _driver is None:
        _driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD)
        )
    return _driver

# -------------------------
# Graph search
# -------------------------
def graph_search(search_text, limit=10, truncate_content=500):
    """
    Search Neo4j nodes containing keywords from `search_text` in any property.
    """
    driver = get_driver()
    
    # 🔹 Simple keyword extraction (remove short words and punctuation)
    stop_words = {"what", "how", "does", "kind", "of", "offer", "is", "the", "and", "for", "with"}
    keywords = [w.strip("?,.!") for w in search_text.lower().split() if len(w) > 2 and w.lower() not in stop_words]
    
    if not keywords:
        # Fallback if no keywords extracted
        keywords = [search_text.lower()]

    print(f"  DEBUG: [Neo4j] Searching for nodes with keywords: {keywords}")
    with driver.session() as session:
        # 🔹 Search for any node where any property contains any of the keywords
        # Exclude specific noisy pages that appear in generic navigation or footer
        exclude_titles = [
            'index', 'privacy-policy', 'careers', 'news', 'contact', 'about', 
            'history-leadership', 'quality-certificates', 'careers-people',
            'email-protection'
        ]
        query = """
        UNWIND $keywords AS kw
        MATCH (n)
        WHERE any(key IN keys(n) 
                  WHERE n[key] IS NOT NULL 
                    AND toLower(toString(n[key])) CONTAINS kw)
            AND NOT toLower(COALESCE(n.title, '')) IN $exclude_titles
        RETURN DISTINCT n, keys(n) AS properties, elementId(n) AS node_id
        LIMIT $limit
        """
        results = session.run(query, keywords=keywords, limit=limit, exclude_titles=exclude_titles)
        
        output = []
        for record in results:
            node = record["n"]
            props = record["properties"]
            node_data = {"id": record["node_id"], "labels": list(node.labels)}
            
            for k in props:
                value = node.get(k)
                if isinstance(value, str) and truncate_content:
                    value = value[:truncate_content] + "..." if len(value) > truncate_content else value
                node_data[k] = value
            
            output.append(node_data)
        
        return output

# -------------------------
# Example usage
# -------------------------
if __name__ == "__main__":
    search_results = graph_search("Powermap", limit=5)
    for r in search_results:
        print(r)
