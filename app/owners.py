"""Device accounts and a durable notification record per single-decision case."""
import hashlib
import os
import re
import secrets
import smtplib
import ssl
from base64 import b64encode
from email.message import EmailMessage
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from fastapi import HTTPException
from pydantic import BaseModel, Field

from . import cases, db


class Registration(BaseModel):
    name: str = Field(max_length=80)
    contact: str = Field(max_length=254)


def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()


def configured(contact):
    keys = ("SMTP_HOST", "SMTP_FROM") if "@" in contact else (
        "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM")
    return all(os.getenv(key) for key in keys)


def invite(conn, q, response):
    if q["status"] == "REFERRED":
        key = secrets.token_urlsafe(32)
        conn.execute("insert into registration_key values (?,?)", (q["id"], digest(key)))
        response.set_cookie(f"invite_{q['id']}", key, httponly=True, samesite="strict", max_age=86400*30)


def register(conn, quote_id, payload, response, token, invite_key):
    name = payload.name.strip()
    contact = payload.contact.strip()
    if "@" not in contact:
        contact = re.sub(r"[ ()-]", "", contact)
        if contact.startswith("0"):
            contact = "+60" + contact[1:]
    if not name or not re.fullmatch(r"[^@\s<>:,;]+@[\w.-]+\.[a-zA-Z]{2,}|\+[1-9]\d{7,14}", contact):
        raise HTTPException(422, "Enter your name and a valid email or phone number.")
    conn.execute("begin immediate")
    q = cases.load(conn, quote_id)
    if not q["referral_reasons"]:
        raise HTTPException(409, "Only referred applications need alerts.")
    if conn.execute("select 1 from owner_alert where quote_id=?", (quote_id,)).fetchone():
        raise HTTPException(409, "This application already has an account.")
    if not conn.execute("delete from registration_key where quote_id=? and digest=?",
                        (quote_id, digest(invite_key))).rowcount:
        raise HTTPException(403, "Register from the browser that submitted this application.")
    key = digest(token)
    if not conn.execute("select 1 from owner_account where token=? and contact=?", (key, contact)).fetchone():
        token = secrets.token_urlsafe(32)
        key = digest(token)
        conn.execute("insert into owner_account values (?,?,?)", (key, name, contact))
    conn.execute("insert into owner_alert(quote_id,token) values (?,?)", (quote_id, key))
    response.set_cookie(f"owner_{quote_id}", token, httponly=True, samesite="strict", max_age=86400*90)
    response.set_cookie("owner", token, httponly=True, samesite="strict", max_age=86400*90)
    if q["decided_at"]:
        enqueue(conn, q)
    return {"registered": True}


def status(conn, quote_id, token):
    row = conn.execute("""select contact,message,delivery from owner_alert
        join owner_account using(token) where quote_id=? and token=?""",
        (quote_id, digest(token))).fetchone()
    if not row:
        return {"registered": False}
    contact = row["contact"]
    return {"registered": True, "channel": "email" if "@" in contact else "SMS",
            "configured": configured(contact), "delivery": row["delivery"], "message": row["message"]}


def enqueue(conn, q):
    outcome = "Your application was declined." if q["status"] == "DECLINED" else "Your offer is ready."
    link = os.getenv("OWNER_URL", "http://localhost:5174").rstrip("/")
    message = f"Café Cover #{q['id']}. {outcome} Review the decision at {link}/?id={q['id']}"
    conn.execute("update owner_alert set message=?, delivery='queued' where quote_id=? and message is null",
                 (message, q["id"]))


def send(contact, message):
    if "@" in contact:
        mail = EmailMessage()
        mail["From"], mail["To"], mail["Subject"] = os.environ["SMTP_FROM"], contact, "Café Cover quote update"
        mail.set_content(message)
        port = int(os.getenv("SMTP_PORT", "587"))
        transport = smtplib.SMTP_SSL if port == 465 else smtplib.SMTP
        with transport(os.environ["SMTP_HOST"], port, timeout=10) as server:
            if port != 465:
                server.starttls(context=ssl.create_default_context())
            if os.getenv("SMTP_USER"):
                server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
            server.send_message(mail)
    else:
        sid = os.environ["TWILIO_ACCOUNT_SID"]
        auth = b64encode(f"{sid}:{os.environ['TWILIO_AUTH_TOKEN']}".encode()).decode()
        data = urlencode({"From": os.environ["TWILIO_FROM"], "To": contact, "Body": message})
        req = Request(f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json",
                      data.encode(), {"Authorization": "Basic " + auth})
        with urlopen(req, timeout=10):
            pass


def deliver(quote_id):
    with db.session() as conn:
        if not conn.execute("update owner_alert set delivery='sending' where quote_id=? and delivery='queued'",
                            (quote_id,)).rowcount:
            return
        contact, message = conn.execute("""select contact,message from owner_alert
            join owner_account using(token) where quote_id=?""", (quote_id,)).fetchone()
    state = "local"
    if configured(contact):
        try:
            send(contact, message)
            state = "submitted"
        except (OSError, ValueError, KeyError, smtplib.SMTPException):
            state = "failed"
    with db.session() as conn:
        conn.execute("update owner_alert set delivery=? where quote_id=?", (state, quote_id))
