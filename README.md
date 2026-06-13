# Cold Email Sender

A Python script to send personalized cold emails for job outreach using Gmail SMTP.  
It reads contacts from a CSV file, sends an HTML email with clickable LinkedIn/Portfolio links, attaches resume/transcripts, updates the CSV after successful sends, and creates a send log.

## Features

- Sends personalized emails using:
  - Full name
  - Company
  - Email
- Uses an HTML email signature with clickable:
  - LinkedIn
  - Portfolio
- Attaches:
  - Resume
  - Master's transcript
  - Bachelor's transcript
- Requires mandatory fields:
  - `Full name`
  - `Company`
  - `Email`
- Skips invalid or incomplete rows.
- Adds tracking columns automatically:
  - `Status`
  - `Last sent at`
  - `Error`
- Marks successfully sent rows as:
  - `Status = Sent`
- Skips rows already marked as `Sent`.
- Adds a delay between emails.
- Retries failed sends.
- Creates a send log:
  - `email_send_log.csv`
- Supports dry-run preview before sending.

## Recommended folder structure

Keep your files in the same folder:

```text
cold-email-sender/
├── send_cold_emails_final.py
├── README.md
├── .gitignore
├── MailList_sample.csv
├── MailList.csv                  # private, do not commit
├── email_send_log.csv            # private, do not commit
├── Suraj_Ravindra_Rao_Resume.pdf # private, do not commit
├── Unoff_Masters_Transcript.pdf  # private, do not commit
└── Bachelors_Transcript.pdf      # private, do not commit
```

## Files to upload to GitHub

Upload only these files:

```text
README.md
.gitignore
send_cold_emails_final.py
MailList_sample.csv
```

Do **not** upload:

```text
MailList.csv
email_send_log.csv
Suraj_Ravindra_Rao_Resume.pdf
Unoff_Masters_Transcript.pdf
Bachelors_Transcript.pdf
.env
app_password.txt
```

## CSV format

The script expects a CSV file with these required columns:

```csv
Full name,Company,Email
Example Person,Example Company,example@example.com
Jane Smith,Sample Analytics Inc,jane.smith@example.com
```

A sample file is included:

```text
MailList_sample.csv
```

Your real file can be named:

```text
MailList.csv
```

After sending, the script will update the CSV and add tracking columns:

```csv
Full name,Company,Email,Status,Last sent at,Error
Example Person,Example Company,example@example.com,Sent,2026-06-12 16:54:00,
```

Rows with `Status = Sent` will be skipped in future runs.

## Required attachments

The script looks for these exact filenames in the attachments folder:

```text
Suraj_Ravindra_Rao_Resume.pdf
Unoff_Masters_Transcript.pdf
Bachelors_Transcript.pdf
```

Keep these files in the same folder as the script, or pass their folder using `--attachments-dir`.

## Gmail App Password setup

Do **not** use your normal Gmail/ASU password.

You need a Google App Password.

### Steps

1. Go to your Google Account security page:  
   <https://myaccount.google.com/security>

2. Turn on **2-Step Verification**.

3. Search for **App passwords**.

4. Create a new app password.

5. Use an app name such as:

```text
Python Cold Email Script
```

6. Google will generate a 16-character password.

Example format:

```text
abcd efgh ijkl mnop
```

When using it in PowerShell, remove spaces:

```text
abcdefghijklmnop
```

Never paste this password into the script, README, GitHub, or any public location.

## Set environment variables in PowerShell

Before sending, set your Gmail/ASU email and app password:

```powershell
$env:EMAIL_USER="surajrav@asu.edu"
$env:EMAIL_APP_PASSWORD="your16characterapppassword"
```

Replace `your16characterapppassword` with your real Google App Password.

## Preview emails before sending

Run this first. It does **not** send emails:

```powershell
python send_cold_emails_final.py --csv MailList.csv --attachments-dir .
```

Check:
- Recipient names
- Recipient emails
- Company names
- Subject lines
- Email body
- Attachments

## Send emails

After preview looks correct:

```powershell
python send_cold_emails_final.py --csv MailList.csv --attachments-dir . --send
```

The script will ask for confirmation:

```text
Type SEND to send email(s):
```

Type:

```text
SEND
```

## Delay between emails

The script uses a delay between emails to reduce spam risk.

Default delay:

```text
30 seconds
```

To set a custom delay:

```powershell
python send_cold_emails_final.py --csv MailList.csv --attachments-dir . --send --delay-seconds 60
```

## Retry behavior

If sending fails for a recipient, the script retries automatically.

Failed rows are not marked as `Sent`.

The error is saved in:
- `MailList.csv`
- `email_send_log.csv`

## Running the script again

After a successful send, the script updates your CSV:

```text
Status = Sent
```

Next time you run it, those rows are skipped.

To send new emails later:
1. Add new rows to `MailList.csv`.
2. Leave `Status` blank.
3. Run the script again.

The script will send only the new unsent rows.

## GitHub setup

### 1. Initialize Git

```powershell
git init
```

### 2. Check files

```powershell
git status
```

Make sure Git only shows safe files like:

```text
.gitignore
README.md
send_cold_emails_final.py
MailList_sample.csv
```

It should not show your real CSV, logs, resume, or transcripts.

### 3. Add safe files

```powershell
git add .gitignore README.md send_cold_emails_final.py MailList_sample.csv
```

### 4. Commit

```powershell
git commit -m "Initial commit: cold email sender"
```

### 5. Connect GitHub repo

Replace the repo URL with your actual GitHub repository URL:

```powershell
git branch -M main
git remote add origin https://github.com/SurajRao21/cold-email-sender.git
git push -u origin main
```

## Security checklist

Before pushing to GitHub, confirm that these are not staged:

```text
MailList.csv
email_send_log.csv
*.pdf
.env
app_password.txt
```

Run:

```powershell
git status
```

If any private file appears, do not push.

## Troubleshooting

### EMAIL_USER and EMAIL_APP_PASSWORD error

Set them again:

```powershell
$env:EMAIL_USER="surajrav@asu.edu"
$env:EMAIL_APP_PASSWORD="your16characterapppassword"
```

### SMTPAuthenticationError

Common causes:
- You used your normal password instead of an app password.
- The app password was typed incorrectly.
- 2-Step Verification is not enabled.
- Your account blocks app passwords.
- The app password was revoked.

### Attachments not found

Make sure these exact filenames exist:

```text
Suraj_Ravindra_Rao_Resume.pdf
Unoff_Masters_Transcript.pdf
Bachelors_Transcript.pdf
```

### Rows are skipped

Rows with this value are skipped:

```text
Status = Sent
```

Clear the status only if you intentionally want to resend.
