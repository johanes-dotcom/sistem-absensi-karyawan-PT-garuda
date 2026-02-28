"""
Database module for Biometric Attendance System
Uses SQLite for local storage (no external database required)
"""

import sqlite3
import pickle
import os
import config


class Database:
    def __init__(self):
        self.db_path = "absensi.db"
        self.connection = None
        self.connect()
    
    def connect(self):
        """Establish database connection"""
        try:
            self.connection = sqlite3.connect(self.db_path, check_same_thread=False)
            # Enable foreign keys
            self.connection.execute("PRAGMA foreign_keys = ON")
            print(f"✓ Connected to SQLite database: {self.db_path}")
            self.create_tables()
        except Exception as e:
            print(f"✗ Error connecting to database: {e}")
    
    def create_tables(self):
        """Create required tables"""
        try:
            cursor = self.connection.cursor()
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    employee_id TEXT UNIQUE NOT NULL,
                    department TEXT,
                    face_encoding BLOB,
                    finger_id TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Attendance table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS attendance (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    check_in TIMESTAMP,
                    check_out TIMESTAMP,
                    date DATE,
                    status TEXT DEFAULT 'hadir',
                    FOREIGN KEY (user_id) REFERENCES users(id)
                )
            """)
            
            self.connection.commit()
            cursor.close()
            print("✓ Database tables created successfully")
        except Exception as e:
            print(f"✗ Error creating tables: {e}")
    
    def add_user(self, name, employee_id, department, face_encoding, finger_id):
        """Register new user with biometrics"""
        try:
            cursor = self.connection.cursor()
            
            # Convert numpy array to bytes for storage
            encoding_bytes = pickle.dumps(face_encoding) if face_encoding is not None else None
            
            query = """
                INSERT INTO users (name, employee_id, department, face_encoding, finger_id)
                VALUES (?, ?, ?, ?, ?)
            """
            values = (name, employee_id, department, encoding_bytes, finger_id)
            
            cursor.execute(query, values)
            self.connection.commit()
            user_id = cursor.lastrowid
            cursor.close()
            
            print(f"✓ User registered: {name} (ID: {user_id})")
            return user_id
        except Exception as e:
            print(f"✗ Error adding user: {e}")
            return None
    
    def get_user_by_employee_id(self, employee_id):
        """Get user by employee ID"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT * FROM users WHERE employee_id = ?"
            cursor.execute(query, (employee_id,))
            row = cursor.fetchone()
            cursor.close()
            
            if row:
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                return dict(zip(columns, row))
            return None
        except Exception as e:
            print(f"✗ Error getting user: {e}")
            return None
    
    def get_user_by_id(self, user_id):
        """Get user by ID"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT * FROM users WHERE id = ?"
            cursor.execute(query, (user_id,))
            row = cursor.fetchone()
            cursor.close()
            
            if row:
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                return dict(zip(columns, row))
            return None
        except Exception as e:
            print(f"✗ Error getting user: {e}")
            return None
    
    def get_user_by_finger_id(self, finger_id):
        """Get user by fingerprint ID"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT * FROM users WHERE finger_id = ?"
            cursor.execute(query, (finger_id,))
            row = cursor.fetchone()
            cursor.close()
            
            if row:
                columns = [desc[0] for desc in cursor.description] if cursor.description else []
                return dict(zip(columns, row))
            return None
        except Exception as e:
            print(f"✗ Error getting user: {e}")
            return None
    
    def get_all_users(self):
        """Get all registered users"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT id, name, employee_id, department, finger_id, created_at FROM users"
            cursor.execute(query)
            rows = cursor.fetchall()
            cursor.close()
            
            # Get column names
            columns = ['id', 'name', 'employee_id', 'department', 'finger_id', 'created_at']
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"✗ Error getting users: {e}")
            return []
    
    def get_face_encoding(self, user_id):
        """Get face encoding for a user"""
        try:
            cursor = self.connection.cursor()
            query = "SELECT face_encoding FROM users WHERE id = ?"
            cursor.execute(query, (user_id,))
            result = cursor.fetchone()
            cursor.close()
            
            if result and result[0]:
                return pickle.loads(result[0])
            return None
        except Exception as e:
            print(f"✗ Error getting face encoding: {e}")
            return None
    
    def process_attendance(self, user_id):
        """
        Process attendance with proper check-in/check-out logic:
        - First scan of the day = check-in (jam masuk)
        - Second scan of the day = check-out (jam pulang)
        - Only 1 record per user per day
        - Returns dict with status and details
        """
        try:
            cursor = self.connection.cursor()
            from datetime import datetime
            
            today = datetime.now().date()
            now = datetime.now()
            current_time = now.time()
            
            # Check if user already has attendance record today
            query = """
                SELECT id, check_in, check_out 
                FROM attendance 
                WHERE user_id = ? AND date = ?
            """
            cursor.execute(query, (user_id, today))
            existing_record = cursor.fetchone()
            
            if existing_record:
                record_id, check_in_time, check_out_time = existing_record
                
                # Check if already checked out
                if check_out_time is not None:
                    return {
                        'success': False,
                        'status': 'already_done',
                        'message': 'Anda sudah absen masuk dan pulang hari ini!',
                        'check_in': check_in_time,
                        'check_out': check_out_time
                    }
                
                # Record check-out (pulang)
                # Check if trying to check out too early (e.g., before 30 minutes)
                check_in_datetime = datetime.strptime(check_in_time, '%Y-%m-%d %H:%M:%S') if isinstance(check_in_time, str) else check_in_time
                minutes_diff = (now - check_in_datetime).total_seconds() / 60
                
                if minutes_diff < 5:  # Less than 5 minutes
                    return {
                        'success': False,
                        'status': 'too_early',
                        'message': f'Terlalu cepat! Tunggu {int(5 - minutes_diff)} menit lagi untuk absen pulang.',
                        'check_in': check_in_time
                    }
                
                # Update check-out time
                update_query = """
                    UPDATE attendance 
                    SET check_out = ? 
                    WHERE id = ?
                """
                cursor.execute(update_query, (now, record_id))
                self.connection.commit()
                cursor.close()
                
                return {
                    'success': True,
                    'status': 'check_out',
                    'message': f'✓ Absensi PULANG berhasil!',
                    'check_in': check_in_time,
                    'check_out': now
                }
            else:
                # Check if late (after 8:00 AM = 08:00)
                from datetime import time
                late_threshold = time(8, 0)  # 8 AM
                
                status = 'hadir'
                if current_time > late_threshold:
                    status = 'terlambat'
                
                # Create new attendance record (check-in)
                insert_query = """
                    INSERT INTO attendance (user_id, check_in, date, status)
                    VALUES (?, ?, ?, ?)
                """
                cursor.execute(insert_query, (user_id, now, today, status))
                self.connection.commit()
                attendance_id = cursor.lastrowid
                cursor.close()
                
                status_text = 'TERLAMBAT' if status == 'terlambat' else 'hadir'
                
                return {
                    'success': True,
                    'status': 'check_in',
                    'message': f'✓ Absensi {status_text} berhasil!',
                    'check_in': now,
                    'check_out': None
                }
                
        except Exception as e:
            print(f"✗ Error recording attendance: {e}")
            return {
                'success': False,
                'status': 'error',
                'message': f'Error: {str(e)}'
            }
    
    def record_attendance(self, user_id, check_in=True):
        """
        Legacy method - redirects to process_attendance
        Kept for backward compatibility
        """
        result = self.process_attendance(user_id)
        return result.get('success') if result else None
    
    def get_today_attendance(self):
        """Get today's attendance records"""
        try:
            cursor = self.connection.cursor()
            from datetime import datetime
            
            today = datetime.now().date()
            query = """
                SELECT a.id, a.user_id, a.check_in, a.check_out, a.date, a.status,
                       u.name, u.employee_id, u.department
                FROM attendance a
                JOIN users u ON a.user_id = u.id
                WHERE a.date = ?
                ORDER BY a.check_in DESC
            """
            cursor.execute(query, (today,))
            rows = cursor.fetchall()
            
            # Get column names BEFORE closing cursor
            columns = ['id', 'user_id', 'check_in', 'check_out', 'date', 'status',
                      'name', 'employee_id', 'department']
            cursor.close()
            
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"✗ Error getting attendance: {e}")
            return []
    
    def get_attendance_history(self, user_id=None, start_date=None, end_date=None):
        """Get attendance history (all - check-in and check-out)"""
        try:
            cursor = self.connection.cursor()
            
            query = """
                SELECT a.id, a.user_id, a.check_in, a.check_out, a.date, a.status,
                       u.name, u.employee_id, u.department
                FROM attendance a
                JOIN users u ON a.user_id = u.id
                WHERE 1=1
            """
            params = []
            
            if user_id:
                query += " AND a.user_id = ?"
                params.append(user_id)
            
            if start_date:
                query += " AND a.date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND a.date <= ?"
                params.append(end_date)
            
            query += " ORDER BY a.date DESC, a.check_in DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            # Get column names BEFORE closing cursor
            columns = ['id', 'user_id', 'check_in', 'check_out', 'date', 'status',
                      'name', 'employee_id', 'department']
            cursor.close()
            
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"✗ Error getting attendance history: {e}")
            return []
    
    def get_checkin_history(self, user_id=None, start_date=None, end_date=None):
        """Get only check-in attendance records (jam masuk)"""
        try:
            cursor = self.connection.cursor()
            
            query = """
                SELECT a.id, a.user_id, a.check_in, a.date, a.status,
                       u.name, u.employee_id, u.department
                FROM attendance a
                JOIN users u ON a.user_id = u.id
                WHERE a.check_in IS NOT NULL
            """
            params = []
            
            if user_id:
                query += " AND a.user_id = ?"
                params.append(user_id)
            
            if start_date:
                query += " AND a.date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND a.date <= ?"
                params.append(end_date)
            
            query += " ORDER BY a.date DESC, a.check_in DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            columns = ['id', 'user_id', 'check_in', 'date', 'status',
                      'name', 'employee_id', 'department']
            cursor.close()
            
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"✗ Error getting check-in history: {e}")
            return []
    
    def get_checkout_history(self, user_id=None, start_date=None, end_date=None):
        """Get only check-out attendance records (jam pulang)"""
        try:
            cursor = self.connection.cursor()
            
            query = """
                SELECT a.id, a.user_id, a.check_out, a.date, a.status,
                       u.name, u.employee_id, u.department
                FROM attendance a
                JOIN users u ON a.user_id = u.id
                WHERE a.check_out IS NOT NULL
            """
            params = []
            
            if user_id:
                query += " AND a.user_id = ?"
                params.append(user_id)
            
            if start_date:
                query += " AND a.date >= ?"
                params.append(start_date)
            
            if end_date:
                query += " AND a.date <= ?"
                params.append(end_date)
            
            query += " ORDER BY a.date DESC, a.check_out DESC"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            columns = ['id', 'user_id', 'check_out', 'date', 'status',
                      'name', 'employee_id', 'department']
            cursor.close()
            
            return [dict(zip(columns, row)) for row in rows]
        except Exception as e:
            print(f"✗ Error getting check-out history: {e}")
            return []
    
    def delete_user(self, user_id):
        """Delete user and their attendance records"""
        try:
            cursor = self.connection.cursor()
            
            # Delete attendance records first
            cursor.execute("DELETE FROM attendance WHERE user_id = ?", (user_id,))
            
            # Delete user
            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            
            self.connection.commit()
            cursor.close()
            
            print(f"✓ User deleted: ID {user_id}")
            return True
        except Exception as e:
            print(f"✗ Error deleting user: {e}")
            return False
    
    def close(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
            print("✓ Database connection closed")


# Global variable to hold database instance (lazy initialization)
_db_instance = None

def get_database():
    """Get database instance (lazy initialization)"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
