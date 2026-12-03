from datetime import datetime
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr
from zoneinfo import ZoneInfo

REQUIRED_FIELDS = ("invoice_id", "plate", "email", "entered_at", "exited_at", "minutes", "amount", "currency")


class InvalidEvent(ValueError):
    pass


def check_event(fields: dict) -> None:
    missing = [name for name in REQUIRED_FIELDS if not fields.get(name)]
    if missing:
        raise InvalidEvent(f"missing {', '.join(missing)}")
    address = parseaddr(fields["email"])[1]
    if "@" not in address or address != fields["email"]:
        raise InvalidEvent("email is not valid")
    if not fields["invoice_id"].isdigit() or not fields["minutes"].isdigit() or not fields["amount"].isdigit():
        raise InvalidEvent("invoice_id, minutes and amount must be whole numbers")
    try:
        datetime.fromisoformat(fields["entered_at"])
        datetime.fromisoformat(fields["exited_at"])
    except ValueError:
        raise InvalidEvent("entered_at and exited_at must be ISO times") from None


def duration_text(minutes: int) -> str:
    hours, rest = divmod(minutes, 60)
    if hours and rest:
        return f"{hours} h {rest} min"
    if hours:
        return f"{hours} h"
    return f"{rest} min"


def local_time(value: str, timezone: str) -> str:
    return datetime.fromisoformat(value).astimezone(ZoneInfo(timezone)).strftime("%d %b %Y, %H:%M")


def build_receipt(fields: dict, mail_from: str, timezone: str) -> EmailMessage:
    check_event(fields)
    message = EmailMessage()
    message["From"] = mail_from
    message["To"] = fields["email"]
    message["Subject"] = f"Your GariGhor parking receipt #{fields['invoice_id']}"
    message["Date"] = formatdate(usegmt=True)
    message["Message-ID"] = make_msgid(domain="garighor.local")
    message.set_content(
        "\n".join(
            [
                "Thank you for parking with us.",
                "",
                f"Receipt:   #{fields['invoice_id']}",
                f"Vehicle:   {fields['plate']}",
                f"Entry:     {local_time(fields['entered_at'], timezone)}",
                f"Exit:      {local_time(fields['exited_at'], timezone)}",
                f"Duration:  {duration_text(int(fields['minutes']))}",
                f"Paid:      {fields['amount']} {fields['currency']} (cash at the gate)",
                "",
                "This email was sent automatically. Please do not reply.",
            ]
        )
    )
    return message
