import os
import smtplib
import threading
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import jdatetime
import pytz
from dotenv import load_dotenv

from app.extensions import db
from app.models.contact_message import ContactMessage

load_dotenv()
sender_mail = os.getenv("SENDER_MAIL")
receiver_mail = os.getenv("RECEIVER_MAIL")
sender_password = os.getenv("SENDER_PASSWORD")

tehran_tz = pytz.timezone("Asia/Tehran")


def create_contact_message(data):
    try:
        message = ContactMessage(
            full_name=data.get("full_name"),
            phone_number=data.get("phone_number"),
            message=data.get("message"),
            submitted_at=db.func.now()
        )
        db.session.add(message)
        db.session.commit()

        submitted_at_local = message.submitted_at.astimezone(tehran_tz)

        jalali_time = jdatetime.datetime.fromgregorian(datetime=submitted_at_local)
        formatted_time = jalali_time.strftime("%Y/%m/%d - %H:%M")

        payload = f"""
        <html dir="rtl" lang="fa">
          <body style="font-family:Tahoma, Arial; background:#f9f9f9; padding:20px;">
            <div style="max-width:600px; margin:auto; background:white; border-radius:10px; padding:20px; box-shadow:0 2px 5px rgba(0,0,0,0.1);">
              <h2 style="color:#333; text-align:center;">پیام جدید از فرم تماس</h2>
              <hr style="margin:15px 0; border:0; border-top:1px solid #eee;">

              <p><b>نام کامل:</b> {data.get("full_name")}</p>
              <p><b>شماره تماس:</b> {data.get("phone_number")}</p>
              <p><b>متن پیام:</b><br>{data.get("message")}</p>
              <p><b>تاریخ ارسال:</b> {formatted_time}</p>
            </div>
          </body>
        </html>
        """

        send_email_async(
            subject="نظر مشتری",
            payload_html=payload,
            to_email=receiver_mail,
            from_email=sender_mail,
            password=sender_password)
        return {
            "message": {
                "fa": "پیام شما با موفقیت ثبت شد.",
                "en": "Your message has been successfully submitted."
            }
        }, 201
    except Exception as e:
        db.session.rollback()
        return {
            "error": {
                "fa": "خطا در ثبت پیام.",
                "en": "Failed to submit the message.",
                "detail": str(e)
            }
        }, 500


def send_email_async(*args, **kwargs):
    threading.Thread(target=send_email, args=args, kwargs=kwargs, daemon=True).start()


def send_email(
        subject,
        payload_html,
        to_email,
        from_email,
        password,
        smtp_server="smtp.gmail.com",
        port=587,
        reply_to=None,
        plain_fallback="این ایمیل دارای نسخه HTML است. اگر متن را نمی‌بینید، نمایش HTML را فعال کنید."
):
    msg = MIMEMultipart("alternative")
    msg["From"] = from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to

    # 1) Plain-text fallback (UTF-8)
    part_text = MIMEText(plain_fallback, "plain", "utf-8")

    # 2) HTML part (UTF-8)
    part_html = MIMEText(payload_html, "html", "utf-8")

    # Order matters: plain first, then HTML
    msg.attach(part_text)
    msg.attach(part_html)

    with smtplib.SMTP(smtp_server, port) as server:
        server.starttls()
        server.login(from_email, password)
        server.send_message(msg)

    print("Email sent successfully!")


def get_all_contact_messages(page=1, page_size=10, filters=None):
    try:
        query = ContactMessage.query

        if filters:
            if filters.get("phone_number"):
                query = query.filter(ContactMessage.phone_number.ilike(f"%{filters['phone_number']}%"))
            if filters.get("full_name"):
                query = query.filter(ContactMessage.full_name.ilike(f"%{filters['full_name']}%"))

        pagination = query.order_by(ContactMessage.submitted_at.desc()).paginate(
            page=page,
            per_page=page_size,
            error_out=False
        )

        return {
            "content": [m.to_dict() for m in pagination.items],
            "pageable": {
                "page": pagination.page,
                "page_size": pagination.per_page,
                "total_items": pagination.total,
                "total_pages": pagination.pages,
                "has_next": pagination.has_next,
                "has_prev": pagination.has_prev
            }
        }, 200
    except Exception as e:
        return {
            "error": {
                "fa": "خطا در دریافت پیام‌ها",
                "en": "Failed to fetch messages",
                "detail": str(e)
            }
        }, 500


def delete_contact_message(message_id):
    msg = ContactMessage.query.get(message_id)
    if not msg:
        return {
            "error": {
                "fa": "پیام یافت نشد.",
                "en": "Message not found."
            }
        }, 404
    db.session.delete(msg)
    db.session.commit()
    return {
        "message": {
            "fa": "پیام با موفقیت حذف شد.",
            "en": "Message successfully deleted."
        }
    }, 200


def get_message_by_id(message_id):
    message = ContactMessage.query.get(message_id)
    if not message:
        return {
            "error": {
                "fa": "پیام یافت نشد.",
                "en": "Message not found."
            }
        }, 404
    return {"message": message.to_dict()}, 200
