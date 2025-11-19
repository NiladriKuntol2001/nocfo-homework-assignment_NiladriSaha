import re
from datetime import datetime, timedelta

Attachment = dict[str, dict]
Transaction = dict[str, dict]


# ---------- Helpers ---------- #

def normalize_ref(ref: str | None) -> str | None:
    if not ref:
        return None
    ref = ref.replace(" ", "").replace("-", "").upper()
    ref = ref.lstrip("0")
    return ref


def normalize_name(name: str | None) -> str | None:
    if not name:
        return None
    name = name.lower().strip()
    name = re.sub(r"\boy\b|\bllc\b|\binc\b|\btmi\b", "", name)
    name = re.sub(r"[^a-z0-9 ]", "", name)
    return name.strip()


def parse_date(d: str | None) -> datetime | None:
    if not d:
        return None
    return datetime.strptime(d, "%Y-%m-%d")


def date_distance(d1: datetime, d2: datetime) -> int:
    return abs((d1 - d2).days)


# ---------- Signal Scoring ---------- #

def score_match(transaction: Transaction, attachment: Attachment) -> float:
    tx_ref = normalize_ref(transaction.get("reference"))
    att_ref = normalize_ref(attachment["data"].get("reference"))

    # 1. Reference match → absolute match
    if tx_ref and att_ref and tx_ref == att_ref:
        return 1000  # unbeatable match

    score = 0

    # 2. Amount match
    tx_amt = transaction["amount"]
    att_amt = attachment["data"].get("total_amount")

    if att_amt is not None and abs(abs(tx_amt) - abs(att_amt)) < 0.01:
        score += 50

    # 3. Counterparty
    tx_name = normalize_name(transaction.get("contact"))

    # Determine attachment counterparty:
    data = attachment["data"]
    if attachment["type"] == "receipt":
        att_name = normalize_name(data.get("supplier"))
    else:
        # invoices
        att_name = None
        if "issuer" in data and normalize_name(data["issuer"]) != "example company":
            att_name = normalize_name(data["issuer"])
        if "recipient" in data and normalize_name(data["recipient"]) != "example company":
            att_name = normalize_name(data["recipient"])
        if "supplier" in data:
            att_name = normalize_name(data["supplier"])

    if tx_name and att_name and tx_name == att_name:
        score += 30

    # 4. Date proximity
    tx_date = parse_date(transaction["date"])
    due_date = parse_date(data.get("due_date"))
    recv_date = parse_date(data.get("receiving_date"))

    # Choose best date depending on attachment type
    att_date = due_date or recv_date
    if tx_date and att_date:
        diff = date_distance(tx_date, att_date)
        if diff <= 7:
            score += 20
        elif diff <= 14:
            score += 10

    return score


# ---------- Main Functions ---------- #

def find_attachment(transaction: Transaction, attachments: list[Attachment]) -> Attachment | None:
    best = None
    best_score = 0

    for att in attachments:
        score = score_match(transaction, att)
        if score > best_score:
            best_score = score
            best = att

    # Threshold to avoid false matches
    return best if best_score >= 50 or best_score >= 1000 else None


def find_transaction(attachment: Attachment, transactions: list[Transaction]) -> Transaction | None:
    best = None
    best_score = 0

    for tx in transactions:
        score = score_match(tx, attachment)
        if score > best_score:
            best_score = score
            best = tx

    return best if best_score >= 50 or best_score >= 1000 else None