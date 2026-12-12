"""Task 1 - Data parsing.

Reads modified_sms_v2.xml and converts every SMS record into a Python
dictionary, so the result is a list of dictionaries (JSON-ready).

Works whether the XML stores data as attributes:
    <sms address="M-Money" body="..." date="..." />
or as child elements:
    <sms><address>M-Money</address><body>...</body></sms>
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
import xml.etree.ElementTree as ET
from pathlib import Path

# ---------------------------------------------------------------------------
# Field extraction: the real data (type, amount, sender, receiver, timestamp...)
# lives inside the free-text "body" attribute, so we pull it out with regexes.
# ---------------------------------------------------------------------------
TS = r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})"
AMT = r"(?P<amount>[\d,]+)"

# The SMS texts use Rwanda time (UTC+2), so fallback timestamps must match.
RWANDA_TIME = timezone(timedelta(hours=2))

# Name used for the owner of the phone, who the messages only call "you".
ACCOUNT_HOLDER = "account_holder"

# Which side of each transaction type is the phone owner.
OUTGOING = {"payment", "transfer", "withdrawal", "third_party_payment",
            "airtime_bundle", "failed_transaction"}
INCOMING = {"incoming_money", "bank_deposit", "reversal"}

PATTERNS = [
    # ... via agent: Agent Sophia (2507...), withdrawn 20000 RWF from your ... at <ts>
    ("withdrawal", re.compile(
        rf"via agent: (?P<receiver>.+?) \(\d+\), withdrawn {AMT} RWF .*? at {TS}",
        re.IGNORECASE)),
    # You have received 2000 RWF from Jane Smith (*********013) on your mobile money account at <ts>.
    ("incoming_money", re.compile(
        rf"You have received {AMT} RWF from (?P<sender>.+?) \(.*?\) on your mobile money account at {TS}")),
    # TxId: 7321. Your payment of 1,000 RWF to Jane Smith 12845 has been completed at <ts>.
    # *162*TxId:1391*S*Your payment of 2000 RWF to Airtime with token  has been completed at <ts>.
    ("payment", re.compile(
        rf"Your payment of {AMT} RWF to (?P<receiver>.+?)(?: \d+)?(?: with token.*?)? has been completed at {TS}")),
    # *113*R*A bank deposit of 40000 RWF has been added to your mobile money account at <ts>.
    ("bank_deposit", re.compile(
        rf"A bank deposit of {AMT} RWF has been added to your mobile money account at {TS}")),
    # *165*S*2500 RWF transferred to Jane Smith (2507...) from 36521838 at <ts> .
    ("transfer", re.compile(
        rf"{AMT} RWF transferred to (?P<receiver>.+?) \(\d+\) from (?P<sender>\d+) at {TS}")),
    # *164*S*Y'ello,A transaction of 2000 RWF by Data Bundle MTN on your MOMO account was successfully completed at <ts>.
    ("third_party_payment", re.compile(
        rf"A transaction of {AMT} RWF by (?P<receiver>.+?) on your MOMO account was successfully completed at {TS}")),
    # You have transferred 50000 RWF to Linda Green (2507...) from your ... at <ts>.
    ("transfer", re.compile(
        rf"You have transferred {AMT} RWF to (?P<receiver>.+?) \(\d+\) from your mobile money account .*? at {TS}")),
    # Yello!Umaze kugura 2,000FRW(2GB) igura 2,000 RWF   (airtime / data bundle)
    ("airtime_bundle", re.compile(
        rf"Umaze kugura (?P<receiver>.+?) igura {AMT} RWF")),
    ("reversal", re.compile(
        rf"transaction to (?P<sender>.+?) \(\d+\) with {AMT} RWF has been reversed at {TS}")),
    ("reversal_initiated", re.compile(
        rf"A reversal has been initiated for your transaction to (?P<receiver>.+?) \(\d+\) with {AMT} RWF")),
    ("failed_transaction", re.compile(
        rf"the transaction with amount {AMT} RWF for (?P<receiver>.+?) with message: .*? failed at {TS}")),
    ("failed_transaction", re.compile(
        rf"Your payment of {AMT} RWF to (?P<receiver>.+?)(?: with token.*?)? has failed at {TS}")),
    ("bank_deposit", re.compile(
        rf"(?P<date>\d{{4}}-\d{{2}}-\d{{2}}) DEPOSIT RWF {AMT}")),
    ("one_time_password", re.compile(r"one-time password")),
]


def _to_int(text):
    return int(text.replace(",", "")) if text else None


def extract_fields(body, epoch_ms=None):
    """Pull structured fields out of an SMS body. Unknown messages get type 'other'."""
    fields = {
        "transaction_type": "other",
        "amount": None,
        "fee": None,
        "balance_after": None,
        "sender": None,
        "receiver": None,
        "timestamp": None,
        "transaction_id": None,
    }

    for tx_type, pattern in PATTERNS:
        m = pattern.search(body)
        if m:
            groups = m.groupdict()
            fields["transaction_type"] = tx_type
            fields["amount"] = _to_int(groups.get("amount"))
            fields["sender"] = (groups.get("sender") or "").strip() or None
            fields["receiver"] = (groups.get("receiver") or "").strip() or None
            # Patterns that capture a full timestamp have it as their last group.
            last = m.group(m.lastindex) if m.lastindex else ""
            if re.fullmatch(TS, last or ""):
                fields["timestamp"] = last
            if tx_type in OUTGOING and not fields["sender"]:
                fields["sender"] = ACCOUNT_HOLDER
            if tx_type in INCOMING and not fields["receiver"]:
                fields["receiver"] = ACCOUNT_HOLDER
            break

    m = re.search(r"Fee (?:was|paid):? ?([\d,]+) RWF", body)
    if m:
        fields["fee"] = _to_int(m.group(1))

    m = re.search(r"(?:new balance|NEW BALANCE) ?:? ?([\d,]+) RWF", body, re.IGNORECASE)
    if m:
        fields["balance_after"] = _to_int(m.group(1))

    m = re.search(r"(?:TxId:|Financial Transaction Id:) ?(\d+)", body)
    if m:
        fields["transaction_id"] = m.group(1)

    # Fallback timestamp: the phone's epoch (milliseconds) if the body has none
    if fields["timestamp"] is None and epoch_ms:
        try:
            fields["timestamp"] = datetime.fromtimestamp(int(epoch_ms) / 1000, tz=RWANDA_TIME).strftime("%Y-%m-%d %H:%M:%S")
        except (ValueError, OverflowError, OSError):
            pass

    return fields


def parse_sms_xml(xml_path):
    """Return a list of dicts, one per SMS record, each with a unique int 'id'."""
    root = ET.parse(xml_path).getroot()

    records = []
    seen_ids = set()

    for position, element in enumerate(root, start=1):
        # attribute-style fields; the text "null" becomes a real JSON null
        record = {k: (None if v == "null" else v) for k, v in element.attrib.items()}

        for child in element:  # child-element-style fields
            record[child.tag] = (child.text or "").strip()

        # Add structured fields extracted from the message text
        record.update(extract_fields(record.get("body", ""), record.get("date")))

        # Every record needs a unique integer id for GET /transactions/{id}
        try:
            record_id = int(record.get("id", position))
        except ValueError:
            record_id = position
        while record_id in seen_ids:
            record_id += 1
        seen_ids.add(record_id)
        record["id"] = record_id

        records.append(record)

    return records


if __name__ == "__main__":
    xml_file = Path(sys.argv[1] if len(sys.argv) > 1 else "data/modified_sms_v2.xml")
    data = parse_sms_xml(xml_file)
    print(f"Parsed {len(data)} records from {xml_file}")
    print(json.dumps(data[:2], indent=2, ensure_ascii=False))

    out_file = xml_file.with_suffix(".json")
    out_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Saved JSON to {out_file}")
