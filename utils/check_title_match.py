from loguru import logger
from rapidfuzz import fuzz

def check_title_match(base_title: str, ebay_title: str) -> float:
    """Evaluates the similarity between two titles using fuzzy string matching."""
    base = base_title.lower().strip()
    ebay = ebay_title.lower().strip()

    blacklist = ["ersatz", "zubehör", "kabel für", "netzteil für", "defekt", "bastler"]
    for word in blacklist:
        if word in ebay and word not in base:
            logger.debug(f"Ebay Titel aussortiert: {ebay_title}")
            return 0.0

    score = fuzz.token_set_ratio(base, ebay)
    return score