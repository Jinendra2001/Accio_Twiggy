"""Interpret user language. All catalog facts and state changes come from tools."""

import re
from dataclasses import dataclass, field

WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "ek": 1,
    "do": 2,
    "teen": 3,
}
NUM = r"(?:\d{1,3}|" + "|".join(WORDS) + r")"
CUISINES = {
    "north indian": "North Indian",
    "south indian": "South Indian",
    "street food": "Street Food",
    "chinese": "Chinese",
    "seafood": "Seafood",
    "dessert": "Desserts",
    "sweet": "Desserts",
    "healthy": "Healthy",
}
ALLERGENS = {
    "peanut": r"peanuts?|groundnuts?|moongfali",
    "tree_nut": r"tree[ _-]?nuts?|cashews?|almonds?|walnuts?",
    "egg": r"eggs?|anda",
    "soy": r"soy(?:a)?",
    "gluten": "gluten",
    "dairy": r"dairy|milk",
    "shellfish": r"shellfish|crustaceans?",
}
# Ordinary food words, independent of the test prompts. Match longer phrases first.
FOODS = r"(?:(?:hyderabadi |veg |egg |chicken |mutton |paneer |dum )*biryan(?:i|is)|(?:schezwan |egg |veg )?fried rice|chole bhature|(?:mysore |masala )*dosa|prawn curry|tikka salad|paneer butter masala|kadai paneer|chicken kathi roll|butter chicken|chilli paneer|dal makhani|veg hakka noodles|jeera rice|khichdi|salad|noodles|fish fry|vada pav|pav bhaji|rasmalai|fruit custard|gulab jamun|brownie|chaat|paneer|prawns?|pizza|burger|pasta|sushi|idli|paratha|chicken|rice)"


@dataclass
class Plan:
    action: str
    params: dict = field(default_factory=dict)
    target: str = ""
    amount: int | None = None
    auto: bool = False
    budget: int | None = None


def number(word):
    return int(word) if word.isdigit() else WORDS[word]


def normalize(text):
    return " ".join(re.sub(r"(?<=\d),(?=\d)", "", text.casefold()).strip(" .!?").split())


def exclusions(text):
    tags = set()
    for key, word in ALLERGENS.items():
        if re.search(
            r"\b(?:without|no|avoid|exclude|excluding|allergic to|allergy to|allergies?:?|can't eat|bina)\s+(?:[\w,-]+ ){0,4}(?:"
            + word
            + r")\b|\b(?:"
            + word
            + r")[- ](?:free|allerg\w*|nahi|mat)\b",
            text,
        ):
            tags.add(key)
    if re.search(r"\b(no nuts|nut[- ]free|allergic to nuts)\b", text):
        tags.update(("peanut", "tree_nut"))
    return sorted(tags)


def food(text):
    match = re.search(r"\b" + FOODS + r"\b", text)
    if match:
        return "prawn" if match[0] == "prawns" else match[0].replace("biryanis", "biryani")
    return ""


def unknown_allergy(text):
    """A recognized tag must not hide an unsupported one in the same allergy list."""
    if re.search(r"\b(?:allergic|allergies|allergy|anaphylaxis)\b", text) and not exclusions(text):
        return True
    known = r"\b(?:" + "|".join(ALLERGENS.values()) + r"|nuts?)\b"
    for clause in re.findall(r"\b(?:allergic to|allergy to|allergies?:?)\s+([^.;!?]+)", text):
        listing = re.split(
            r"\b(?:please|order|find|show|get|under|within|budget|i am|i want)\b", clause
        )[0]
        rest = re.sub(known, "", listing)
        if re.sub(r"\b(?:and|or|also|both|to|the)\b|[\s,&/]", "", rest):
            return True
    return False


def limits(text):
    """Apply the same explicit restrictions to searches, picks and cart edits."""
    q = {}
    tags = exclusions(text)
    if tags:
        q["allergens"] = tags
    if "jain" in text:
        q["diet"] = "jain"
    elif "eggetarian" in text:
        q["diet"] = "eggetarian"
    elif re.search(r"\b(vegetarian|veg|shakahari)\b", text) and not re.search(r"non[- ]?veg", text):
        q["diet"] = "veg"
    if re.search(r"\b(no spice|zero spice|no chilli|no chili)\b", text):
        q["max_spice"] = 0
    elif re.search(r"\b(mild(?:ly)?|(?:not|isn['’]t)(?: too)? spicy|kam teekha)\b", text):
        q["max_spice"] = 2
    elif not re.search(r"\b(less|more) spicy\b", text) and re.search(
        r"\b(spicy|teekha|teekhi|tikha|chatpata)\b", text
    ):
        q["min_spice"] = 4
    money = re.search(
        r"\b(under|below|less than|up to|at most|budget(?: of)?|within|max)\s*(?:₹|rs\.?)?\s*(\d+)(?!\s*min)\b",
        text,
    )
    hindi = re.search(r"₹?\s*(\d+)\s*(?:rupees |rs )?(?:ke andar|tak)", text)
    if money:
        q["max_price"] = max(0, int(money[2]) - int(money[1] in ("under", "below", "less than")))
    elif hindi:
        q["max_price"] = int(hindi[1])
    eta = re.search(r"(\d+)\s*(?:min|minute)", text)
    if eta:
        q["max_prep_minutes" if "prep" in text else "max_eta_minutes"] = int(eta[1])
    return q


def interpret(raw: str) -> Plan:
    text = normalize(raw)
    if re.fullmatch(
        r"(yes|yes please|yes,? (?:confirm|place (?:the )?order)|confirm(?: order)?|place (?:the )?order|haan|ha|ji haan|okay place it|go ahead)",
        text,
    ):
        return Plan("yes")
    if text in ("no", "no thanks", "stop", "never mind", "nahi", "cancel", "don't order"):
        return Plan("decline")
    if re.fullmatch(r"(please )?cancel (my |the |last )*(order|delivery)( please)?", text):
        return Plan("cancel")
    if "cancel" in text:
        return Plan("clarify")
    if re.search(r"\b(track|status|where is)\b", text):
        return Plan("track")
    if unknown_allergy(text):
        return Plan("unknown_allergy")
    if re.search(r"\bvegan\b", text):
        return Plan("unsupported_diet")
    if re.fullmatch(
        r"(?:please )?(?:preview|checkout|check out|review)(?: (?:my |the )?(?:order|cart))?(?: please)?",
        text,
    ):
        return Plan("preview")
    if re.fullmatch(r"(?:view |show |show my |my )?cart", text):
        return Plan("cart")
    item = re.search(r"\bd\d{4}\b", text)
    target = item[0].upper() if item else ""
    change = re.search(
        r"\b(?:my )?(?:new |update |increase |change )budget (?:is |to )?₹?\s*(\d+)", text
    )
    budget = int(change[1]) if change else None
    q = limits(text)
    if budget is not None:
        q["max_price"] = budget
    if re.search(r"\b(remove|delete|take out|hatao)\b", text):
        return Plan("remove", target=target or food(text))
    if re.search(r"\b(swap|replace|less spicy|milder|more spicy)\b", text):
        left, _, right = text.partition(" for ")
        if not right:
            left, _, right = text.partition(" with ")
        params = q
        if food(right):
            params["query"] = food(right)
        if "less spicy" in text or "milder" in text:
            params["milder"] = True
        if "more spicy" in text:
            params["hotter"] = True
        return Plan("swap", params, target or food(left))
    n = re.search(
        r"\b(?:make (?:that|it)|set(?: d\d{4})? to|change (?:it )?to|quantity|actually)\s+("
        + NUM
        + r")\b",
        text,
    )
    if n or re.search(r"\b(one less|one more|ek kam|ek aur|reduce by one)\b", text):
        return Plan(
            "set" if n else "delta",
            params=q,
            target=target,
            amount=number(n[1]) if n else (1 if "more" in text or "aur" in text else -1),
            budget=budget,
        )
    if target:
        return Plan("pick", params=q, target=target)
    if re.search(r"\b(preview|checkout|check out|review order)\b", text):
        return Plan("clarify")
    restaurant = re.search(r"\br\d{3}\b", text)
    named = re.search(r"(?:\bfrom\s+|^)([a-z]+ [a-z]+ \d{1,3})\b", text)
    if restaurant:
        q["restaurant_id"] = restaurant[0].upper()
    elif named and not named[1].startswith(
        ("order ", "get ", "find ", "something ", "spicy ", "dinner ")
    ):
        q["restaurant_name"] = named[1]
        text = text.replace(named[1], "")
    for word, cuisine in CUISINES.items():
        if word in text:
            q["cuisine"] = cuisine
            break

    # Exclusions are restrictions, never search terms.
    for clause in re.split(r"[,;.!?]", text):
        subject = re.split(r"\b(?:without|no|allergic to|avoid|excluding)\b", clause)[0]
        if food(subject):
            q["query"] = food(subject)
            break
    qty = re.search(
        r"\b(?:for |order |add |get |se |^)(?:me )?(" + NUM + r")\b(?!\s*(?:min|ke andar|rupees))",
        text,
    )
    if qty and number(qty[1]) > 0:
        q["quantity"] = number(qty[1])
    if not q or set(q) == {"quantity"}:
        phrase = re.sub(
            r"\b(i|would|like|order|want|give|get|me|please|show|find|can|you|something|nice|any|a|some|for|lunch|food|dinner|hello|hi|recommend|anything|good|eat)\b",
            " ",
            text,
        )
        phrase = " ".join(phrase.split())
        if not phrase or len(phrase) > 60:
            return Plan("clarify")
        q["query"] = phrase
    return Plan(
        "search",
        q,
        auto=bool(
            re.search(r"\b(order|get me|add|i want|se|lao|mangao)\b", text)
            or ("query" in q and "quantity" in q)
        ),
        budget=budget,
    )
