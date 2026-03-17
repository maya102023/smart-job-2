"""
Local email configuration (DO NOT COMMIT real secrets).

Option 3 (recommended): SendGrid
--------------------------------
1) Create a free SendGrid account
2) Verify a sender email in SendGrid
3) Create an API key
4) Fill the values below

SENDGRID_API_KEY = "..."
SENDGRID_FROM_EMAIL = "verified-sender@example.com"

SMTP fallback (optional)
-----------------------
If you prefer SMTP (Gmail/Outlook), fill these instead:

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USER = "your@gmail.com"
SMTP_PASSWORD = "app-password"
SMTP_FROM = "your@gmail.com"
"""

# --- SendGrid (recommended) ---
SENDGRID_API_KEY = ""
SENDGRID_FROM_EMAIL = ""

# --- SMTP fallback ---
SMTP_HOST = ""
SMTP_PORT = 587
SMTP_USER = ""
SMTP_PASSWORD = ""
SMTP_FROM = ""

