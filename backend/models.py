"""
Database models for AgriAdvisor
"""
from datetime import datetime
from typing import TYPE_CHECKING, Any
from database import db


class BaseModel(db.Model):
    """Abstract base model providing static type hints for SQLAlchemy kwargs."""
    __abstract__ = True

    if TYPE_CHECKING:
        def __init__(self, **kwargs: Any) -> None: ...


class User(BaseModel):
    """User model"""
    __tablename__ = 'users'
    
    user_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(15))
    full_name = db.Column(db.String(100))
    location = db.Column(db.String(100))
    is_verified = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    
    # Relationships
    crops = db.relationship('Crop', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    irrigation_records = db.relationship('IrrigationRecord', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    transactions = db.relationship('FarmTransaction', backref='user', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'user_id': self.user_id,
            'username': self.username,
            'email': self.email,
            'phone': self.phone,
            'full_name': self.full_name,
            'location': self.location,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class OTP(BaseModel):
    """OTP model for email/mobile verification"""
    __tablename__ = 'otps'
    
    otp_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    identifier = db.Column(db.String(100), nullable=False, index=True)  # email or mobile
    otp_code = db.Column(db.String(10), nullable=False)
    purpose = db.Column(db.String(50), default='verification')  # verification, password_reset
    attempts = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=False)
    is_used = db.Column(db.Boolean, default=False)
    
    def is_expired(self):
        """Check if OTP is expired"""
        return datetime.utcnow() > self.expires_at
    
    def is_valid(self):
        """Check if OTP is valid"""
        return not self.is_used and not self.is_expired()

class Crop(BaseModel):
    """Crop model"""
    __tablename__ = 'crops'
    
    crop_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    crop_name = db.Column(db.String(100), nullable=False)
    crop_type = db.Column(db.String(50), nullable=False)
    farm_area = db.Column(db.Numeric(10, 2), nullable=False)
    planting_date = db.Column(db.Date, nullable=False)
    harvest_date = db.Column(db.Date, nullable=False)
    expected_yield = db.Column(db.Numeric(10, 2))
    actual_yield = db.Column(db.Numeric(10, 2))
    status = db.Column(db.String(20), default='active')  # active, harvested, failed
    location = db.Column(db.String(200))
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    irrigation_records = db.relationship('IrrigationRecord', backref='crop', lazy='dynamic', cascade='all, delete-orphan')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'crop_id': self.crop_id,
            'user_id': self.user_id,
            'crop_name': self.crop_name,
            'crop_type': self.crop_type,
            'farm_area': float(self.farm_area) if self.farm_area else None,
            'planting_date': self.planting_date.isoformat() if self.planting_date else None,
            'harvest_date': self.harvest_date.isoformat() if self.harvest_date else None,
            'expected_yield': float(self.expected_yield) if self.expected_yield else None,
            'actual_yield': float(self.actual_yield) if self.actual_yield else None,
            'status': self.status,
            'location': self.location,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

class IrrigationRecord(BaseModel):
    """Irrigation record model"""
    __tablename__ = 'irrigation_records'
    
    irrigation_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    crop_id = db.Column(db.Integer, db.ForeignKey('crops.crop_id', ondelete='CASCADE'))
    crop_name = db.Column(db.String(100), nullable=False)
    irrigation_date = db.Column(db.Date, nullable=False)
    water_used = db.Column(db.Numeric(10, 2), nullable=False)  # in liters
    duration = db.Column(db.Integer, nullable=False)  # in minutes
    method = db.Column(db.String(50))  # Drip, Sprinkler, Flood, Manual
    cost = db.Column(db.Numeric(10, 2))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'irrigation_id': self.irrigation_id,
            'user_id': self.user_id,
            'crop_id': self.crop_id,
            'crop_name': self.crop_name,
            'irrigation_date': self.irrigation_date.isoformat() if self.irrigation_date else None,
            'water_used': float(self.water_used) if self.water_used else None,
            'duration': self.duration,
            'method': self.method,
            'cost': float(self.cost) if self.cost else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class FarmTransaction(BaseModel):
    """Farm transaction model for analytics"""
    __tablename__ = 'farm_transactions'
    
    transaction_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    transaction_type = db.Column(db.String(20), nullable=False)  # income, expense
    category = db.Column(db.String(50), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    transaction_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text)
    auto_generated = db.Column(db.Boolean, default=False)
    source_id = db.Column(db.Integer)  # Reference to crop_id or irrigation_id
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'transaction_id': self.transaction_id,
            'user_id': self.user_id,
            'transaction_type': self.transaction_type,
            'category': self.category,
            'amount': float(self.amount) if self.amount else None,
            'transaction_date': self.transaction_date.isoformat() if self.transaction_date else None,
            'description': self.description,
            'auto_generated': self.auto_generated,
            'source_id': self.source_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class MarketPrice(BaseModel):
    """Market price model"""
    __tablename__ = 'market_prices'
    
    price_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    commodity = db.Column(db.String(100), nullable=False, index=True)
    category = db.Column(db.String(50))
    state = db.Column(db.String(50), nullable=False, index=True)
    market = db.Column(db.String(100))
    price = db.Column(db.Numeric(10, 2), nullable=False)
    unit = db.Column(db.String(20), nullable=False)
    price_date = db.Column(db.Date, nullable=False, index=True)
    source = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'price_id': self.price_id,
            'commodity': self.commodity,
            'category': self.category,
            'state': self.state,
            'market': self.market,
            'price': float(self.price) if self.price else None,
            'unit': self.unit,
            'price_date': self.price_date.isoformat() if self.price_date else None,
            'source': self.source,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class LoginHistory(BaseModel):
    """Login history model for analytics"""
    __tablename__ = 'login_history'
    
    history_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'))
    email = db.Column(db.String(100))
    username = db.Column(db.String(50))
    action = db.Column(db.String(50), nullable=False)  # login, logout, register, etc.
    success = db.Column(db.Boolean, default=True)
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'history_id': self.history_id,
            'user_id': self.user_id,
            'email': self.email,
            'username': self.username,
            'action': self.action,
            'success': self.success,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class EquipmentBooking(BaseModel):
    """Equipment booking model"""
    __tablename__ = 'equipment_bookings'
    
    booking_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id', ondelete='CASCADE'), nullable=False)
    equipment_name = db.Column(db.String(100), nullable=False)
    start_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=False)
    num_days = db.Column(db.Integer, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    address = db.Column(db.Text, nullable=False)
    phone = db.Column(db.String(15), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'booking_id': self.booking_id,
            'user_id': self.user_id,
            'equipment_name': self.equipment_name,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'return_date': self.return_date.isoformat() if self.return_date else None,
            'num_days': self.num_days,
            'total_amount': float(self.total_amount) if self.total_amount else None,
            'address': self.address,
            'phone': self.phone,
            'email': self.email,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class GovernmentScheme(BaseModel):
    """Government scheme model for active farmer schemes"""
    __tablename__ = 'government_schemes'

    scheme_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    scheme_name = db.Column(db.String(200), nullable=False)
    scheme_type = db.Column(db.String(50), nullable=False)  # subsidy, loan, insurance, training, equipment
    description = db.Column(db.Text)
    eligibility = db.Column(db.Text)
    benefits = db.Column(db.Text)
    application_process = db.Column(db.Text)
    state = db.Column(db.String(50))
    is_active = db.Column(db.Boolean, default=True)
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        """Convert to API response dictionary"""
        return {
            'id': self.scheme_id,
            'name': self.scheme_name,
            'category': self.scheme_type,
            'ministry': 'Ministry of Agriculture',
            'launched': self.start_date.strftime('%Y') if self.start_date else 'N/A',
            'benefits': self.benefits or self.description or '',
            'eligibility': self.eligibility or 'All farmers',
            'website': self.application_process or 'https://www.myscheme.gov.in/',
            'helpline': '1800-180-1551',
            'status': 'Active' if self.is_active else 'Inactive',
            'budget': 'Government Funded',
            'beneficiaries': self.state or 'All India',
        }
