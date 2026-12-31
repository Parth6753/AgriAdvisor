"""
Equipment Return Reminder Scheduler
Run this script daily to send return reminders to users
"""
import os
import smtplib
import ssl
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
from flask import Flask

from config import config
from database import db
from models import EquipmentBooking

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_ENV_PATH = os.path.abspath(os.path.join(BASE_DIR, "..", "..", ".env"))
load_dotenv(ROOT_ENV_PATH)

SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_EMAIL = os.getenv("SMTP_EMAIL", "agriadvisor55@gmail.com")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")


def create_scheduler_app():
    """Create minimal Flask app for database queries."""
    env = os.getenv("FLASK_ENV", "development").lower()
    if env not in config:
        env = "development"
    app = Flask(__name__)
    app.config.from_object(config[env])
    db.init_app(app)
    return app

def send_return_reminder(email, equipment_name, return_date, phone):
    """Send equipment return reminder email"""
    try:
        subject = f"⚠️ Reminder: Return {equipment_name} Tomorrow"
        body = f"""
        <html>
        <body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
            <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd; border-radius: 10px;">
                <h2 style="color: #dc2626; text-align: center;">⚠️ Equipment Return Reminder</h2>
                
                <div style="background-color: #fef2f2; padding: 20px; border-radius: 8px; border-left: 4px solid #dc2626; margin: 20px 0;">
                    <h3 style="color: #991b1b; margin-top: 0;">Return Due Tomorrow!</h3>
                    <p style="font-size: 16px; margin: 10px 0;">
                        This is a friendly reminder that your rented equipment is due for return tomorrow.
                    </p>
                    
                    <table style="width: 100%; border-collapse: collapse; margin-top: 15px;">
                        <tr>
                            <td style="padding: 8px 0; font-weight: bold;">Equipment:</td>
                            <td style="padding: 8px 0;">{equipment_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; font-weight: bold;">Return Date:</td>
                            <td style="padding: 8px 0; color: #dc2626; font-weight: bold; font-size: 18px;">{return_date}</td>
                        </tr>
                        <tr>
                            <td style="padding: 8px 0; font-weight: bold;">Contact:</td>
                            <td style="padding: 8px 0;">{phone}</td>
                        </tr>
                    </table>
                </div>
                
                <div style="background-color: #dbeafe; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <p style="margin: 0; font-weight: bold; color: #1e40af;">📋 Return Instructions:</p>
                    <ul style="margin: 10px 0; padding-left: 20px; color: #1e3a8a;">
                        <li>Clean the equipment before return</li>
                        <li>Check for any damages</li>
                        <li>Return to the same location where you received it</li>
                        <li>Get a return receipt for your records</li>
                    </ul>
                </div>
                
                <div style="background-color: #fef3c7; padding: 15px; border-radius: 8px; margin: 20px 0;">
                    <p style="margin: 0; font-weight: bold; color: #92400e;">⏰ Late Return Policy:</p>
                    <p style="margin: 10px 0 0 0; color: #78350f;">
                        Late returns may incur additional charges. Please contact us if you need an extension.
                    </p>
                </div>
                
                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #ddd; text-align: center; color: #666;">
                    <p>Thank you for using AgriAdvisor Equipment Rental!</p>
                    <p style="font-size: 12px; margin-top: 10px;">For assistance, contact us at {SMTP_EMAIL}</p>
                    <p style="font-size: 12px;">This is an automated reminder. Please do not reply.</p>
                </div>
            </div>
        </body>
        </html>
        """
        
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = SMTP_EMAIL
        msg['To'] = email
        
        html_part = MIMEText(body, 'html')
        msg.attach(html_part)
        
        context = ssl.create_default_context()
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls(context=context)
            server.login(SMTP_EMAIL, SMTP_PASSWORD)
            server.send_message(msg)
        
        print(f"✅ Reminder email sent to {email} for {equipment_name}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send reminder to {email}: {e}")
        return False

def check_and_send_reminders():
    """Check all bookings and send reminders for equipment due tomorrow"""
    print("\n" + "="*60)
    print("🔍 Checking for equipment returns due tomorrow...")
    print("="*60)

    tomorrow_date = (datetime.now() + timedelta(days=1)).date()
    tomorrow = tomorrow_date.strftime('%Y-%m-%d')
    reminders_sent = 0

    app = create_scheduler_app()
    with app.app_context():
        due_bookings = EquipmentBooking.query.filter_by(
            return_date=tomorrow_date,
            status='active'
        ).all()

        for booking in due_bookings:
            if send_return_reminder(
                booking.email,
                booking.equipment_name,
                tomorrow,
                booking.phone
            ):
                reminders_sent += 1

    print(f"\n📅 Checking for returns due on: {tomorrow}")
    print(f"📧 Reminders sent: {reminders_sent}")
    print("\n" + "="*60)
    print("✅ Reminder check completed!")
    print("="*60 + "\n")

    return reminders_sent

if __name__ == "__main__":
    print("\n🚜 AgriAdvisor Equipment Return Reminder System")
    print("="*60)
    
    # Check SMTP configuration
    if not SMTP_PASSWORD or SMTP_PASSWORD == 'your-app-password-here':
        print("⚠️  WARNING: SMTP not configured!")
        print("   Please set SMTP_PASSWORD in the root .env file")
        print("   Reminders will not be sent until configured.")
    else:
        print("✅ SMTP configured")
    
    # Run reminder check
    reminders_sent = check_and_send_reminders()
    
    print(f"\n📊 Summary: {reminders_sent} reminder(s) sent")
    print("\n💡 Tip: Set up a cron job to run this script daily:")
    print("   0 9 * * * cd /path/to/backend && python equipment_reminder_scheduler.py")
