#!/usr/bin/env python3
import argparse
import csv
import html
import mimetypes
import os
import re
import smtplib
import ssl
import sys
import time
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
DEFAULT_DELAY_SECONDS = 30

DEFAULT_RESUME_FILES = [
    "Suraj_Ravindra_Rao_Resume.pdf",
]

DEFAULT_MASTERS_TRANSCRIPT_FILES = [
    "Unoff_Masters_Transcript.pdf",
]

DEFAULT_BACHELORS_TRANSCRIPT_FILES = [
    "Bachelors_Transcript.pdf",
]

LINKEDIN_URL = "https://www.linkedin.com/in/suraj-ravindra-rao-701704194/"
PORTFOLIO_URL = "https://surajrao21.github.io/portfolio/index.html"
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
REQUIRED_COLUMNS = ["Full name", "Company", "Email"]
TRACKING_COLUMNS = ["Status", "Last sent at", "Error"]


def clean_value(value):
    return (value or "").strip()


def looks_like_email(value):
    return bool(EMAIL_RE.match(clean_value(value)))


def normalize_status(value):
    return clean_value(value).lower()


def ensure_tracking_columns(fieldnames):
    result = list(fieldnames or [])
    for col in TRACKING_COLUMNS:
        if col not in result:
            result.append(col)
    return result


def load_csv_rows(csv_path):
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        missing_columns = [col for col in REQUIRED_COLUMNS if col not in fieldnames]
        if missing_columns:
            raise ValueError("CSV is missing mandatory column(s): " + ", ".join(missing_columns))

        rows = []
        for row_number, row in enumerate(reader, start=2):
            # Make sure every row has all tracking columns, even if CSV did not.
            for col in TRACKING_COLUMNS:
                row.setdefault(col, "")
            row["_row_number"] = row_number
            rows.append(row)

    return rows, ensure_tracking_columns(fieldnames)


def write_csv_rows(csv_path, fieldnames, rows):
    csv_path = Path(csv_path)
    temp_path = csv_path.with_suffix(csv_path.suffix + ".tmp")
    output_rows = []
    for row in rows:
        clean_row = {field: row.get(field, "") for field in fieldnames}
        output_rows.append(clean_row)

    with open(temp_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(output_rows)

    temp_path.replace(csv_path)


def collect_recipients(rows):
    recipients = []
    skipped = []
    seen_emails = set()

    for idx, row in enumerate(rows):
        row_number = row.get("_row_number", idx + 2)
        full_name = clean_value(row.get("Full name"))
        company = clean_value(row.get("Company"))
        email = clean_value(row.get("Email")).lower()
        status = normalize_status(row.get("Status"))

        # Mandatory field checks.
        missing = []
        if not full_name:
            missing.append("Full name")
        if not company:
            missing.append("Company")
        if not email:
            missing.append("Email")
        if missing:
            row["Status"] = "Skipped"
            row["Error"] = "Missing mandatory field(s): " + ", ".join(missing)
            skipped.append((row_number, email or "(blank email)", row["Error"]))
            continue

        if not looks_like_email(email):
            row["Status"] = "Skipped"
            row["Error"] = "Invalid email format"
            skipped.append((row_number, email, row["Error"]))
            continue

        if status == "sent":
            skipped.append((row_number, email, "Already marked Sent"))
            continue

        if email in seen_emails:
            row["Status"] = "Skipped"
            row["Error"] = "Duplicate email in current CSV run"
            skipped.append((row_number, email, row["Error"]))
            continue

        seen_emails.add(email)
        recipients.append({
            "index": idx,
            "row": row_number,
            "full_name": full_name,
            "company": company,
            "email": email,
        })

    return recipients, skipped


def find_file(attachments_dir, exact_filename, default_filenames, label):
    attachments_dir = Path(attachments_dir)

    if exact_filename:
        file_path = attachments_dir / exact_filename
        if not file_path.exists():
            raise FileNotFoundError(f"{label} file not found: {file_path}")
        if file_path.stat().st_size == 0:
            raise FileNotFoundError(f"{label} file is empty: {file_path}")
        return file_path

    for filename in default_filenames:
        file_path = attachments_dir / filename
        if file_path.exists() and file_path.stat().st_size > 0:
            return file_path

    raise FileNotFoundError(
        f"Could not find {label}. Put this file in the attachments folder: "
        + ", ".join(default_filenames)
    )


def find_attachments(args):
    resume_path = find_file(
        args.attachments_dir,
        args.resume_filename,
        DEFAULT_RESUME_FILES,
        "resume PDF",
    )
    masters_path = find_file(
        args.attachments_dir,
        args.masters_transcript_filename,
        DEFAULT_MASTERS_TRANSCRIPT_FILES,
        "master's transcript PDF",
    )
    bachelors_path = find_file(
        args.attachments_dir,
        args.bachelors_transcript_filename,
        DEFAULT_BACHELORS_TRANSCRIPT_FILES,
        "bachelor's transcript PDF",
    )
    return [resume_path, masters_path, bachelors_path]


def build_subject(company):
    return f"Interested in Data/ML opportunities at {company} — available from June 29"


def build_plain_body(full_name, company):
    return f"""Hi {full_name},

I hope you're doing well. My name is Suraj Rao, and I recently completed my Master's in Data Science at Arizona State University (4.0 GPA) in May 2026. I'm reaching out because I'm interested in opportunities at {company}.

With a background in data engineering, machine learning, and NLP, I enjoy turning large, messy datasets into scalable, useful systems. As a Graduate Service Assistant at ASU, I built an end-to-end pipeline using Python, REST APIs, and Hugging Face transformers to scrape, classify, and structure metadata for 10,000+ research papers, cutting manual effort by ~60%. Earlier, at TCS, I designed 20+ enterprise integration pipelines on GCP using IBM ACE and ESQL, led migration of 15+ services to a modern architecture, and built dashboards using Grafana and Tableau for real-time system monitoring and data reporting.

I'm currently seeking full-time opportunities in Data Engineering, ML Engineering, or Applied AI, and will be available to start from June 29, 2026. I'd be glad to discuss how I could contribute to the team at {company} — and if you're not the right person, I'd appreciate any guidance on who I should reach out to.

I've attached my resume and transcripts for your reference.

Thank you for your time and consideration.

Best regards,
Suraj Ravindra Rao
surajrav@asu.edu
480-352-5083
Tempe, AZ
LinkedIn
Portfolio
"""


def build_html_body(full_name, company):
    safe_full_name = html.escape(full_name)
    safe_company = html.escape(company)

    return f"""
<html>
  <body style="font-family: Arial, sans-serif; font-size: 14px; line-height: 1.5; color: #222222;">
    <p>Hi {safe_full_name},</p>

    <p>I hope you're doing well. My name is Suraj Rao, and I recently completed my Master's in Data Science at Arizona State University (4.0 GPA) in May 2026. I'm reaching out because I'm interested in opportunities at {safe_company}.</p>

    <p>With a background in data engineering, machine learning, and NLP, I enjoy turning large, messy datasets into scalable, useful systems. As a Graduate Service Assistant at ASU, I built an end-to-end pipeline using Python, REST APIs, and Hugging Face transformers to scrape, classify, and structure metadata for 10,000+ research papers, cutting manual effort by ~60%. Earlier, at TCS, I designed 20+ enterprise integration pipelines on GCP using IBM ACE and ESQL, led migration of 15+ services to a modern architecture, and built dashboards using Grafana and Tableau for real-time system monitoring and data reporting.</p>

    <p>I'm currently seeking full-time opportunities in Data Engineering, ML Engineering, or Applied AI, and will be available to start from June 29, 2026. I'd be glad to discuss how I could contribute to the team at {safe_company} &mdash; and if you're not the right person, I'd appreciate any guidance on who I should reach out to.</p>

    <p>I've attached my resume and transcripts for your reference.</p>

    <p>Thank you for your time and consideration.</p>

    <p>
      Best regards,<br>
      Suraj Ravindra Rao<br>
      <a href="mailto:surajrav@asu.edu">surajrav@asu.edu</a><br>
      480-352-5083<br>
      Tempe, AZ<br>
      <a href="{html.escape(LINKEDIN_URL)}">LinkedIn</a><br>
      <a href="{html.escape(PORTFOLIO_URL)}">Portfolio</a>
    </p>
  </body>
</html>
"""


def attach_file(message, file_path):
    file_path = Path(file_path)
    content_type, _ = mimetypes.guess_type(str(file_path))
    if content_type is None:
        content_type = "application/octet-stream"
    maintype, subtype = content_type.split("/", 1)

    with open(file_path, "rb") as f:
        message.add_attachment(
            f.read(),
            maintype=maintype,
            subtype=subtype,
            filename=file_path.name,
        )


def build_message(sender_email, recipient, attachment_paths):
    full_name = recipient["full_name"]
    company = recipient["company"]
    to_email = recipient["email"]

    msg = EmailMessage()
    msg["From"] = sender_email
    msg["To"] = to_email
    msg["Subject"] = build_subject(company)

    plain_body = build_plain_body(full_name, company)
    html_body = build_html_body(full_name, company)

    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")

    for attachment_path in attachment_paths:
        attach_file(msg, attachment_path)

    return msg, plain_body


def preview_email(recipient, plain_body, attachment_paths):
    print("=" * 80)
    print(f"To: {recipient['email']}")
    print(f"Subject: {build_subject(recipient['company'])}")
    print("-" * 80)
    print(plain_body)
    print("Attachments:")
    for path in attachment_paths:
        print(f"- {Path(path).name}")
    print("=" * 80)
    print()


def write_log(log_file, row):
    log_path = Path(log_file)
    file_exists = log_path.exists()
    fieldnames = ["timestamp", "row", "full_name", "company", "email", "status", "attempts", "error"]
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


def send_one_message(sender_email, app_password, recipient, attachment_paths, timeout_seconds):
    msg, _ = build_message(sender_email, recipient, attachment_paths)
    context = ssl.create_default_context()
    with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=timeout_seconds) as server:
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(sender_email, app_password)
        server.send_message(msg)


def sleep_with_countdown(seconds):
    if seconds <= 0:
        return
    print(f"Waiting {seconds} second(s) before next email...")
    time.sleep(seconds)


def mark_row(rows, recipient, status, error=""):
    now = datetime.now().isoformat(timespec="seconds")
    row = rows[recipient["index"]]
    row["Status"] = status
    if status == "Sent":
        row["Last sent at"] = now
        row["Error"] = ""
    else:
        row["Error"] = error


def send_messages(sender_email, app_password, recipients, attachment_paths, rows, fieldnames, args):
    sent = 0
    failed = 0

    print("Sending emails...")
    print(f"Delay between emails: {args.delay_seconds} second(s)")
    print(f"Retries per email: {args.retries}")
    print(f"Log file: {args.log_file}")
    print(f"CSV tracking file: {args.csv}")
    print()

    for index, recipient in enumerate(recipients, start=1):
        success = False
        last_error = ""
        max_attempts = max(1, args.retries + 1)

        for attempt in range(1, max_attempts + 1):
            try:
                print(f"[{index}/{len(recipients)}] Sending to {recipient['email']} ({recipient['company']}) - attempt {attempt}/{max_attempts}")
                send_one_message(sender_email, app_password, recipient, attachment_paths, args.timeout_seconds)
                print(f"SUCCESS: Sent to {recipient['email']}")
                sent += 1
                success = True
                mark_row(rows, recipient, "Sent")
                write_csv_rows(args.csv, fieldnames, rows)
                write_log(args.log_file, {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "row": recipient.get("row", ""),
                    "full_name": recipient["full_name"],
                    "company": recipient["company"],
                    "email": recipient["email"],
                    "status": "sent",
                    "attempts": attempt,
                    "error": "",
                })
                break
            except smtplib.SMTPAuthenticationError as e:
                last_error = "SMTP authentication failed. Check EMAIL_USER and EMAIL_APP_PASSWORD."
                print(f"ERROR: {last_error}")
                print(f"Details: {e}")
                failed += 1
                mark_row(rows, recipient, "Failed", last_error)
                write_csv_rows(args.csv, fieldnames, rows)
                write_log(args.log_file, {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "row": recipient.get("row", ""),
                    "full_name": recipient["full_name"],
                    "company": recipient["company"],
                    "email": recipient["email"],
                    "status": "failed",
                    "attempts": attempt,
                    "error": last_error,
                })
                print("Stopping because authentication errors will fail for every recipient.")
                return sent, failed + (len(recipients) - index)
            except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, smtplib.SMTPDataError, TimeoutError, OSError) as e:
                last_error = f"Temporary/send error: {type(e).__name__}: {e}"
                print(f"WARNING: {last_error}")
                if attempt < max_attempts:
                    retry_wait = max(10, min(60, args.delay_seconds))
                    print(f"Retrying in {retry_wait} second(s)...")
                    time.sleep(retry_wait)
            except Exception as e:
                last_error = f"Unexpected error: {type(e).__name__}: {e}"
                print(f"ERROR: {last_error}")
                if attempt < max_attempts:
                    retry_wait = max(10, min(60, args.delay_seconds))
                    print(f"Retrying in {retry_wait} second(s)...")
                    time.sleep(retry_wait)

        if not success:
            failed += 1
            print(f"FAILED: Could not send to {recipient['email']} after {max_attempts} attempt(s)")
            mark_row(rows, recipient, "Failed", last_error)
            write_csv_rows(args.csv, fieldnames, rows)
            write_log(args.log_file, {
                "timestamp": datetime.now().isoformat(timespec="seconds"),
                "row": recipient.get("row", ""),
                "full_name": recipient["full_name"],
                "company": recipient["company"],
                "email": recipient["email"],
                "status": "failed",
                "attempts": max_attempts,
                "error": last_error,
            })
            if args.stop_on_error:
                print("Stopping because --stop-on-error was used.")
                return sent, failed + (len(recipients) - index)

        if index < len(recipients):
            sleep_with_countdown(args.delay_seconds)

    return sent, failed


def main():
    parser = argparse.ArgumentParser(description="Send personalized cold emails with resume and transcript attachments, with CSV tracking.")
    parser.add_argument("--csv", required=True, help="CSV file with mandatory columns: Full name, Company, Email. Optional tracking columns: Status, Last sent at, Error")
    parser.add_argument("--attachments-dir", default=".", help="Folder containing resume and transcript PDFs")
    parser.add_argument("--resume-filename", default=None, help="Optional exact resume PDF filename")
    parser.add_argument("--masters-transcript-filename", default=None, help="Optional exact master's transcript PDF filename")
    parser.add_argument("--bachelors-transcript-filename", default=None, help="Optional exact bachelor's transcript PDF filename")
    parser.add_argument("--send", action="store_true", help="Actually send emails. Without this, only previews are shown.")
    parser.add_argument("--delay-seconds", type=int, default=DEFAULT_DELAY_SECONDS, help=f"Delay between emails. Default: {DEFAULT_DELAY_SECONDS} seconds")
    parser.add_argument("--retries", type=int, default=2, help="Retries per email after the first attempt. Default: 2")
    parser.add_argument("--timeout-seconds", type=int, default=60, help="SMTP timeout in seconds. Default: 60")
    parser.add_argument("--log-file", default="email_send_log.csv", help="CSV log file for sent/failed results")
    parser.add_argument("--stop-on-error", action="store_true", help="Stop after the first failed recipient")
    parser.add_argument("--limit", type=int, default=None, help="Optional max number of unsent recipients to process")
    args = parser.parse_args()

    if args.delay_seconds < 0:
        print("Error: --delay-seconds cannot be negative.")
        sys.exit(1)
    if args.retries < 0:
        print("Error: --retries cannot be negative.")
        sys.exit(1)
    if args.timeout_seconds <= 0:
        print("Error: --timeout-seconds must be greater than 0.")
        sys.exit(1)

    try:
        rows, fieldnames = load_csv_rows(args.csv)
        recipients, skipped = collect_recipients(rows)
        if args.limit is not None:
            recipients = recipients[:args.limit]
        attachment_paths = find_attachments(args)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

    print(f"Loaded {len(recipients)} unsent valid recipient(s).")
    if skipped:
        print(f"Skipped {len(skipped)} row(s):")
        for row_number, email, reason in skipped:
            print(f"- Row {row_number}: {email} - {reason}")
    print("Using attachments:")
    for path in attachment_paths:
        print(f"- {path}")
    print()

    if not recipients:
        print("No unsent valid recipients found in CSV.")
        print("Rows with Status = Sent are skipped automatically.")
        return

    if not args.send:
        print("DRY RUN MODE - no emails will be sent and CSV will not be updated. Add --send to send emails.\n")
        for recipient in recipients:
            _, plain_body = build_message("surajrav@asu.edu", recipient, attachment_paths)
            preview_email(recipient, plain_body, attachment_paths)
        return

    sender_email = os.getenv("EMAIL_USER")
    app_password = os.getenv("EMAIL_APP_PASSWORD")

    if not sender_email or not app_password:
        print("Error: EMAIL_USER and EMAIL_APP_PASSWORD environment variables are required to send.")
        print("PowerShell example:")
        print('$env:EMAIL_USER="surajrav@asu.edu"')
        print('$env:EMAIL_APP_PASSWORD="your_app_password_here"')
        sys.exit(1)

    print("Before sending, confirm:")
    print(f"- Sender: {sender_email}")
    print(f"- Unsent recipients to send now: {len(recipients)}")
    print(f"- Delay: {args.delay_seconds} seconds between emails")
    print(f"- Attachments: {len(attachment_paths)} file(s)")
    print(f"- CSV will be updated after each email: {args.csv}")
    print("- Successfully sent rows will be marked Status = Sent")
    print()
    confirm = input(f"Type SEND to send {len(recipients)} email(s): ").strip()
    if confirm != "SEND":
        print("Cancelled. No emails sent and CSV was not updated.")
        return

    try:
        sent, failed = send_messages(sender_email, app_password, recipients, attachment_paths, rows, fieldnames, args)
        print(f"\nDone. Sent: {sent}, Failed: {failed}")
        print(f"CSV updated: {args.csv}")
        print(f"Log saved to: {args.log_file}")
    except KeyboardInterrupt:
        print("\nStopped by user. Some emails may have already been sent. Check the CSV Status column and the log file.")
        sys.exit(130)


if __name__ == "__main__":
    main()
