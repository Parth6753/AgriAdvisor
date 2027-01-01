"""
Database initialization and connection management
"""
import os
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
import pymysql

db = SQLAlchemy()

def init_db(app):
    """Initialize database with Flask app"""
    db.init_app(app)

    skip_create_db = (
        bool(os.getenv('VERCEL'))
        or os.getenv('SKIP_CREATE_DB', '').lower() in ('1', 'true', 'yes')
        or app.config.get('SQLALCHEMY_DATABASE_URI', '').startswith('sqlite')
    )

    with app.app_context():
        if not skip_create_db:
            create_database_if_not_exists(app.config)

        try:
            db.create_all()
            print("✅ Database initialized successfully")
        except Exception as e:
            print(f"⚠️ Database initialization warning: {e}")

def create_database_if_not_exists(config):
    """Create MySQL database if it doesn't exist"""
    try:
        # Connect without database name
        connection = pymysql.connect(
            host=config['MYSQL_HOST'],
            port=config['MYSQL_PORT'],
            user=config['MYSQL_USER'],
            password=config['MYSQL_PASSWORD']
        )
        
        cursor = connection.cursor()
        
        # Create database
        database_name = config['MYSQL_DATABASE']
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {database_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
        
        print(f"✅ Database '{database_name}' ready")
        
        cursor.close()
        connection.close()
        
    except Exception as e:
        print(f"⚠️ Database creation check: {e}")
        print("Make sure MySQL is running and credentials are correct")

def test_connection(app):
    """Test database connection"""
    try:
        with app.app_context():
            db.session.execute(text('SELECT 1'))
            print("✅ Database connection successful")
            return True
    except OperationalError as e:
        print(f"❌ Database connection failed: {e}")
        return False

def get_db_stats(app):
    """Get database statistics"""
    try:
        with app.app_context():
            from models import User, Crop, IrrigationRecord, FarmTransaction
            
            stats = {
                'users': User.query.count(),
                'crops': Crop.query.count(),
                'irrigation_records': IrrigationRecord.query.count(),
                'transactions': FarmTransaction.query.count()
            }
            return stats
    except Exception as e:
        print(f"Error getting stats: {e}")
        return {}
