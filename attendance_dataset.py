"""
Attendance Dataset Module
Stores attendance data in separate CSV files organized by date
"""

import csv
import os
from datetime import datetime
from pathlib import Path


class AttendanceDataset:
    """Manages attendance data in CSV format organized by date"""
    
    def __init__(self, base_folder="attendance_data"):
        self.base_folder = base_folder
        self._ensure_folder_exists()
    
    def _ensure_folder_exists(self):
        """Create base folder if it doesn't exist"""
        Path(self.base_folder).mkdir(parents=True, exist_ok=True)
    
    def _get_filename(self, date=None):
        """Get filename for a specific date"""
        if date is None:
            date = datetime.now().date()
        return os.path.join(self.base_folder, f"absensi_{date}.csv")
    
    def _get_headers(self):
        """CSV headers"""
        return ["id", "user_id", "name", "employee_id", "type", "time", "date", "timestamp"]
    
    def record_attendance(self, user_id, name, employee_id, attendance_type):
        """
        Record attendance to CSV file
        attendance_type: 'masuk' or 'pulang'
        """
        now = datetime.now()
        date_str = now.strftime("%Y-%m-%d")
        time_str = now.strftime("%H:%M:%S")
        timestamp = now.strftime("%Y-%m-%d %H:%M:%S")
        
        filename = self._get_filename()
        file_exists = os.path.exists(filename)
        
        # Calculate ID
        record_id = self._get_next_id(date_str)
        
        try:
            with open(filename, 'a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                if not file_exists:
                    writer.writerow(self._get_headers())
                
                writer.writerow([
                    record_id,
                    user_id,
                    name,
                    employee_id,
                    attendance_type,
                    time_str,
                    date_str,
                    timestamp
                ])
            
            print(f"✓ Recorded {attendance_type} for {name} on {date_str}")
            return True
        except Exception as e:
            print(f"Error recording attendance: {e}")
            return False
    
    def _get_next_id(self, date_str):
        """Get next record ID for a specific date"""
        filename = self._get_filename(datetime.strptime(date_str, "%Y-%m-%d").date())
        
        if not os.path.exists(filename):
            return 1
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                rows = list(reader)
                if rows:
                    return len(rows) + 1
                return 1
        except:
            return 1
    
    def get_attendance_by_date(self, date=None):
        """Get all attendance records for a specific date"""
        if date is None:
            date = datetime.now().date()
        
        filename = self._get_filename(date)
        
        if not os.path.exists(filename):
            return []
        
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                reader = csv.reader(f)
                next(reader)  # Skip header
                return list(reader)
        except:
            return []
    
    def get_all_dates(self):
        """Get list of all dates with attendance data"""
        try:
            files = os.listdir(self.base_folder)
            dates = []
            for f in files:
                if f.startswith("absensi_") and f.endswith(".csv"):
                    date_str = f.replace("absensi_", "").replace(".csv", "")
                    dates.append(date_str)
            return sorted(dates, reverse=True)
        except:
            return []
    
    def check_already_recorded(self, user_id, attendance_type, date=None):
        """Check if user has already recorded attendance for the given type today"""
        records = self.get_attendance_by_date(date)
        
        for record in records:
            if record[1] == str(user_id) and record[4] == attendance_type:
                return True
        
        return False
    
    def get_summary(self, date=None):
        """Get summary of attendance for a specific date"""
        records = self.get_attendance_by_date(date)
        
        masuk_count = sum(1 for r in records if r[4] == 'masuk')
        pulang_count = sum(1 for r in records if r[4] == 'pulang')
        
        return {
            'total': len(records),
            'masuk': masuk_count,
            'pulang': pulang_count,
            'records': records
        }


# Global instance
_attendance_dataset = None

def get_attendance_dataset():
    """Get attendance dataset instance"""
    global _attendance_dataset
    if _attendance_dataset is None:
        _attendance_dataset = AttendanceDataset()
    return _attendance_dataset
