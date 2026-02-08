"""
AI-first transaction categorization using keyword heuristics.

Automatically assigns a human-readable category to each transaction based on
its description. Designed to be "good enough" for personal expense tracking
without any manual rule configuration.
"""

import re

# Categories and their keyword patterns (checked in order, first match wins)
CATEGORY_PATTERNS: list[tuple[str, list[str]]] = [
    ("Rent & Housing", [
        "rent", "mortgage", "hoa", "property management", "apartment",
        "landlord", "lease",
    ]),
    ("Groceries", [
        "grocery", "groceries", "whole foods", "trader joe", "safeway",
        "kroger", "aldi", "costco", "walmart supercenter", "target",
        "publix", "wegmans", "sprouts", "h-e-b", "heb", "piggly",
        "food lion", "albertsons", "winco", "meijer", "market basket",
        "stop & shop", "giant eagle", "fresh market",
    ]),
    ("Food & Dining", [
        "restaurant", "cafe", "coffee", "starbucks", "mcdonald",
        "burger", "pizza", "sushi", "taco", "chipotle", "subway",
        "wendy", "chick-fil-a", "panda express", "domino", "grubhub",
        "doordash", "uber eats", "ubereats", "postmates", "seamless",
        "diner", "bistro", "grill", "kitchen", "eatery", "bakery",
        "dunkin", "panera", "noodle", "wingstop", "five guys",
        "shake shack", "popeye", "kfc", "arby",
    ]),
    ("Transportation", [
        "uber", "lyft", "taxi", "cab ", "parking", "gas station",
        "shell", "chevron", "exxon", "bp ", "sunoco", "valero",
        "marathon", "speedway", "wawa", "fuel", "gasoline",
        "transit", "metro", "subway fare", "bus ", "train",
        "amtrak", "toll", "ez pass", "ezpass",
    ]),
    ("Auto", [
        "auto ", "car wash", "car payment", "auto loan", "vehicle",
        "mechanic", "tire", "jiffy lube", "autozone", "o'reilly",
        "advance auto", "car insurance", "dmv",
    ]),
    ("Utilities", [
        "electric", "gas bill", "water bill", "sewer", "utility",
        "power company", "energy", "comcast", "xfinity", "verizon",
        "at&t", "t-mobile", "sprint", "internet", "broadband",
        "phone bill", "cell phone", "mobile bill",
    ]),
    ("Subscriptions", [
        "netflix", "spotify", "hulu", "disney+", "disney plus",
        "hbo", "apple music", "youtube premium", "amazon prime",
        "audible", "dropbox", "icloud", "google storage",
        "adobe", "microsoft 365", "office 365", "github",
        "subscription", "membership", "monthly fee", "annual fee",
        "recurring", "patreon", "substack",
    ]),
    ("Insurance", [
        "insurance", "geico", "state farm", "allstate", "progressive",
        "liberty mutual", "usaa",
    ]),
    ("Healthcare", [
        "doctor", "hospital", "medical", "clinic", "pharmacy",
        "prescription", "dental", "dentist", "optometrist",
        "vision", "therapist", "therapy", "urgent care",
        "lab ", "laboratory", "health", "wellness",
        "copay", "co-pay",
    ]),
    ("Shopping", [
        "amazon", "ebay", "etsy", "walmart", "target",
        "best buy", "home depot", "lowe", "ikea", "wayfair",
        "nordstrom", "macy", "gap ", "old navy", "h&m",
        "zara", "tj maxx", "marshalls", "ross store", "dollar",
        "cvs", "walgreens", "rite aid", "bath & body",
    ]),
    ("Travel", [
        "airline", "flight", "hotel", "motel", "airbnb", "vrbo",
        "booking.com", "expedia", "kayak", "priceline",
        "delta", "united air", "american air", "southwest",
        "jetblue", "spirit air", "frontier air", "marriott",
        "hilton", "hyatt", "holiday inn", "luggage",
    ]),
    ("Entertainment", [
        "movie", "cinema", "theater", "theatre", "concert",
        "ticket", "amusement", "bowling", "arcade", "museum",
        "zoo", "aquarium", "theme park", "game", "steam",
        "playstation", "xbox", "nintendo",
    ]),
    ("Fitness", [
        "gym", "fitness", "planet fitness", "equinox", "yoga",
        "peloton", "crossfit", "sport",
    ]),
    ("Education", [
        "tuition", "university", "college", "school", "course",
        "udemy", "coursera", "skillshare", "textbook", "book",
        "education", "training", "seminar",
    ]),
    ("Personal Care", [
        "salon", "barber", "haircut", "spa", "nail", "beauty",
        "cosmetic", "skincare", "dry clean", "laundry",
    ]),
    ("Gifts & Donations", [
        "gift", "donation", "charity", "nonprofit", "church",
        "tithe", "gofundme", "present",
    ]),
    ("Fees & Charges", [
        "fee", "charge", "overdraft", "late fee", "service charge",
        "atm fee", "interest charge", "annual fee", "monthly fee",
        "finance charge",
    ]),
    ("Income", [
        "payroll", "salary", "direct deposit", "paycheck",
        "deposit", "refund", "reimbursement", "cashback",
        "dividend", "interest earned", "interest payment",
        "venmo", "zelle", "cash app",
    ]),
    ("Transfer", [
        "transfer", "xfer", "payment to", "payment from",
        "ach ", "wire ", "internal",
    ]),
]


def categorize_transaction(description: str, amount: float) -> str:
    """Categorize a single transaction based on its description and amount.

    Uses keyword matching against the description. Falls back to
    amount-based heuristics if no keyword matches.
    """
    desc_lower = description.lower()

    for category, patterns in CATEGORY_PATTERNS:
        for pattern in patterns:
            if pattern in desc_lower:
                return category

    # Fallback: if positive amount and no match, likely income
    if amount > 0:
        return "Income"

    return "Other"


def categorize_transactions(transactions: list[dict]) -> list[dict]:
    """Categorize a batch of transactions.

    Each dict should have 'description' and 'amount' keys.
    Returns the same dicts with a 'category' key added.
    """
    for txn in transactions:
        txn["category"] = categorize_transaction(
            txn["description"], txn["amount"]
        )
    return transactions
