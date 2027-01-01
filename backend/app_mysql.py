"""
AgriAdvisor - MySQL Database Version
Complete backend with MySQL database integration
"""
import os
import sys
import ssl
import random
import secrets
import string
import smtplib
import bcrypt
import jwt
import requests
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from email_validator import validate_email, EmailNotValidError
from sqlalchemy import text

# Ensure backend directory is importable when loaded as backend.app_mysql (e.g. on Vercel)
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Import database and models
from database import db, init_db, test_connection
from models import User, OTP, Crop, IrrigationRecord, FarmTransaction, MarketPrice, LoginHistory, EquipmentBooking, GovernmentScheme
from config import config

# Initialize Flask app
STATIC_FOLDER = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'frontend'))
app = Flask(__name__, static_folder=STATIC_FOLDER, static_url_path='')

# Load configuration
default_env = 'production' if os.getenv('VERCEL') else 'development'
env = os.getenv('FLASK_ENV', default_env).lower()

if env not in config:
    raise ValueError(f"Invalid FLASK_ENV: {env}")

app.config.from_object(config[env])

if env == "production":
    config[env].validate()

# Initialize CORS
CORS(
    app,
    resources={
        r"/api/*": {
            "origins": app.config["CORS_ORIGINS"]
        }
    }
)

# Initialize database
init_db(app)

# Configuration shortcuts
SMTP_SERVER = app.config['SMTP_SERVER']
SMTP_PORT = app.config['SMTP_PORT']
SMTP_EMAIL = app.config['SMTP_EMAIL']
SMTP_PASSWORD = app.config['SMTP_PASSWORD']
JWT_SECRET = app.config['JWT_SECRET']
OTP_EXPIRATION_MINUTES = app.config['OTP_EXPIRATION_MINUTES']
OTP_MAX_ATTEMPTS = app.config['OTP_MAX_ATTEMPTS']

# Helper Functions

def get_json_body():
    """Safely parse JSON request body as a dictionary."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return None, (jsonify({'success': False, 'message': 'Invalid or missing JSON body'}), 400)
    return data, None


def get_authenticated_user_id():
    """Extract and verify user_id from Bearer JWT token."""
    auth_header = request.headers.get('Authorization', '')
    if not auth_header.startswith('Bearer '):
        return None, (jsonify({'success': False, 'message': 'No token provided'}), 401)

    parts = auth_header.split(' ', 1)
    token = parts[1].strip() if len(parts) > 1 else ''
    if not token:
        return None, (jsonify({'success': False, 'message': 'No token provided'}), 401)

    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    except jwt.ExpiredSignatureError:
        return None, (jsonify({'success': False, 'message': 'Token has expired'}), 401)
    except jwt.InvalidTokenError:
        return None, (jsonify({'success': False, 'message': 'Invalid token'}), 401)

    user_id = payload.get('user_id')
    if user_id is None:
        return None, (jsonify({'success': False, 'message': 'Invalid token payload'}), 401)

    return user_id, None


def parse_iso_date(value):
    """Parse an ISO date or datetime string into a date object."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError('Date must be a non-empty ISO date string')
    normalized = value.strip()
    if normalized.endswith('Z'):
        normalized = normalized[:-1] + '+00:00'
    return datetime.fromisoformat(normalized).date()


def log_login_activity(email, username, action, success=True, user_id=None):
    """Log user login activity"""
    try:
        history = LoginHistory(
            user_id=user_id,
            email=email,
            username=username,
            action=action,
            success=success,
            ip_address=request.remote_addr if request else 'unknown',
            user_agent=request.headers.get('User-Agent', '')[:255] if request else ''
        )
        db.session.add(history)
        db.session.commit()
    except Exception as e:
        print(f"Failed to log activity: {e}")
        db.session.rollback()

class EmailService:
    """Handle email operations"""
    
    @staticmethod
    def send_otp_email(recipient_email, otp):
        """Send OTP via Gmail SMTP"""
        try:
            print(f"📧 Attempting to send OTP to: {recipient_email}")
            
            if not SMTP_EMAIL or not SMTP_PASSWORD:
                print("❌ SMTP Error: Email or Password not configured")
                return False, "SMTP not configured"
            
            msg = MIMEMultipart('alternative')
            msg['From'] = SMTP_EMAIL
            msg['To'] = recipient_email
            msg['Subject'] = "AgriAdvisor - Email Verification Code"
            
            text_body = f"""
AgriAdvisor - Email Verification

Your verification code is: {otp}

This code is valid for {OTP_EXPIRATION_MINUTES} minutes.

If you didn't request this code, please ignore this email.
"""
            
            html_body = f"""
<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; background-color: #f5f5f5; padding: 20px;">
    <div style="background: linear-gradient(135deg, #4CAF50 0%, #45a049 100%); padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
        <h1 style="color: white; margin: 0;">AgriAdvisor</h1>
    </div>
    <div style="background: white; padding: 40px; border-radius: 0 0 10px 10px;">
        <h2 style="color: #333;">Email Verification Required</h2>
        <div style="background: #f8f9fa; border: 3px solid #4CAF50; border-radius: 10px; padding: 20px; text-align: center; margin: 20px 0;">
            <div style="font-family: 'Courier New', monospace; font-weight: bold; color: #4CAF50;">
                <div style="font-size: 48px; letter-spacing: 12px; margin-bottom: 5px;">{otp[:3]}</div>
                <div style="font-size: 48px; letter-spacing: 12px;">{otp[3:]}</div>
            </div>
            <p style="color: #999; margin: 15px 0 0 0; font-size: 12px;">Valid for {OTP_EXPIRATION_MINUTES} minutes</p>
        </div>
    </div>
</body>
</html>
"""
            
            msg.attach(MIMEText(text_body, 'plain', 'utf-8'))
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            context = ssl.create_default_context()
            print(f"🔗 Connecting to SMTP Server: {SMTP_SERVER}:{SMTP_PORT}...")
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as server:
                server.starttls(context=context)
                print(f"🔑 Logging in to SMTP as: {SMTP_EMAIL}...")
                server.login(SMTP_EMAIL, SMTP_PASSWORD)
                print("📤 Sending OTP mail...")
                server.sendmail(SMTP_EMAIL, recipient_email, msg.as_string())
            
            print("✅ OTP email sent successfully!")
            return True, "OTP sent successfully"
            
        except Exception as e:
            print(f"❌ Failed to send OTP email: {str(e)}")
            return False, f"Failed to send email: {str(e)}"

    @staticmethod
    def send_booking_confirmation(recipient_email, booking_data):
        """Send professional HTML booking receipt"""
        try:
            print(f"📧 Attempting to send booking confirmation to: {recipient_email}")
            
            if not SMTP_EMAIL or not SMTP_PASSWORD:
                print("❌ SMTP Error: Email or Password not configured")
                return False, "SMTP not configured"
            
            if not isinstance(recipient_email, str) or "@" not in recipient_email:
                print(f"❌ SMTP Error: Invalid recipient email: {recipient_email}")
                return False, f"Invalid recipient email: {recipient_email}"
            
            msg = MIMEMultipart('alternative')
            msg['From'] = SMTP_EMAIL
            msg['To'] = recipient_email
            msg['Subject'] = f"Booking Confirmation: {booking_data.get('equipmentName', 'Equipment')} - AgriAdvisor"
            
            # Extract data
            name = booking_data.get('equipmentName', 'Equipment')
            icon = booking_data.get('equipmentIcon', '🚜')
            start = booking_data.get('startDate', 'N/A')
            end = booking_data.get('returnDate', 'N/A')
            days = booking_data.get('numDays', 1)
            price = booking_data.get('price', 0)
            total = booking_data.get('totalAmount', 0)
            address = booking_data.get('address', 'N/A')
            phone = booking_data.get('phone', 'N/A')
            
            # Plain text version for fallback
            text_body = f"""
Confirmation: {name} - AgriAdvisor

Your equipment rental has been successfully scheduled.

Details:
- Equipment: {name}
- Duration: {days} Days ({start} to {end})
- Total Amount: ₹{total}
- Delivery Address: {address}
- Contact Phone: {phone}

Thank you for choosing AgriAdvisor!
"""
            
            html_body = f"""
<!DOCTYPE html>
<html>
<body style="font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; max-width: 600px; margin: 0 auto; background-color: #f0f4f8; padding: 20px;">
    <div style="background: linear-gradient(135deg, #1e40af 0%, #3b82f6 100%); padding: 40px; text-align: center; border-radius: 20px 20px 0 0; box-shadow: 0 4px 6px rgba(0,0,0,0.1);">
        <div style="font-size: 64px; margin-bottom: 10px;">{icon}</div>
        <h1 style="color: white; margin: 0; font-size: 32px; font-weight: 800; text-transform: uppercase; letter-spacing: 2px;">Booking Confirmed!</h1>
        <p style="color: rgba(255,255,255,0.9); margin-top: 5px; font-size: 18px;">AgriAdvisor Rental Service</p>
    </div>
    
    <div style="background: white; padding: 40px; border-radius: 0 0 20px 20px; box-shadow: 0 10px 15px rgba(0,0,0,0.05);">
        <div style="border-bottom: 2px solid #e2e8f0; padding-bottom: 30px; margin-bottom: 30px;">
            <h2 style="color: #1e293b; margin: 0 0 15px 0; font-size: 24px;">Hello,</h2>
            <p style="color: #64748b; font-size: 16px; line-height: 1.6; margin: 0;">Your equipment rental has been successfully scheduled. Below are your booking details for reference.</p>
        </div>

        <div style="background: #f8fafc; border-radius: 15px; padding: 25px; margin-bottom: 30px;">
            <table style="width: 100%; border-collapse: collapse;">
                <tr>
                    <td style="color: #94a3b8; font-size: 14px; padding-bottom: 5px;">EQUIPMENT</td>
                    <td style="color: #94a3b8; font-size: 14px; padding-bottom: 5px; text-align: right;">DURATION</td>
                </tr>
                <tr>
                    <td style="color: #1e293b; font-size: 18px; font-weight: 700;">{name}</td>
                    <td style="color: #2563eb; font-size: 18px; font-weight: 700; text-align: right;">{days} Days</td>
                </tr>
            </table>
            
            <div style="margin-top: 20px; padding-top: 20px; border-top: 1px dashed #cbd5e1;">
                <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                    <span style="color: #64748b;">Start Date:</span>
                    <span style="color: #1e293b; font-weight: 600; float: right;">{start}</span>
                </div>
                <div style="clear: both;"></div>
                <div style="display: flex; justify-content: space-between; margin-bottom: 15px;">
                    <span style="color: #64748b;">Return Date:</span>
                    <span style="color: #1e293b; font-weight: 600; float: right;">{end}</span>
                </div>
                <div style="clear: both;"></div>
            </div>
        </div>

        <div style="background: #eff6ff; border: 2px solid #bfdbfe; border-radius: 15px; padding: 25px; margin-bottom: 30px;">
            <div style="display: flex; justify-content: space-between; margin-bottom: 10px;">
                <span style="color: #1e40af; font-weight: 600;">Rate:</span>
                <span style="color: #1e40af; font-weight: 600; float: right;">₹{price}/day</span>
            </div>
            <div style="clear: both;"></div>
            <div style="margin-top: 15px; padding-top: 15px; border-top: 2px solid #bfdbfe;">
                <div style="display: flex; justify-content: space-between;">
                    <span style="color: #1e3a8a; font-size: 20px; font-weight: 800;">TOTAL AMOUNT</span>
                    <span style="color: #1e3a8a; font-size: 24px; font-weight: 900; float: right;">₹{total}</span>
                </div>
                <div style="clear: both;"></div>
            </div>
        </div>

        <div style="margin-bottom: 30px;">
            <h3 style="color: #1e293b; font-size: 16px; margin-bottom: 10px; text-transform: uppercase; letter-spacing: 1px;">Delivery Details</h3>
            <div style="background: white; border: 1px solid #e2e8f0; border-radius: 10px; padding: 20px;">
                <p style="color: #64748b; font-size: 14px; margin: 0 0 10px 0;"><strong style="color: #1e293b;">Address:</strong><br>{address}</p>
                <p style="color: #64748b; font-size: 14px; margin: 0;"><strong style="color: #1e293b;">Phone:</strong><br>{phone}</p>
            </div>
        </div>

        <div style="text-align: center; padding-top: 20px; border-top: 2px solid #f1f5f9;">
            <p style="color: #94a3b8; font-size: 12px; margin-bottom: 5px;">&copy; 2026 AgriAdvisor. All rights reserved.</p>
            <p style="color: #94a3b8; font-size: 12px; margin: 0;">This is an automated receipt. No signature required.</p>
        </div>
    </div>
</body>
</html>
"""
            msg.attach(MIMEText(text_body, 'plain', 'utf-8'))
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            print(f"🔗 Connecting to SMTP Server: {SMTP_SERVER}:{SMTP_PORT}...")
            context = ssl.create_default_context()
            with smtplib.SMTP(SMTP_SERVER, SMTP_PORT, timeout=30) as server:
                server.starttls(context=context)
                print(f"🔑 Logging in to SMTP as: {SMTP_EMAIL}...")
                server.login(SMTP_EMAIL, SMTP_PASSWORD)
                print("📤 Sending mail...")
                server.sendmail(SMTP_EMAIL, recipient_email, msg.as_string())
            
            print("✅ Booking confirmation email sent successfully!")
            return True, "Confirmation email sent"
            
        except Exception as e:
            print(f"❌ Failed to send booking email: {str(e)}")
            return False, f"Failed to send email: {str(e)}"

class AuthService:
    """Handle authentication operations"""
    
    @staticmethod
    def generate_otp(length=6):
        return ''.join(random.choices(string.digits, k=length))
    
    @staticmethod
    def hash_password(password):
        return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    @staticmethod
    def verify_password(password, password_hash):
        return bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8'))
    
    @staticmethod
    def generate_jwt(user_id, email):
        payload = {
            'user_id': user_id,
            'email': email,
            'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS']),
            'iat': datetime.utcnow()
        }
        return jwt.encode(payload, JWT_SECRET, algorithm='HS256')

# API Routes

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Test database connection
        db.session.execute(text('SELECT 1'))
        db_status = 'connected'
    except Exception:
        db.session.rollback()
        db_status = 'disconnected'
    
    return jsonify({
        'status': 'healthy',
        'service': 'AgriAdvisor MySQL Application',
        'timestamp': datetime.now().isoformat(),
        'database': db_status,
        'smtp_configured': bool(SMTP_EMAIL and SMTP_PASSWORD)
    })

# Serve frontend files
@app.route('/')
def index():
    return send_from_directory(STATIC_FOLDER, 'splash.html')

@app.route('/index.html')
def login_page():
    return send_from_directory(STATIC_FOLDER, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory(STATIC_FOLDER, path)

# Authentication Endpoints

@app.route('/api/auth/config', methods=['GET'])
def auth_config():
    """Return public client-side auth configuration"""
    return jsonify({
        'success': True,
        'google_client_id': app.config.get('GOOGLE_CLIENT_ID', '').strip()
    })


@app.route('/api/auth/check-user', methods=['POST'])
def check_user():
    """Check if username or email already exists"""
    try:
        data, err = get_json_body()
        if err:
            return err
        username = str(data.get('username') or '').strip()
        email = str(data.get('email') or '').strip().lower()
        
        if not username and not email:
            return jsonify({'success': False, 'message': 'Username or email is required'}), 400
        
        if username:
            user = User.query.filter_by(username=username).first()
            if user:
                return jsonify({'success': True, 'exists': True, 'message': 'Username already taken'})
        
        if email:
            user = User.query.filter_by(email=email).first()
            if user:
                return jsonify({'success': True, 'exists': True, 'message': 'Email already registered'})
        
        return jsonify({'success': True, 'exists': False, 'message': 'Available'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/auth/send-otp', methods=['POST'])
def send_otp():
    """Send OTP to email"""
    try:
        data, err = get_json_body()
        if err:
            return err
        email = str(data.get('email') or '').strip().lower()
        
        if not email:
            return jsonify({'success': False, 'message': 'Email is required'}), 400
        
        if not email.endswith('@gmail.com'):
            return jsonify({'success': False, 'message': 'Only Gmail addresses are supported'}), 400
        
        # Generate OTP
        otp_code = AuthService.generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=OTP_EXPIRATION_MINUTES)
        
        # Delete old verification OTPs for this email
        OTP.query.filter_by(identifier=email, purpose='verification').delete()
        
        # Store new OTP
        otp = OTP(
            identifier=email,
            otp_code=otp_code,
            purpose='verification',
            expires_at=expires_at
        )
        db.session.add(otp)
        db.session.commit()
        
        # Send OTP email
        success, message = EmailService.send_otp_email(email, otp_code)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Verification code sent to {email}',
                'expires_in_minutes': OTP_EXPIRATION_MINUTES
            })
        else:
            return jsonify({'success': False, 'message': message}), 500
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/auth/verify-otp', methods=['POST'])
def verify_otp():
    """Verify OTP code"""
    try:
        data, err = get_json_body()
        if err:
            return err
        email = str(data.get('email') or '').strip().lower()
        otp_code = str(data.get('otp') or '').strip()
        
        if not email or not otp_code:
            return jsonify({'success': False, 'message': 'Email and OTP are required'}), 400
        
        # Get OTP
        otp = OTP.query.filter_by(
            identifier=email,
            purpose='verification',
            is_used=False
        ).order_by(OTP.created_at.desc()).first()
        
        if not otp:
            return jsonify({'success': False, 'message': 'No OTP found for this email'}), 400
        
        # Check expiration
        if otp.is_expired():
            db.session.delete(otp)
            db.session.commit()
            return jsonify({'success': False, 'message': 'OTP has expired'}), 400
        
        # Check attempts
        if otp.attempts >= OTP_MAX_ATTEMPTS:
            db.session.delete(otp)
            db.session.commit()
            return jsonify({'success': False, 'message': 'Too many attempts'}), 400
        
        # Verify OTP
        if otp.otp_code == otp_code:
            otp.is_used = True
            db.session.commit()
            return jsonify({
                'success': True,
                'message': 'Email verified successfully',
                'email': email
            })
        else:
            otp.attempts += 1
            db.session.commit()
            return jsonify({
                'success': False,
                'message': f'Invalid OTP. {OTP_MAX_ATTEMPTS - otp.attempts} attempts remaining'
            }), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/auth/register', methods=['POST'])
def register():
    """Register new user"""
    try:
        data, err = get_json_body()
        if err:
            return err
        username = str(data.get('username') or '').strip()
        email = str(data.get('email') or '').strip().lower()
        password = data.get('password') or ''
        phone = str(data.get('phone') or '').strip()
        
        if not username or not email or not password:
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        if not isinstance(password, str):
            return jsonify({'success': False, 'message': 'Invalid password'}), 400
        
        # Validate email
        try:
            valid = validate_email(email)
            email = valid.normalized
        except EmailNotValidError as e:
            return jsonify({'success': False, 'message': f'Invalid email: {str(e)}'}), 400
        
        if len(password) < 6:
            return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400
        
        # Check if user exists
        if User.query.filter_by(email=email).first():
            log_login_activity(email, username, 'register_failed_duplicate', False)
            return jsonify({'success': False, 'message': 'Email already registered'}), 400
        
        if User.query.filter_by(username=username).first():
            log_login_activity(email, username, 'register_failed_duplicate', False)
            return jsonify({'success': False, 'message': 'Username already taken'}), 400
        
        # Create user
        user = User(
            username=username,
            email=email,
            password_hash=AuthService.hash_password(password),
            phone=phone,
            is_verified=True
        )
        
        db.session.add(user)
        db.session.commit()
        
        log_login_activity(email, username, 'register', True, user.user_id)
        
        # Generate JWT
        token = AuthService.generate_jwt(user.user_id, email)
        
        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'user': user.to_dict(),
            'token': token
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/auth/login', methods=['POST'])
def login():
    """User login"""
    try:
        data, err = get_json_body()
        if err:
            return err
        username = str(data.get('username') or '').strip()
        password = data.get('password') or ''
        
        if not username or not password or not isinstance(password, str):
            return jsonify({'success': False, 'message': 'Username and password required'}), 400
        
        # Find user
        user = User.query.filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if not user:
            log_login_activity(username, username, 'login_failed_user_not_found', False)
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
        
        # Verify password
        if not AuthService.verify_password(password, user.password_hash):
            log_login_activity(user.email, user.username, 'login_failed_wrong_password', False, user.user_id)
            return jsonify({'success': False, 'message': 'Invalid credentials'}), 401
        
        # Update last login
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        log_login_activity(user.email, user.username, 'login', True, user.user_id)
        
        # Generate JWT
        token = AuthService.generate_jwt(user.user_id, user.email)
        
        return jsonify({
            'success': True,
            'message': 'Login successful',
            'user': user.to_dict(),
            'token': token
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/auth/google-login', methods=['POST'])
def google_login():
    """Google OAuth login"""
    try:
        data, err = get_json_body()
        if err:
            return err
        email = str(data.get('email') or '').strip().lower()
        name = str(data.get('name') or '').strip()
        google_id = data.get('google_id')
        
        if not email or not google_id:
            return jsonify({'success': False, 'message': 'Email and Google ID required'}), 400
        
        # Check if user exists
        user = User.query.filter_by(email=email).first()
        
        if user:
            # User exists, log them in
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            log_login_activity(email, user.username, 'google_login', True, user.user_id)
        else:
            # Create new user
            # Generate username from email
            username = email.split('@')[0]
            base_username = username
            counter = 1
            
            # Ensure unique username
            while User.query.filter_by(username=username).first():
                username = f"{base_username}{counter}"
                counter += 1
            
            # Create user with random password (they'll use Google to login)
            random_password = secrets.token_urlsafe(32)
            
            user = User(
                username=username,
                email=email,
                password_hash=AuthService.hash_password(random_password),
                full_name=name,
                is_verified=True  # Google email is already verified
            )
            
            db.session.add(user)
            db.session.commit()
            
            log_login_activity(email, username, 'google_register', True, user.user_id)
        
        # Generate JWT
        token = AuthService.generate_jwt(user.user_id, user.email)
        
        return jsonify({
            'success': True,
            'message': 'Google login successful',
            'user': user.to_dict(),
            'token': token
        })
        
    except Exception as e:
        db.session.rollback()
        print(f"Google login error: {e}")
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

# Continue in next part due to length...

# Password Reset Endpoints

@app.route('/api/auth/forgot-password', methods=['POST'])
def forgot_password():
    """Send OTP for password reset"""
    try:
        data, err = get_json_body()
        if err:
            return err
        email = str(data.get('email') or '').strip().lower()
        
        if not email:
            return jsonify({'success': False, 'message': 'Email is required'}), 400
        
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({'success': False, 'message': 'Email not registered'}), 404
        
        # Generate OTP
        otp_code = AuthService.generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=OTP_EXPIRATION_MINUTES)
        
        # Delete old OTPs
        OTP.query.filter_by(identifier=email, purpose='password_reset').delete()
        
        # Store new OTP
        otp = OTP(
            identifier=email,
            otp_code=otp_code,
            purpose='password_reset',
            expires_at=expires_at
        )
        db.session.add(otp)
        db.session.commit()
        
        # Send OTP email
        success, message = EmailService.send_otp_email(email, otp_code)
        
        if success:
            log_login_activity(email, user.username, 'password_reset_otp_sent', True, user.user_id)
            return jsonify({
                'success': True,
                'message': f'Password reset code sent to {email}',
                'expires_in_minutes': OTP_EXPIRATION_MINUTES
            })
        else:
            return jsonify({'success': False, 'message': message}), 500
            
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/auth/reset-password', methods=['POST'])
def reset_password():
    """Reset password after OTP verification"""
    try:
        data, err = get_json_body()
        if err:
            return err
        email = str(data.get('email') or '').strip().lower()
        otp_code = str(data.get('otp') or '').strip()
        new_password = data.get('new_password') or ''
        
        if not email or not otp_code or not new_password:
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        if not isinstance(new_password, str) or len(new_password) < 6:
            return jsonify({'success': False, 'message': 'Password must be at least 6 characters'}), 400
        
        # Verify OTP
        otp = OTP.query.filter_by(
            identifier=email,
            purpose='password_reset',
            is_used=False
        ).order_by(OTP.created_at.desc()).first()
        
        if not otp:
            return jsonify({'success': False, 'message': 'Invalid or expired OTP'}), 400
        
        if otp.is_expired():
            db.session.delete(otp)
            db.session.commit()
            return jsonify({'success': False, 'message': 'OTP has expired'}), 400
        
        if otp.attempts >= OTP_MAX_ATTEMPTS:
            db.session.delete(otp)
            db.session.commit()
            return jsonify({'success': False, 'message': 'Too many attempts'}), 400
        
        if otp.otp_code != otp_code:
            otp.attempts += 1
            db.session.commit()
            return jsonify({
                'success': False,
                'message': f'Invalid OTP. {OTP_MAX_ATTEMPTS - otp.attempts} attempts remaining'
            }), 400
        
        # Update password
        user = User.query.filter_by(email=email).first()
        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 404
        
        user.password_hash = AuthService.hash_password(new_password)
        otp.is_used = True
        db.session.commit()
        
        log_login_activity(email, user.username, 'password_reset_success', True, user.user_id)
        
        return jsonify({
            'success': True,
            'message': 'Password reset successful'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

# Market Prices API
def fetch_live_market_prices(state='', commodity='', limit=1000):
    """Fetch live commodity prices from data.gov.in when DATA_GOV_API_KEY is configured."""
    api_key = app.config.get('DATA_GOV_API_KEY', '')
    if not api_key:
        return []

    api_url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
    params = {
        'api-key': api_key,
        'format': 'json',
        'limit': limit,
        'offset': 0
    }
    if state:
        params['filters[state]'] = state
    if commodity:
        params['filters[commodity]'] = commodity

    response = requests.get(api_url, params=params, timeout=10)
    if response.status_code == 200:
        return response.json().get('records', [])
    return []


@app.route('/api/market-prices', methods=['GET'])
def get_market_prices():
    """Get real-time market prices from government APIs, MySQL cache, or fallback"""
    try:
        state = request.args.get('state', '').strip()
        commodity = request.args.get('commodity', '').strip()

        # 1. Try live government API (data.gov.in)
        try:
            records = fetch_live_market_prices(state=state, commodity=commodity)
            if records:
                # Cache latest records in MySQL for offline/fallback resilience
                try:
                    today = datetime.utcnow().date()
                    for rec in records[:50]:
                        comm = str(rec.get('commodity') or '').strip()
                        st = str(rec.get('state') or 'India').strip()
                        raw_price = rec.get('modal_price') or rec.get('max_price') or rec.get('min_price')
                        if comm and raw_price:
                            try:
                                price_val = float(raw_price)
                            except (TypeError, ValueError):
                                continue
                            db.session.add(MarketPrice(
                                commodity=comm,
                                category=rec.get('variety'),
                                state=st,
                                market=rec.get('market'),
                                price=price_val,
                                unit='Quintal',
                                price_date=today,
                                source='data.gov.in'
                            ))
                    db.session.commit()
                except Exception as cache_err:
                    db.session.rollback()
                    print(f"Market price cache warning: {cache_err}")

                return jsonify({
                    'success': True,
                    'data': records,
                    'count': len(records),
                    'source': 'data.gov.in (Government of India)',
                    'is_real_time': True
                })
        except Exception as e:
            print(f"API Error: {e}")

        # 2. Fallback to MySQL cached market_prices table
        query = MarketPrice.query
        if state:
            query = query.filter(MarketPrice.state.ilike(state))
        if commodity:
            query = query.filter(MarketPrice.commodity.ilike(f"%{commodity}%"))
        db_records = query.order_by(MarketPrice.price_date.desc()).limit(200).all()
        if db_records:
            formatted = [
                {
                    'commodity': r.commodity,
                    'state': r.state,
                    'market': r.market or '',
                    'modal_price': str(int(float(r.price))),
                    'unit': r.unit,
                    'price_date': r.price_date.isoformat() if r.price_date else None
                }
                for r in db_records
            ]
            return jsonify({
                'success': True,
                'data': formatted,
                'count': len(formatted),
                'source': 'MySQL Database',
                'is_real_time': False
            })

        # 3. Final fallback to sample data
        sample_data = get_sample_market_data(state, commodity)

        return jsonify({
            'success': True,
            'data': sample_data,
            'count': len(sample_data),
            'source': 'Sample Data',
            'is_real_time': False
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

def get_sample_market_data(state='', commodity=''):
    """Get sample market data"""
    all_data = [
        {"commodity": "Wheat", "state": "Punjab", "market": "Ludhiana", "modal_price": "2150", "unit": "Quintal"},
        {"commodity": "Rice", "state": "Punjab", "market": "Amritsar", "modal_price": "3800", "unit": "Quintal"},
        {"commodity": "Tomato", "state": "Maharashtra", "market": "Pune", "modal_price": "40", "unit": "Quintal"},
        {"commodity": "Onion", "state": "Maharashtra", "market": "Nashik", "modal_price": "35", "unit": "Quintal"},
        {"commodity": "Potato", "state": "Uttar Pradesh", "market": "Agra", "modal_price": "18", "unit": "Quintal"},
    ]
    
    if state:
        all_data = [item for item in all_data if item['state'].lower() == state.lower()]
    if commodity:
        all_data = [item for item in all_data if commodity.lower() in item['commodity'].lower()]
    
    return all_data

# Government Schemes API
@app.route('/api/government-schemes', methods=['GET'])
def get_government_schemes():
    """Get active government schemes from live data.gov.in resource (if configured), MySQL, or curated fallback"""
    api_key = app.config.get('DATA_GOV_API_KEY', '')
    schemes_resource_id = os.getenv('DATA_GOV_SCHEMES_RESOURCE_ID', '').strip()

    if api_key and schemes_resource_id:
        try:
            res = requests.get(
                f"https://api.data.gov.in/resource/{schemes_resource_id}",
                params={'api-key': api_key, 'format': 'json', 'limit': 100},
                timeout=10
            )
            if res.status_code == 200:
                records = res.json().get('records', [])
                if records:
                    live_schemes = [
                        {
                            'id': idx + 1,
                            'name': r.get('scheme_name') or r.get('name') or 'Government Scheme',
                            'category': str(r.get('category') or r.get('scheme_type') or 'subsidy').lower(),
                            'ministry': r.get('ministry') or 'Ministry of Agriculture',
                            'launched': str(r.get('launched') or 'Active'),
                            'benefits': r.get('benefits') or r.get('description') or '',
                            'eligibility': r.get('eligibility') or 'All farmers',
                            'website': r.get('website') or 'https://www.myscheme.gov.in/',
                            'helpline': r.get('helpline') or '1800-180-1551',
                            'status': r.get('status') or 'Active',
                            'budget': r.get('budget') or 'Government Funded',
                            'beneficiaries': r.get('beneficiaries') or 'All India',
                        }
                        for idx, r in enumerate(records)
                    ]
                    return jsonify({
                        'success': True,
                        'schemes': live_schemes,
                        'total': len(live_schemes),
                        'source': 'data.gov.in',
                        'is_real_time': True
                    })
        except Exception as e:
            print(f"Government schemes API warning: {e}")

    try:
        db_schemes = GovernmentScheme.query.filter_by(is_active=True).all()
        if db_schemes:
            schemes_list = [s.to_dict() for s in db_schemes]
            return jsonify({
                'success': True,
                'schemes': schemes_list,
                'total': len(schemes_list),
                'source': 'MySQL Database',
                'is_real_time': False
            })
    except Exception as e:
        print(f"Government schemes DB warning: {e}")

    schemes = [
        {
            "id": 1,
            "name": "PM-KISAN (Pradhan Mantri Kisan Samman Nidhi)",
            "category": "subsidy",
            "ministry": "Ministry of Agriculture",
            "launched": "2019",
            "benefits": "₹6,000 per year in three equal installments",
            "eligibility": "All landholding farmer families",
            "website": "https://pmkisan.gov.in/",
            "helpline": "155261",
            "status": "Active",
            "budget": "₹75,000 crore",
            "beneficiaries": "11+ crore farmers"
        },
        {
            "id": 2,
            "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
            "category": "insurance",
            "ministry": "Ministry of Agriculture",
            "launched": "2016",
            "benefits": "Up to 90% premium subsidy, comprehensive risk coverage",
            "eligibility": "All farmers growing notified crops",
            "website": "https://pmfby.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹15,500 crore",
            "beneficiaries": "5.5+ crore farmers"
        },
        {
            "id": 3,
            "name": "Kisan Credit Card (KCC)",
            "category": "loan",
            "ministry": "Ministry of Agriculture & Financial Services",
            "launched": "1998",
            "benefits": "Interest subvention of 2%, up to ₹3 lakh at 7% interest",
            "eligibility": "All farmers including tenant farmers and sharecroppers",
            "website": "https://www.india.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹2 lakh crore",
            "beneficiaries": "7+ crore farmers"
        },
        {
            "id": 4,
            "name": "Soil Health Card Scheme",
            "category": "training",
            "ministry": "Ministry of Agriculture",
            "launched": "2015",
            "benefits": "Free soil testing and nutrient recommendations",
            "eligibility": "All farmers",
            "website": "https://soilhealth.dac.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹568 crore",
            "beneficiaries": "22+ crore farmers"
        },
        {
            "id": 5,
            "name": "Paramparagat Krishi Vikas Yojana (PKVY)",
            "category": "subsidy",
            "ministry": "Ministry of Agriculture",
            "launched": "2015",
            "benefits": "₹50,000 per hectare for 3 years for organic farming",
            "eligibility": "Farmers willing to adopt organic farming",
            "website": "https://pgsindia-ncof.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹450 crore",
            "beneficiaries": "2+ lakh farmers"
        },
        {
            "id": 6,
            "name": "National Agriculture Market (e-NAM)",
            "category": "equipment",
            "ministry": "Ministry of Agriculture",
            "launched": "2016",
            "benefits": "Better price discovery, transparent auction process",
            "eligibility": "All farmers and traders",
            "website": "https://www.enam.gov.in/",
            "helpline": "1800-270-0224",
            "status": "Active",
            "budget": "₹200 crore",
            "beneficiaries": "1.7+ crore farmers"
        },
        {
            "id": 7,
            "name": "Pradhan Mantri Krishi Sinchai Yojana (PMKSY)",
            "category": "subsidy",
            "ministry": "Ministry of Agriculture",
            "launched": "2015",
            "benefits": "Subsidy on drip/sprinkler irrigation systems - Per Drop More Crop",
            "eligibility": "All farmers",
            "website": "https://pmksy.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹93,068 crore",
            "beneficiaries": "22+ lakh hectares covered"
        },
        {
            "id": 8,
            "name": "Agriculture Infrastructure Fund",
            "category": "loan",
            "ministry": "Ministry of Agriculture",
            "launched": "2020",
            "benefits": "₹1 lakh crore fund, 3% interest subvention",
            "eligibility": "Farmers, FPOs, Agri-entrepreneurs",
            "website": "https://agriinfra.dac.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹1,00,000 crore",
            "beneficiaries": "Primary processing centers, warehouses"
        },
        {
            "id": 9,
            "name": "Modified Interest Subvention Scheme",
            "category": "loan",
            "ministry": "Ministry of Agriculture",
            "launched": "2006",
            "benefits": "2% interest subvention, additional 3% for prompt repayment",
            "eligibility": "Farmers availing crop loans",
            "website": "https://www.india.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹15,000 crore",
            "beneficiaries": "3+ crore farmers"
        },
        {
            "id": 10,
            "name": "National Mission for Sustainable Agriculture",
            "category": "training",
            "ministry": "Ministry of Agriculture",
            "launched": "2014",
            "benefits": "Training, technology adoption support for sustainable practices",
            "eligibility": "All farmers",
            "website": "https://nmsa.dac.gov.in/",
            "helpline": "1800-180-1551",
            "status": "Active",
            "budget": "₹3,980 crore",
            "beneficiaries": "All states covered"
        }
    ]
    
    return jsonify({
        'success': True,
        'schemes': schemes,
        'total': len(schemes),
        'source': 'Curated Active List',
        'is_real_time': False
    })

# Crop Recommendation API
@app.route('/api/crop-recommendation', methods=['POST'])
def crop_recommendation():
    """Get crop recommendations based on soil, real-time weather, and live market prices"""
    try:
        _, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        data, err = get_json_body()
        if err:
            return err

        location = str(data.get('location') or '').strip()
        soil_type = str(data.get('soil_type') or '').strip().lower()
        raw_soil_ph = data.get('soil_ph')
        soil_ph = None
        if raw_soil_ph not in (None, ''):
            try:
                soil_ph = float(raw_soil_ph)
            except (TypeError, ValueError):
                return jsonify({'success': False, 'message': 'Invalid soil_ph value'}), 400

        raw_farm_size = data.get('farm_size', 1)
        try:
            farm_size = float(raw_farm_size) if raw_farm_size not in (None, '') else 1.0
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid farm_size value'}), 400
        if farm_size <= 0:
            return jsonify({'success': False, 'message': 'farm_size must be greater than 0'}), 400

        season = str(data.get('season') or '').strip().lower()
        water_availability = str(data.get('water_availability') or '').strip().lower()
        budget = str(data.get('budget') or '').strip().lower()
        coordinates = data.get('coordinates')

        # Import helper functions
        from crop_recommendation_helper import get_weather_data, get_crop_recommendations, get_farming_tips, get_model_info

        # Get real-time weather data via Open-Meteo (falls back cleanly if offline)
        weather = get_weather_data(location, coordinates=coordinates)

        # Build live market price map (data.gov.in first, then MySQL market_prices)
        live_prices = {}
        try:
            live_records = fetch_live_market_prices(limit=500)
            for rec in live_records:
                comm = str(rec.get('commodity') or '').strip().lower()
                raw_price = rec.get('modal_price') or rec.get('price')
                if comm and raw_price and comm not in live_prices:
                    try:
                        live_prices[comm] = round(float(raw_price))
                    except (TypeError, ValueError):
                        continue
        except Exception as e:
            print(f"Live price lookup warning: {e}")

        if not live_prices:
            try:
                for row in MarketPrice.query.order_by(MarketPrice.price_date.desc()).limit(100).all():
                    comm = row.commodity.strip().lower()
                    if comm not in live_prices and row.price is not None:
                        live_prices[comm] = round(float(row.price))
            except Exception as e:
                print(f"DB price lookup warning: {e}")

        # Get crop recommendations
        recommendations = get_crop_recommendations(
            soil_type, soil_ph, season, water_availability,
            budget, weather, farm_size, live_prices=live_prices
        )

        # Get farming tips
        tips = get_farming_tips(soil_type, season, weather)

        return jsonify({
            'success': True,
            'weather': weather,
            'recommendations': recommendations,
            'tips': tips,
            'location': weather.get('location') or location,
            'model_info': get_model_info()
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

# Equipment Booking API
@app.route('/api/equipment/book', methods=['POST'])
def book_equipment():
    """Book equipment"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        data, err = get_json_body()
        if err:
            return err

        equipment_name = str(data.get('equipmentName') or '').strip()
        address = str(data.get('address') or '').strip()
        phone = str(data.get('phone') or '').strip()
        email = str(data.get('email') or '').strip()

        if not equipment_name or not address or not phone or not email:
            return jsonify({'success': False, 'message': 'Missing required booking fields'}), 400

        try:
            start_date = parse_iso_date(data.get('startDate'))
            return_date = parse_iso_date(data.get('returnDate'))
        except ValueError as ve:
            return jsonify({'success': False, 'message': f'Invalid booking date: {str(ve)}'}), 400

        if return_date < start_date:
            return jsonify({'success': False, 'message': 'returnDate cannot be before startDate'}), 400

        try:
            num_days = int(data.get('numDays'))
            total_amount = float(data.get('totalAmount'))
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid numDays or totalAmount'}), 400

        if num_days <= 0 or total_amount < 0:
            return jsonify({'success': False, 'message': 'numDays must be positive and totalAmount cannot be negative'}), 400
        
        booking = EquipmentBooking(
            user_id=user_id,
            equipment_name=equipment_name,
            start_date=start_date,
            return_date=return_date,
            num_days=num_days,
            total_amount=total_amount,
            address=address,
            phone=phone,
            email=email
        )
        
        db.session.add(booking)
        db.session.flush()
        
        # Add to Farm Analytics (Transactions)
        transaction = FarmTransaction(
            user_id=user_id,
            transaction_type='expense',
            category='Equipment',
            amount=total_amount,
            transaction_date=start_date,
            description=f"Equipment Rental: {equipment_name}",
            auto_generated=True,
            source_id=booking.booking_id
        )
        db.session.add(transaction)
        
        db.session.commit()
        
        # Send confirmation email
        email_success, email_msg = EmailService.send_booking_confirmation(email, data)
        
        return jsonify({
            'success': True,
            'message': 'Booking confirmed' if email_success else f'Booking saved but email failed: {email_msg}',
            'booking': booking.to_dict(),
            'email_sent': email_success,
            'email_error': None if email_success else email_msg
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

# Admin Endpoints
@app.route('/api/admin/stats', methods=['GET'])
def get_admin_stats():
    """Get database statistics"""
    try:
        stats = {
            'users': User.query.count(),
            'crops': Crop.query.count(),
            'irrigation_records': IrrigationRecord.query.count(),
            'transactions': FarmTransaction.query.count(),
            'bookings': EquipmentBooking.query.count()
        }
        return jsonify({'success': True, 'stats': stats})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/admin/users', methods=['GET'])
def get_admin_users():
    """Get all users for database viewer"""
    try:
        users = User.query.order_by(User.user_id.asc()).all()
        users_map = {
            str(u.user_id): {
                'username': u.username,
                'email': u.email,
                'phone': u.phone or '',
                'created_at': u.created_at.isoformat() if u.created_at else None,
                'last_login': u.last_login.isoformat() if u.last_login else None
            }
            for u in users
        }
        return jsonify({'success': True, 'users': users_map})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/admin/otp', methods=['GET'])
def get_admin_otps():
    """Get OTP records for database viewer"""
    try:
        otps = OTP.query.order_by(OTP.created_at.desc()).all()
        otp_map = {
            str(o.otp_id): {
                'email': o.identifier,
                'otp': o.otp_code,
                'purpose': o.purpose,
                'is_used': o.is_used,
                'created_at': o.created_at.isoformat() if o.created_at else None,
                'expires_at': o.expires_at.isoformat() if o.expires_at else None
            }
            for o in otps
        }
        return jsonify({'success': True, 'otp_data': otp_map})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500


@app.route('/api/admin/login-history', methods=['GET'])
def get_admin_login_history():
    """Get login history for database viewer"""
    try:
        entries = LoginHistory.query.order_by(LoginHistory.created_at.asc()).all()
        history = [
            {
                'username': h.username or '',
                'email': h.email or '',
                'action': h.action,
                'success': h.success,
                'ip': h.ip_address or '',
                'timestamp': h.created_at.isoformat() if h.created_at else None
            }
            for h in entries
        ]
        return jsonify({'success': True, 'history': history})
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# ============================================
# CROP MANAGEMENT ENDPOINTS
# ============================================
@app.route('/api/crops', methods=['GET'])
def get_crops():
    """Get all crops for a user"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        crops = Crop.query.filter_by(user_id=user_id).all()

        return jsonify({
            'success': True,
            'crops': [crop.to_dict() for crop in crops]
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/crops', methods=['POST'])
def add_crop():
    """Add a new crop"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        data, err = get_json_body()
        if err:
            return err

        crop_name = str(data.get('crop_name') or data.get('cropName') or data.get('name') or '').strip()
        crop_type = str(data.get('crop_type') or data.get('cropType') or data.get('type') or '').strip()
        raw_area = data.get('farm_area')
        if raw_area is None:
            raw_area = data.get('farmArea')
        if raw_area is None:
            raw_area = data.get('area')
        raw_planting_date = data.get('planting_date') or data.get('plantingDate')
        raw_harvest_date = data.get('harvest_date') or data.get('harvestDate')

        if not crop_name or not crop_type or raw_area in (None, '') or not raw_planting_date or not raw_harvest_date:
            return jsonify({
                'success': False,
                'message': 'crop_name, crop_type, farm_area, planting_date, and harvest_date are required'
            }), 400

        try:
            farm_area = float(raw_area)
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid farm_area value'}), 400

        try:
            planting_date = parse_iso_date(raw_planting_date)
            harvest_date = parse_iso_date(raw_harvest_date)
        except ValueError as ve:
            return jsonify({'success': False, 'message': f'Invalid crop date: {str(ve)}'}), 400

        expected_yield = data.get('expected_yield') if 'expected_yield' in data else data.get('expectedYield')
        actual_yield = data.get('actual_yield') if 'actual_yield' in data else data.get('actualYield')
        try:
            expected_yield = float(expected_yield) if expected_yield not in (None, '') else None
            actual_yield = float(actual_yield) if actual_yield not in (None, '') else None
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid yield value'}), 400

        crop = Crop(
            user_id=user_id,
            crop_name=crop_name,
            crop_type=crop_type,
            farm_area=farm_area,
            planting_date=planting_date,
            harvest_date=harvest_date,
            expected_yield=expected_yield,
            actual_yield=actual_yield,
            status=str(data.get('status') or 'active').strip(),
            location=data.get('location'),
            notes=data.get('notes')
        )

        db.session.add(crop)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Crop added successfully',
            'crop': crop.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/crops/<int:crop_id>', methods=['PUT'])
def update_crop(crop_id):
    """Update a crop"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        crop = Crop.query.filter_by(crop_id=crop_id, user_id=user_id).first()

        if not crop:
            return jsonify({'success': False, 'message': 'Crop not found'}), 404

        data, err = get_json_body()
        if err:
            return err

        if 'crop_name' in data or 'cropName' in data or 'name' in data:
            crop.crop_name = str(data.get('crop_name') or data.get('cropName') or data.get('name') or '').strip()
        if 'crop_type' in data or 'cropType' in data or 'type' in data:
            crop.crop_type = str(data.get('crop_type') or data.get('cropType') or data.get('type') or '').strip()
        if 'farm_area' in data or 'farmArea' in data or 'area' in data:
            raw_area = data.get('farm_area')
            if raw_area is None:
                raw_area = data.get('farmArea')
            if raw_area is None:
                raw_area = data.get('area')
            try:
                crop.farm_area = float(raw_area)
            except (TypeError, ValueError):
                return jsonify({'success': False, 'message': 'Invalid farm_area value'}), 400
        if 'planting_date' in data or 'plantingDate' in data:
            try:
                crop.planting_date = parse_iso_date(data.get('planting_date') or data.get('plantingDate'))
            except ValueError as ve:
                return jsonify({'success': False, 'message': f'Invalid planting_date: {str(ve)}'}), 400
        if 'harvest_date' in data or 'harvestDate' in data:
            try:
                crop.harvest_date = parse_iso_date(data.get('harvest_date') or data.get('harvestDate'))
            except ValueError as ve:
                return jsonify({'success': False, 'message': f'Invalid harvest_date: {str(ve)}'}), 400
        if 'expected_yield' in data or 'expectedYield' in data:
            raw_val = data.get('expected_yield') if 'expected_yield' in data else data.get('expectedYield')
            try:
                crop.expected_yield = float(raw_val) if raw_val not in (None, '') else None
            except (TypeError, ValueError):
                return jsonify({'success': False, 'message': 'Invalid expected_yield value'}), 400
        if 'actual_yield' in data or 'actualYield' in data:
            raw_val = data.get('actual_yield') if 'actual_yield' in data else data.get('actualYield')
            try:
                crop.actual_yield = float(raw_val) if raw_val not in (None, '') else None
            except (TypeError, ValueError):
                return jsonify({'success': False, 'message': 'Invalid actual_yield value'}), 400
        if 'status' in data:
            crop.status = str(data['status']).strip()
        if 'location' in data:
            crop.location = data['location']
        if 'notes' in data:
            crop.notes = data['notes']

        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Crop updated successfully',
            'crop': crop.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/crops/<int:crop_id>', methods=['DELETE'])
def delete_crop(crop_id):
    """Delete a crop"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        crop = Crop.query.filter_by(crop_id=crop_id, user_id=user_id).first()

        if not crop:
            return jsonify({'success': False, 'message': 'Crop not found'}), 404

        db.session.delete(crop)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Crop deleted successfully'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


# ============================================
# USER PROFILE ENDPOINTS
# ============================================
@app.route('/api/user/profile', methods=['GET'])
def get_profile():
    """Get user profile (requires JWT)"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        user = User.query.filter_by(user_id=user_id).first()
        
        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 404
        
        return jsonify({
            'success': True,
            'user': {
                'user_id': user.user_id,
                'username': user.username,
                'email': user.email,
                'phone': user.phone or '',
                'is_verified': user.is_verified,
                'created_at': user.created_at.isoformat() if user.created_at else '',
                'last_login': user.last_login.isoformat() if user.last_login else ''
            }
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

# ============================================
# IRRIGATION MANAGEMENT ENDPOINTS
# ============================================
@app.route('/api/irrigation', methods=['GET'])
def get_irrigation_records():
    """Get all irrigation records for a user"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error
        
        records = IrrigationRecord.query.filter_by(
            user_id=user_id
        ).order_by(IrrigationRecord.irrigation_date.desc()).all()
        
        return jsonify({
            'success': True,
            'records': [record.to_dict() for record in records]
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

@app.route('/api/irrigation', methods=['POST'])
def add_irrigation_record():
    """Add a new irrigation record"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error
        
        data, err = get_json_body()
        if err:
            return err

        crop_id = data.get('crop_id') if 'crop_id' in data else data.get('cropId')
        crop_name = str(data.get('crop_name') or data.get('cropName') or '').strip()

        if crop_id not in (None, ''):
            crop = Crop.query.filter_by(crop_id=crop_id, user_id=user_id).first()
            if not crop:
                return jsonify({'success': False, 'message': 'Crop not found'}), 404
            if not crop_name:
                crop_name = crop.crop_name
            crop_id = crop.crop_id
        else:
            crop_id = None

        raw_water_used = data.get('water_used')
        if raw_water_used is None:
            raw_water_used = data.get('waterUsed')
        if raw_water_used is None:
            raw_water_used = data.get('water_amount')

        raw_duration = data.get('duration')
        if not crop_name or raw_water_used in (None, '') or raw_duration in (None, ''):
            return jsonify({
                'success': False,
                'message': 'crop_name, water_used, and duration are required'
            }), 400

        try:
            water_used = float(raw_water_used)
            duration = int(raw_duration)
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid water_used or duration value'}), 400

        raw_date = data.get('irrigation_date') or data.get('date')
        try:
            irrigation_date = parse_iso_date(raw_date) if raw_date else datetime.now().date()
        except ValueError as ve:
            return jsonify({'success': False, 'message': f'Invalid irrigation_date: {str(ve)}'}), 400

        raw_cost = data.get('cost')
        try:
            cost = float(raw_cost) if raw_cost not in (None, '') else None
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid cost value'}), 400
        
        record = IrrigationRecord(
            user_id=user_id,
            crop_id=crop_id,
            crop_name=crop_name,
            irrigation_date=irrigation_date,
            water_used=water_used,
            duration=duration,
            method=data.get('method'),
            cost=cost
        )
        
        db.session.add(record)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Irrigation record added successfully',
            'record': record.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


# ============================================
# FARM TRANSACTIONS / ANALYTICS ENDPOINTS
# ============================================
@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    """Get all real farm transactions for the authenticated user"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        rows = FarmTransaction.query.filter_by(
            user_id=user_id
        ).order_by(FarmTransaction.transaction_date.desc(), FarmTransaction.transaction_id.desc()).all()

        return jsonify({
            'success': True,
            'transactions': [row.to_dict() for row in rows]
        })
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    """Add a new farm transaction for the authenticated user"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        data, err = get_json_body()
        if err:
            return err

        tx_type = str(data.get('transaction_type') or data.get('type') or '').strip().lower()
        category = str(data.get('category') or '').strip()
        description = str(data.get('description') or '').strip()
        raw_amount = data.get('amount')
        raw_date = data.get('transaction_date') or data.get('date')

        if tx_type not in ('income', 'expense'):
            return jsonify({'success': False, 'message': 'type must be income or expense'}), 400
        if not category or not description or raw_amount in (None, ''):
            return jsonify({'success': False, 'message': 'category, description, and amount are required'}), 400

        try:
            amount = float(raw_amount)
        except (TypeError, ValueError):
            return jsonify({'success': False, 'message': 'Invalid amount value'}), 400
        if amount <= 0:
            return jsonify({'success': False, 'message': 'amount must be greater than 0'}), 400

        try:
            tx_date = parse_iso_date(raw_date) if raw_date else datetime.now().date()
        except ValueError as ve:
            return jsonify({'success': False, 'message': f'Invalid date: {str(ve)}'}), 400

        tx = FarmTransaction(
            user_id=user_id,
            transaction_type=tx_type,
            category=category,
            amount=amount,
            transaction_date=tx_date,
            description=description,
            auto_generated=False,
            source_id=None
        )
        db.session.add(tx)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Transaction added successfully',
            'transaction': tx.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500


@app.route('/api/transactions/<int:transaction_id>', methods=['DELETE'])
def delete_transaction(transaction_id):
    """Delete a farm transaction belonging to the authenticated user"""
    try:
        user_id, auth_error = get_authenticated_user_id()
        if auth_error:
            return auth_error

        tx = FarmTransaction.query.filter_by(transaction_id=transaction_id, user_id=user_id).first()
        if not tx:
            return jsonify({'success': False, 'message': 'Transaction not found'}), 404

        db.session.delete(tx)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Transaction deleted successfully'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("AGRIADVISOR - BACKEND SERVER")
    print("=" * 70)

    print(f"Environment: {env}")
    print("Server URL: http://localhost:5000")
    print(f"SMTP Email: {SMTP_EMAIL}")
    print(f"Database: {app.config['MYSQL_DATABASE']}")

    if test_connection(app):
        print("Database: CONNECTED")
    else:
        raise RuntimeError("Database connection failed")

    print("=" * 70)

    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", "5000")),
        debug=app.config["DEBUG"]
    )