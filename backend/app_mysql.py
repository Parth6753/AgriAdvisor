"""
AgriAdvisor - MySQL Database Version
Complete backend with MySQL database integration
"""
import os
import ssl
import random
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

# Import database and models
from database import db, init_db, test_connection
from models import User, OTP, Crop, IrrigationRecord, FarmTransaction, MarketPrice, LoginHistory, EquipmentBooking
from config import config

# Initialize Flask app
app = Flask(__name__, static_folder='../frontend', static_url_path='')

# Load configuration
env = os.getenv('FLASK_ENV', 'development')
app.config.from_object(config[env])

# Initialize CORS
CORS(app, resources={r"/api/*": {"origins": app.config['CORS_ORIGINS']}})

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
            
            if not recipient_email or "@" not in recipient_email:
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
        db.session.execute(db.text('SELECT 1'))
        db_status = 'connected'
    except:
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
    return send_from_directory(app.static_folder, 'splash.html')

@app.route('/index.html')
def login_page():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/<path:path>')
def serve_static(path):
    return send_from_directory(app.static_folder, path)

# Authentication Endpoints

@app.route('/api/auth/check-user', methods=['POST'])
def check_user():
    """Check if username or email already exists"""
    try:
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip().lower()
        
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
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        
        if not email:
            return jsonify({'success': False, 'message': 'Email is required'}), 400
        
        if not email.endswith('@gmail.com'):
            return jsonify({'success': False, 'message': 'Only Gmail addresses are supported'}), 400
        
        # Generate OTP
        otp_code = AuthService.generate_otp()
        expires_at = datetime.utcnow() + timedelta(minutes=OTP_EXPIRATION_MINUTES)
        
        # Delete old OTPs for this email
        OTP.query.filter_by(identifier=email).delete()
        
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
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        otp_code = data.get('otp', '').strip()
        
        if not email or not otp_code:
            return jsonify({'success': False, 'message': 'Email and OTP are required'}), 400
        
        # Get OTP
        otp = OTP.query.filter_by(identifier=email, is_used=False).order_by(OTP.created_at.desc()).first()
        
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
        data = request.get_json()
        username = data.get('username', '').strip()
        email = data.get('email', '').strip().lower()
        password = data.get('password', '')
        phone = data.get('phone', '').strip()
        
        if not username or not email or not password:
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        # Validate email
        try:
            valid = validate_email(email)
            email = valid.email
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
        data = request.get_json()
        username = data.get('username', '').strip()
        password = data.get('password', '')
        
        if not username or not password:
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
        data = request.get_json()
        email = data.get('email')
        name = data.get('name', '')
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
            import secrets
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
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        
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
        data = request.get_json()
        email = data.get('email', '').strip().lower()
        otp_code = data.get('otp', '').strip()
        new_password = data.get('new_password', '')
        
        if not email or not otp_code or not new_password:
            return jsonify({'success': False, 'message': 'All fields are required'}), 400
        
        # Verify OTP
        otp = OTP.query.filter_by(
            identifier=email,
            purpose='password_reset',
            is_used=False
        ).order_by(OTP.created_at.desc()).first()
        
        if not otp or otp.is_expired():
            return jsonify({'success': False, 'message': 'Invalid or expired OTP'}), 400
        
        if otp.otp_code != otp_code:
            otp.attempts += 1
            db.session.commit()
            return jsonify({'success': False, 'message': 'Invalid OTP'}), 400
        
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
@app.route('/api/market-prices', methods=['GET'])
def get_market_prices():
    """Get real-time market prices from government APIs"""
    try:
        state = request.args.get('state', '')
        commodity = request.args.get('commodity', '')
        
        # Try to fetch from government API
        try:
            api_key = app.config['DATA_GOV_API_KEY']
            api_url = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
            
            params = {
                'api-key': api_key,
                'format': 'json',
                'limit': 1000,
                'offset': 0
            }
            
            if state:
                params['filters[state]'] = state
            if commodity:
                params['filters[commodity]'] = commodity
            
            response = requests.get(api_url, params=params, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                records = data.get('records', [])
                
                if records:
                    return jsonify({
                        'success': True,
                        'data': records,
                        'count': len(records),
                        'source': 'data.gov.in (Government of India)',
                        'is_real_time': True
                    })
        except Exception as e:
            print(f"API Error: {e}")
        
        # Fallback to sample data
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
    """Get government schemes for farmers"""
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
        'total': len(schemes)
    })

# Crop Recommendation API
@app.route('/api/crop-recommendation', methods=['POST'])
def crop_recommendation():
    """Get crop recommendations based on soil and weather"""
    try:
        # Get authorization
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401
        
        data = request.get_json()
        location = data.get('location', '')
        soil_type = data.get('soil_type', '')
        soil_ph = data.get('soil_ph')
        farm_size = data.get('farm_size', 1)
        season = data.get('season', '')
        water_availability = data.get('water_availability', '')
        budget = data.get('budget', '')
        
        # Import helper functions
        from crop_recommendation_helper import get_weather_data, get_crop_recommendations, get_farming_tips
        
        # Get weather data (simulated)
        weather = get_weather_data(location)
        
        # Get crop recommendations
        recommendations = get_crop_recommendations(
            soil_type, soil_ph, season, water_availability, 
            budget, weather, farm_size
        )
        
        # Get farming tips
        tips = get_farming_tips(soil_type, season, weather)
        
        return jsonify({
            'success': True,
            'weather': weather,
            'recommendations': recommendations,
            'tips': tips,
            'location': location
        })
        
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error: {str(e)}'}), 500

# Equipment Booking API
@app.route('/api/equipment/book', methods=['POST'])
def book_equipment():
    """Book equipment"""
    try:
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401
        
        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']
        
        data = request.get_json()
        
        booking = EquipmentBooking(
            user_id=user_id,
            equipment_name=data.get('equipmentName'),
            start_date=datetime.fromisoformat(data.get('startDate')).date(),
            return_date=datetime.fromisoformat(data.get('returnDate')).date(),
            num_days=data.get('numDays'),
            total_amount=data.get('totalAmount'),
            address=data.get('address'),
            phone=data.get('phone'),
            email=data.get('email')
        )
        
        db.session.add(booking)
        
        # Add to Farm Analytics (Transactions)
        transaction = FarmTransaction(
            user_id=user_id,
            transaction_type='expense',
            category='Equipment',
            amount=data.get('totalAmount'),
            transaction_date=datetime.fromisoformat(data.get('startDate')).date(),
            description=f"Equipment Rental: {data.get('equipmentName')}",
            auto_generated=True,
            source_id=None # We could link this to booking_id after commit if needed
        )
        db.session.add(transaction)
        
        db.session.commit()
        
        # Send confirmation email
        email_success, email_msg = EmailService.send_booking_confirmation(data.get('email'), data)
        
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

# ============================================
# CROP MANAGEMENT ENDPOINTS
# ============================================
@app.route('/api/crops', methods=['GET'])
def get_crops():
    """Get all crops for a user"""
    try:
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401

        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']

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
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401

        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']

        data = request.get_json()

        crop = Crop(
            user_id=user_id,
            name=data.get('name'),
            type=data.get('type'),
            area=data.get('area'),
            planting_date=datetime.fromisoformat(data.get('plantingDate')) if data.get('plantingDate') else None,
            harvest_date=datetime.fromisoformat(data.get('harvestDate')) if data.get('harvestDate') else None,
            stage=data.get('stage'),
            health=data.get('health', 'Good')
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
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401

        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']

        crop = Crop.query.filter_by(id=crop_id, user_id=user_id).first()

        if not crop:
            return jsonify({'success': False, 'message': 'Crop not found'}), 404

        data = request.get_json()

        if 'name' in data:
            crop.name = data['name']
        if 'type' in data:
            crop.type = data['type']
        if 'area' in data:
            crop.area = data['area']
        if 'plantingDate' in data:
            crop.planting_date = datetime.fromisoformat(data['plantingDate'])
        if 'harvestDate' in data:
            crop.harvest_date = datetime.fromisoformat(data['harvestDate'])
        if 'stage' in data:
            crop.stage = data['stage']
        if 'health' in data:
            crop.health = data['health']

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
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401

        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']

        crop = Crop.query.filter_by(id=crop_id, user_id=user_id).first()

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
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401
        
        token = auth_header.split(' ')[1]
        
        try:
            payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        except:
            return jsonify({'success': False, 'message': 'Invalid token'}), 401
        
        user_id = payload['user_id']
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
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401
        
        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']
        
        records = IrrigationRecord.query.filter_by(user_id=user_id).order_by(IrrigationRecord.date.desc()).all()
        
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
        auth_header = request.headers.get('Authorization', '')
        if not auth_header.startswith('Bearer '):
            return jsonify({'success': False, 'message': 'No token provided'}), 401
        
        token = auth_header.split(' ')[1]
        payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
        user_id = payload['user_id']
        
        data = request.get_json()
        
        record = IrrigationRecord(
            user_id=user_id,
            crop_id=data.get('crop_id'),
            date=datetime.fromisoformat(data.get('date')) if data.get('date') else datetime.now(),
            water_amount=data.get('water_amount'),
            method=data.get('method'),
            duration=data.get('duration'),
            notes=data.get('notes')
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

if __name__ == '__main__':
    print("\n" + "=" * 70)
    print("🌾 AGRIADVISOR - BACKEND SERVER")
    print("=" * 70)
    print(f"✅ Server URL: http://localhost:5000")
    print(f"✅ Storage: SQLite Database")
    print(f"✅ Database File: agriadvisor.db")
    print(f"✅ SMTP Email: {SMTP_EMAIL}")
    
    # Test database connection
    if test_connection(app):
        print(f"✅ Database: CONNECTED")
    else:
        print(f"❌ Database: CONNECTION FAILED")
    
    print("=" * 70 + "\n")
    
    app.run(host='0.0.0.0', port=5000, debug=True)
