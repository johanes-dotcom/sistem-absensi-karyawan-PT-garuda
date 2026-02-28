"""
Main GUI Application for Biometric Attendance System
Modern UI with CustomTkinter - OPTIMIZED VERSION
"""

import customtkinter as ctk
from tkinter import messagebox, simpledialog
import cv2
import numpy as np
import threading
import time
import pickle
from datetime import datetime
from PIL import Image, ImageTk
import sys
import os

# Import project modules
import config
from database import Database, get_database
from fingerprint import create_fingerprint_sensor, ManualFingerprintID
from face_recognition import FaceRecognition, CameraHandler
from attendance_dataset import get_attendance_dataset
from export_pdf import get_pdf_exporter


class BiometricAttendanceApp(ctk.CTk):
    """Main application class"""
    
    # Color scheme
    COLORS = {
        'primary': '#1E3A5F',
        'secondary': '#2D5A87',
        'accent': '#4CAF50',
        'error': '#F44336',
        'warning': '#FF9800',
        'bg': '#0D1B2A',
        'bg_light': '#1B2838',
        'text': '#FFFFFF',
        'text_secondary': '#B0BEC5'
    }
    
    def __init__(self):
        super().__init__()
        
        # Window setup
        self.title(config.APP_TITLE)
        self.geometry(f"{config.APP_WIDTH}x{config.APP_HEIGHT}")
        self.resizable(False, False)
        self.configure(fg_color=self.COLORS['bg'])
        
        # Camera preview label reference
        self.camera_preview_label = None
        self.camera_preview_running = False
        self.camera_update_job = None
        
        # Attendance mode: 'masuk' or 'pulang'
        self.attendance_mode = 'masuk'
        
        # Initialize components
        self.db = get_database()
        self.fingerprint_sensor = create_fingerprint_sensor(use_mock=True)
        self.manual_fingerprint = ManualFingerprintID()
        self.face_recognition = FaceRecognition(
            tolerance=config.TOLERANCE, 
            model=config.MODEL
        )
        self.camera = None
        self.is_monitoring = False
        
        # Current state
        self.current_user = None
        self.registration_data = {}
        self.last_attempt_time = 0
        
        # Initialize attendance dataset
        self.attendance_dataset = get_attendance_dataset()
        
        # Setup UI
        self.setup_ui()
        
        # Load existing users
        self.load_users()
        
        # Connect fingerprint sensor
        self.fingerprint_sensor.connect()
        self.manual_fingerprint.connect()
        
        # Protocol handlers
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_ui(self):
        """Setup the user interface"""
        # Configure grid
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        
        # Left sidebar
        self.setup_sidebar()
        
        # Right panel
        self.setup_right_panel()
        
        # Main content area
        self.setup_main_area()
    
    def setup_sidebar(self):
        """Setup left sidebar"""
        sidebar = ctk.CTkFrame(self, width=220, corner_radius=0, 
                               fg_color=self.COLORS['primary'])
        sidebar.grid(row=0, column=0, sticky="nsew")
        
        # Title
        title_label = ctk.CTkLabel(
            sidebar, 
            text="📋 ABSENSI\nBIOMETRIK",
            font=ctk.CTkFont(size=20, weight="bold"),
            justify="center"
        )
        title_label.pack(pady=30, padx=20)
        
        # Menu buttons
        menus = [
            ("🏠 Dashboard", lambda: self.navigate_to(self.show_dashboard)),
            ("👤 Registrasi", lambda: self.navigate_to(self.show_registration)),
            ("📷 Absensi Wajah", lambda: self.navigate_to(self.show_face_attendance)),
            ("👆 Absensi Fingerprint", lambda: self.navigate_to(self.show_fingerprint_attendance)),
            ("📥 Riwayat Absen Masuk", lambda: self.navigate_to(self.show_checkin_history)),
            ("📤 Riwayat Absen Pulang", lambda: self.navigate_to(self.show_checkout_history)),
            ("📊 Semua Riwayat", lambda: self.navigate_to(self.show_attendance_history)),
            ("👥 Kelola Pengguna", lambda: self.navigate_to(self.show_manage_users)),
        ]
        
        for text, command in menus:
            btn = ctk.CTkButton(
                sidebar,
                text=text,
                command=command,
                fg_color="transparent",
                hover_color=self.COLORS['secondary'],
                anchor="w",
                font=ctk.CTkFont(size=14)
            )
            btn.pack(pady=5, padx=20, fill="x")
        
        # Separator
        ctk.CTkFrame(sidebar, height=2, fg_color=self.COLORS['secondary']).pack(pady=20, padx=20, fill="x")
        
        # Settings
        btn_settings = ctk.CTkButton(
            sidebar,
            text="⚙️ Pengaturan",
            command=lambda: self.navigate_to(self.show_settings),
            fg_color="transparent",
            anchor="w"
        )
        btn_settings.pack(pady=5, padx=20, fill="x")
        
        # Connection status
        self.status_label = ctk.CTkLabel(
            sidebar,
            text="● Terhubung",
            text_color=self.COLORS['accent'],
            font=ctk.CTkFont(size=12)
        )
        self.status_label.pack(side="bottom", pady=20)
    
    def navigate_to(self, page_func):
        """Navigate to a page - stops camera first"""
        self.stop_camera_preview()
        self.after(100, page_func)
    
    def setup_main_area(self):
        """Setup main content area"""
        main_frame = ctk.CTkFrame(self, fg_color=self.COLORS['bg_light'], corner_radius=0)
        main_frame.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        
        # Header
        header = ctk.CTkFrame(main_frame, fg_color="transparent")
        header.pack(fill="x", padx=20, pady=20)
        
        self.page_title = ctk.CTkLabel(
            header,
            text="Dashboard",
            font=ctk.CTkFont(size=28, weight="bold")
        )
        self.page_title.pack(side="left")
        
        # Content container
        self.content_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        self.content_frame.pack(fill="both", expand=True, padx=20, pady=10)
        
        # Show dashboard by default
        self.show_dashboard()
    
    def setup_right_panel(self):
        """Setup right panel for logs and status"""
        right_panel = ctk.CTkFrame(self, width=250, corner_radius=0, 
                                    fg_color=self.COLORS['primary'])
        right_panel.grid(row=0, column=2, sticky="nsew")
        
        # Title
        ctk.CTkLabel(
            right_panel,
            text="📊 Status Sistem",
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=20, padx=15)
        
        # Stats
        self.stats_frame = ctk.CTkFrame(right_panel, fg_color=self.COLORS['bg_light'])
        self.stats_frame.pack(pady=10, padx=15, fill="x")
        
        # Total users
        self.total_users_label = ctk.CTkLabel(
            self.stats_frame,
            text="👥 Total Pengguna: 0",
            font=ctk.CTkFont(size=14)
        )
        self.total_users_label.pack(pady=10, padx=10, anchor="w")
        
        # Today's attendance
        self.today_attendance_label = ctk.CTkLabel(
            self.stats_frame,
            text="✅ Hadir Hari Ini: 0",
            font=ctk.CTkFont(size=14)
        )
        self.today_attendance_label.pack(pady=10, padx=10, anchor="w")
        
        # Logs
        ctk.CTkLabel(
            right_panel,
            text="📝 Log Aktivitas",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=(30, 10), padx=15)
        
        self.log_text = ctk.CTkTextbox(
            right_panel,
            height=300,
            font=ctk.CTkFont(size=11),
            text_color=self.COLORS['text_secondary']
        )
        self.log_text.pack(pady=5, padx=15, fill="both", expand=True)
        self.log("Sistem dimulai...")
    
    def log(self, message):
        """Add log message"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert("end", f"[{timestamp}] {message}\n")
        self.log_text.see("end")
    
    def clear_content(self):
        """Clear main content frame"""
        self.stop_camera_preview()
        
        for widget in self.content_frame.winfo_children():
            widget.destroy()
    
    def update_camera_preview(self):
        """Update camera preview in the label - OPTIMIZED for speed"""
        if not self.camera_preview_running:
            return
        
        frame = self.camera.get_frame()
        
        if frame is not None:
            success, encoding, location = self.face_recognition.detect_face(frame)
            
            if success:
                label_text = "Mendeteksi..."
                color = (0, 255, 0)
                
                found, user_id, _ = self.face_recognition.recognize_face(encoding)
                if found:
                    user = self.db.get_user_by_id(user_id)
                    if user:
                        label_text = user['name']
                        color = (0, 255, 0)
                        self.record_face_attendance(user_id, user['name'])
                
                self.camera.draw_face_box(frame, location, label_text, color)
            
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_rgb = cv2.resize(frame_rgb, (400, 300))
            
            img = Image.fromarray(frame_rgb)
            photo = ImageTk.PhotoImage(image=img)
            
            self.camera_preview_label.configure(image=photo)
            self.camera_preview_label.image = photo
        
        if self.camera_preview_running:
            self.camera_update_job = self.after(15, self.update_camera_preview)
    
    def record_face_attendance(self, user_id, user_name):
        """Record attendance when face is recognized"""
        current_time = time.time()
        time_diff = current_time - self.last_attempt_time
        if time_diff < 10:
            return
        
        self.last_attempt_time = current_time
        
        result = self.record_attendance_by_mode(user_id, self.attendance_mode)
        
        if result['success']:
            time_str = result['time']
            if self.attendance_mode == 'masuk':
                self.face_result_label.configure(
                    text=f"✓ {user_name} - MASUK ({time_str})",
                    text_color=self.COLORS['accent']
                )
                self.log(f"Absensi Wajah MASUK: {user_name} pukul {time_str}")
            else:
                self.face_result_label.configure(
                    text=f"✓ {user_name} - PULANG ({time_str})",
                    text_color=self.COLORS['accent']
                )
                self.log(f"Absensi Wajah PULANG: {user_name} pukul {time_str}")
            
            self.update_stats()
        else:
            self.face_result_label.configure(
                text=f"⚠️ {result['message']}",
                text_color=self.COLORS['warning']
            )
            self.log(f"Absensi ditolak: {result['message']}")
    
    def start_camera_preview(self):
        """Start camera preview in the label - FIXED for better reliability"""
        if self.camera_preview_running:
            return True
        
        # Try different camera indices if camera fails
        for camera_index in [0, 1, 2]:
            self.camera = CameraHandler(camera_index)
            if self.camera.start():
                break
        
        if not self.camera or not hasattr(self.camera, 'capture') or not self.camera.capture:
            messagebox.showerror("Error", "Tidak dapat mengakses kamera!\nPastikan kamera terhubung dan tidak digunakan aplikasi lain.")
            return False
        
        # Simple camera settings for reliability
        try:
            self.camera.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        except:
            pass
        
        self.camera_preview_running = True
        self.update_camera_preview()
        return True
    
    def stop_camera_preview(self):
        """Stop camera preview"""
        self.camera_preview_running = False
        
        if self.camera_update_job:
            try:
                self.after_cancel(self.camera_update_job)
            except:
                pass
            self.camera_update_job = None
        
        if self.camera:
            self.camera.stop()
            self.camera = None
        
        if self.camera_preview_label:
            try:
                self.camera_preview_label.configure(image=None, text="[Kamera]\n\nKamera akan muncul di sini")
                self.camera_preview_label.image = None
            except:
                pass
    
    def show_dashboard(self):
        """Show dashboard page - Professional design"""
        self.page_title.configure(text="Dashboard")
        self.clear_content()
        
        # Get data
        users = self.db.get_all_users()
        attendance = self.db.get_today_attendance()
        
        # Welcome section
        welcome_frame = ctk.CTkFrame(self.content_frame, fg_color=self.COLORS['primary'], corner_radius=15)
        welcome_frame.pack(fill="x", pady=(0, 20))
        
        ctk.CTkLabel(
            welcome_frame,
            text="SELAMAT DATANG",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color="white"
        ).pack(pady=(25, 5))
        
        ctk.CTkLabel(
            welcome_frame,
            text=f"Tanggal: {datetime.now().strftime('%d %B %Y')}",
            font=ctk.CTkFont(size=14),
            text_color="#B0BEC5"
        ).pack(pady=(0, 25))
        
        # Stats cards row
        stats_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        stats_frame.pack(fill="x", pady=10)
        
        # Card 1: Total Users
        card1 = ctk.CTkFrame(stats_frame, fg_color=self.COLORS['primary'], corner_radius=15)
        card1.pack(side="left", padx=8, pady=10, fill="both", expand=True)
        
        ctk.CTkLabel(card1, text="👥", font=ctk.CTkFont(size=40)).pack(pady=(20, 5))
        ctk.CTkLabel(card1, text=str(len(users)), font=ctk.CTkFont(size=36, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(card1, text="Total Pengguna", font=ctk.CTkFont(size=12), text_color="#B0BEC5").pack(pady=(0, 20))
        
        # Card 2: Present Today
        card2 = ctk.CTkFrame(stats_frame, fg_color=self.COLORS['accent'], corner_radius=15)
        card2.pack(side="left", padx=8, pady=10, fill="both", expand=True)
        
        ctk.CTkLabel(card2, text="✅", font=ctk.CTkFont(size=40)).pack(pady=(20, 5))
        ctk.CTkLabel(card2, text=str(len(attendance)), font=ctk.CTkFont(size=36, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(card2, text="Hadir Hari Ini", font=ctk.CTkFont(size=12), text_color="#B0BEC5").pack(pady=(0, 20))
        
        # Card 3: Not Present
        not_present = len(users) - len(attendance)
        card3 = ctk.CTkFrame(stats_frame, fg_color=self.COLORS['warning'], corner_radius=15)
        card3.pack(side="left", padx=8, pady=10, fill="both", expand=True)
        
        ctk.CTkLabel(card3, text="❌", font=ctk.CTkFont(size=40)).pack(pady=(20, 5))
        ctk.CTkLabel(card3, text=str(not_present), font=ctk.CTkFont(size=36, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(card3, text="Belum Absen", font=ctk.CTkFont(size=12), text_color="#B0BEC5").pack(pady=(0, 20))
        
        # Card 4: Current Time
        card4 = ctk.CTkFrame(stats_frame, fg_color=self.COLORS['secondary'], corner_radius=15)
        card4.pack(side="left", padx=8, pady=10, fill="both", expand=True)
        
        ctk.CTkLabel(card4, text="🕐", font=ctk.CTkFont(size=40)).pack(pady=(20, 5))
        ctk.CTkLabel(card4, text=datetime.now().strftime("%H:%M"), font=ctk.CTkFont(size=36, weight="bold"), text_color="white").pack()
        ctk.CTkLabel(card4, text="Waktu Sekarang", font=ctk.CTkFont(size=12), text_color="#B0BEC5").pack(pady=(0, 20))
        
        # Quick Actions section
        ctk.CTkLabel(
            self.content_frame,
            text="⚡ Aksi Cepat",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=(20, 15), anchor="w")
        
        action_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        action_frame.pack(fill="x")
        
        ctk.CTkButton(
            action_frame,
            text="📷 Absensi Wajah",
            command=lambda: self.navigate_to(self.show_face_attendance),
            fg_color=self.COLORS['accent'],
            font=ctk.CTkFont(size=14, weight="bold"),
            height=50
        ).pack(side="left", padx=10, fill="x", expand=True)
        
        ctk.CTkButton(
            action_frame,
            text="👆 Absensi Fingerprint",
            command=lambda: self.navigate_to(self.show_fingerprint_attendance),
            fg_color=self.COLORS['secondary'],
            font=ctk.CTkFont(size=14, weight="bold"),
            height=50
        ).pack(side="left", padx=10, fill="x", expand=True)
        
        ctk.CTkButton(
            action_frame,
            text="➕ Tambah Pengguna",
            command=lambda: self.navigate_to(self.show_registration),
            fg_color=self.COLORS['primary'],
            font=ctk.CTkFont(size=14, weight="bold"),
            height=50
        ).pack(side="left", padx=10, fill="x", expand=True)
        
        self.update_stats()

    
    def show_registration(self):
        """Show registration page"""
        self.page_title.configure(text="Registrasi Pengguna")
        self.clear_content()
        
        scroll_frame = ctk.CTkScrollableFrame(
            self.content_frame,
            fg_color="transparent"
        )
        scroll_frame.pack(fill="both", expand=True)
        
        ctk.CTkLabel(
            scroll_frame,
            text="📝 Form Registrasi Pengguna Baru",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)
        
        ctk.CTkLabel(scroll_frame, text="Nama Lengkap:").pack(anchor="w", padx=20, pady=(10, 5))
        self.reg_name = ctk.CTkEntry(scroll_frame, placeholder_text="Masukkan nama lengkap")
        self.reg_name.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(scroll_frame, text="ID Karyawan:").pack(anchor="w", padx=20, pady=(10, 5))
        self.reg_employee_id = ctk.CTkEntry(scroll_frame, placeholder_text="Masukkan ID karyawan")
        self.reg_employee_id.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(scroll_frame, text="Departemen:").pack(anchor="w", padx=20, pady=(10, 5))
        self.reg_department = ctk.CTkEntry(scroll_frame, placeholder_text="Masukkan departemen")
        self.reg_department.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkLabel(
            scroll_frame,
            text="────────────────── Data Biometrik ──────────────────",
            font=ctk.CTkFont(size=14),
            text_color=self.COLORS['text_secondary']
        ).pack(pady=15)
        
        btn_frame = ctk.CTkFrame(scroll_frame, fg_color="transparent")
        btn_frame.pack(pady=10, fill="x", padx=20)
        
        self.btn_capture_face = ctk.CTkButton(
            btn_frame,
            text="📷 Capture Wajah",
            command=self.capture_face_registration,
            fg_color=self.COLORS['secondary'],
            height=50,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.btn_capture_face.pack(side="left", padx=5, fill="x", expand=True)
        
        self.btn_capture_finger = ctk.CTkButton(
            btn_frame,
            text="👆 Input Fingerprint",
            command=self.capture_fingerprint_registration,
            fg_color=self.COLORS['secondary'],
            height=50,
            font=ctk.CTkFont(size=14, weight="bold")
        )
        self.btn_capture_finger.pack(side="left", padx=5, fill="x", expand=True)
        
        self.reg_face_status = ctk.CTkLabel(
            scroll_frame,
            text="❌ Wajah: Belum dicapture",
            text_color=self.COLORS['error'],
            font=ctk.CTkFont(size=12)
        )
        self.reg_face_status.pack(pady=5)
        
        self.reg_finger_status = ctk.CTkLabel(
            scroll_frame,
            text="❌ Fingerprint: Belum diinput",
            text_color=self.COLORS['error'],
            font=ctk.CTkFont(size=12)
        )
        self.reg_finger_status.pack(pady=5)
        
        self.btn_submit = ctk.CTkButton(
            scroll_frame,
            text="✅ DAFTAR PENGGUNA BARU",
            command=self.submit_registration,
            fg_color=self.COLORS['accent'],
            hover_color="#45a049",
            height=60,
            font=ctk.CTkFont(size=18, weight="bold")
        )
        self.btn_submit.pack(pady=20, padx=20, fill="x")
    
    def show_face_attendance(self):
        """Show face attendance page"""
        self.page_title.configure(text="Absensi Wajah")
        self.clear_content()
        
        mode_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        mode_frame.pack(pady=10)
        
        ctk.CTkLabel(
            mode_frame,
            text="Pilih Jenis Absensi:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=10)
        
        self.attendance_mode_var = ctk.StringVar(value="masuk")
        
        def on_mode_change():
            self.attendance_mode = self.attendance_mode_var.get()
            self.log(f"Mode absensi: {self.attendance_mode.upper()}")
        
        ctk.CTkRadioButton(
            mode_frame,
            text="📥 Absen MASUK",
            variable=self.attendance_mode_var,
            value="masuk",
            command=on_mode_change,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        ctk.CTkRadioButton(
            mode_frame,
            text="📤 Absen PULANG",
            variable=self.attendance_mode_var,
            value="pulang",
            command=on_mode_change,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        ctk.CTkLabel(
            self.content_frame,
            text="📷 Posisikan wajah Anda di depan kamera",
            font=ctk.CTkFont(size=16)
        ).pack(pady=10)
        
        self.camera_preview_label = ctk.CTkLabel(
            self.content_frame,
            text="[Kamera]\n\nMemuat kamera...",
            font=ctk.CTkFont(size=14),
            width=400,
            height=300,
            fg_color="black"
        )
        self.camera_preview_label.pack(pady=10)
        
        if not self.start_camera_preview():
            self.camera_preview_label.configure(text="[Error]\n\nTidak dapat mengakses kamera")
        
        self.face_result_label = ctk.CTkLabel(
            self.content_frame,
            text="",
            font=ctk.CTkFont(size=18)
        )
        self.face_result_label.pack(pady=10)
    
    def show_fingerprint_attendance(self):
        """Show fingerprint attendance page"""
        self.page_title.configure(text="Absensi Fingerprint")
        self.clear_content()
        
        mode_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        mode_frame.pack(pady=10)
        
        ctk.CTkLabel(
            mode_frame,
            text="Pilih Jenis Absensi:",
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(side="left", padx=10)
        
        self.attendance_mode_var = ctk.StringVar(value="masuk")
        
        def on_mode_change():
            self.attendance_mode = self.attendance_mode_var.get()
            self.log(f"Mode absensi: {self.attendance_mode.upper()}")
        
        ctk.CTkRadioButton(
            mode_frame,
            text="📥 Absen MASUK",
            variable=self.attendance_mode_var,
            value="masuk",
            command=on_mode_change,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        ctk.CTkRadioButton(
            mode_frame,
            text="📤 Absen PULANG",
            variable=self.attendance_mode_var,
            value="pulang",
            command=on_mode_change,
            font=ctk.CTkFont(size=14)
        ).pack(side="left", padx=10)
        
        ctk.CTkLabel(
            self.content_frame,
            text="👆 Masukkan ID Fingerprint Anda",
            font=ctk.CTkFont(size=16)
        ).pack(pady=20)
        
        ctk.CTkLabel(
            self.content_frame,
            text="👆",
            font=ctk.CTkFont(size=80)
        ).pack(pady=20)
        
        input_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        input_frame.pack(pady=20)
        
        ctk.CTkLabel(input_frame, text="ID Fingerprint:").pack(side="left", padx=10)
        
        self.finger_id_entry = ctk.CTkEntry(
            input_frame, 
            width=300, 
            height=40,
            font=ctk.CTkFont(size=14),
            placeholder_text="Masukkan ID Fingerprint"
        )
        self.finger_id_entry.pack(side="left", padx=10)
        
        ctk.CTkButton(
            self.content_frame,
            text="✓ Verifikasi & Absensi",
            command=self.verify_fingerprint_attendance,
            fg_color=self.COLORS['accent'],
            height=50,
            width=250,
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=20)
        
        self.finger_result_label = ctk.CTkLabel(
            self.content_frame,
            text="",
            font=ctk.CTkFont(size=18)
        )
        self.finger_result_label.pack(pady=10)
    
    def verify_fingerprint_attendance(self):
        """Verify fingerprint ID and record attendance"""
        finger_id = self.finger_id_entry.get().strip()
        
        if not finger_id:
            self.finger_result_label.configure(
                text="⚠️ Silakan masukkan ID Fingerprint",
                text_color=self.COLORS['warning']
            )
            return
        
        self.log(f"Mencoba verifikasi fingerprint ID: {finger_id}")
        
        user = self.db.get_user_by_finger_id(finger_id)
        
        if user:
            result = self.record_attendance_by_mode(user['id'], self.attendance_mode)
            
            if result['success']:
                time_str = result['time']
                if self.attendance_mode == 'masuk':
                    self.finger_result_label.configure(
                        text=f"✓ {user['name']} - MASUK ({time_str})",
                        text_color=self.COLORS['accent']
                    )
                    self.log(f"Absensi MASUK: {user['name']} pukul {time_str}")
                else:
                    self.finger_result_label.configure(
                        text=f"✓ {user['name']} - PULANG ({time_str})",
                        text_color=self.COLORS['accent']
                    )
                    self.log(f"Absensi PULANG: {user['name']} pukul {time_str}")
            else:
                self.finger_result_label.configure(
                    text=f"⚠️ {result['message']}",
                    text_color=self.COLORS['warning']
                )
                self.log(f"Absensi ditolak: {result['message']}")
        else:
            self.finger_result_label.configure(
                text="❌ ID Fingerprint tidak terdaftar",
                text_color=self.COLORS['error']
            )
            self.log("Fingerprint tidak terdaftar")
    
    def record_attendance_by_mode(self, user_id, mode):
        """Record attendance based on mode (masuk/pulang)"""
        from datetime import datetime
        
        user = self.db.get_user_by_id(user_id)
        if not user:
            return {'success': False, 'message': 'User tidak ditemukan'}
        
        now = datetime.now()
        time_str = now.strftime("%H:%M:%S")
        today = datetime.now().date()
        
        try:
            cursor = self.db.connection.cursor()
            
            cursor.execute(
                "SELECT id, check_in, check_out FROM attendance WHERE user_id = ? AND date = ?",
                (user_id, today)
            )
            existing = cursor.fetchone()
            
            if mode == 'masuk':
                if existing and existing[1] is not None:
                    cursor.close()
                    return {'success': False, 'message': 'Anda sudah absen masuk hari ini'}
                
                if existing:
                    cursor.execute(
                        "UPDATE attendance SET check_in = ? WHERE id = ?",
                        (now, existing[0])
                    )
                else:
                    cursor.execute(
                        "INSERT INTO attendance (user_id, check_in, date, status) VALUES (?, ?, ?, ?)",
                        (user_id, now, today, 'hadir')
                    )
                
                self.db.connection.commit()
                cursor.close()
                
                # Also save to CSV dataset
                self.attendance_dataset.record_attendance(
                    user_id, user['name'], user['employee_id'], 'masuk'
                )
                
                return {'success': True, 'time': time_str, 'status': 'masuk'}
            else:
                if not existing:
                    cursor.close()
                    return {'success': False, 'message': 'Anda belum absen masuk hari ini'}
                
                if existing[2] is not None:
                    cursor.close()
                    return {'success': False, 'message': 'Anda sudah absen pulang hari ini'}
                
                cursor.execute(
                    "UPDATE attendance SET check_out = ? WHERE id = ?",
                    (now, existing[0])
                )
                self.db.connection.commit()
                cursor.close()
                
                # Also save to CSV dataset
                self.attendance_dataset.record_attendance(
                    user_id, user['name'], user['employee_id'], 'pulang'
                )
                
                return {'success': True, 'time': time_str, 'status': 'pulang'}
                
        except Exception as e:
            print(f"Error recording attendance: {e}")
            return {'success': False, 'message': str(e)}
    
    def show_checkin_history(self):
        """Show check-in history page - from CSV dataset"""
        self.page_title.configure(text="Riwayat Absen Masuk")
        self.clear_content()
        
        # Date selector
        date_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        date_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(date_frame, text="Pilih Tanggal:", font=ctk.CTkFont(size=14)).pack(side="left", padx=10)
        
        dates = self.attendance_dataset.get_all_dates()
        if not dates:
            dates = [datetime.now().strftime("%Y-%m-%d")]
        
        date_var = ctk.StringVar(value=dates[0] if dates else datetime.now().strftime("%Y-%m-%d"))
        
        date_combo = ctk.CTkComboBox(
            date_frame,
            values=dates,
            variable=date_var,
            command=lambda _: self._refresh_history(date_var.get(), 'masuk')
        )
        date_combo.pack(side="left", padx=10)
        
        # Table frame
        table_frame = ctk.CTkScrollableFrame(self.content_frame, fg_color=self.COLORS['bg_light'])
        table_frame.pack(fill="both", expand=True, pady=10)
        
        headers = ["No", "Nama", "ID Karyawan", "Jam Masuk", "Tanggal"]
        
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                table_frame,
                text=header,
                font=ctk.CTkFont(weight="bold", size=14),
                width=150
            ).grid(row=0, column=i, padx=10, pady=15)
        
        # Get data from CSV
        from datetime import datetime
        selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d").date()
        records = self.attendance_dataset.get_attendance_by_date(selected_date)
        
        # Filter only 'masuk' type
        masuk_records = [r for r in records if len(r) > 4 and r[4] == 'masuk']
        
        for row_idx, record in enumerate(masuk_records[:50], start=1):
            data = [str(row_idx), record[2], record[3], record[5], record[6]]
            
            for col_idx, value in enumerate(data):
                ctk.CTkLabel(
                    table_frame,
                    text=str(value),
                    width=150
                ).grid(row=row_idx, column=col_idx, padx=10, pady=8)
        
        # Summary
        ctk.CTkLabel(
            self.content_frame,
            text=f"Total: {len(masuk_records)} records",
            font=ctk.CTkFont(size=12),
            text_color=self.COLORS['text_secondary']
        ).pack(pady=5)
        
        # Store date var for refresh
        self._history_date_var = date_var
    
    def show_checkout_history(self):
        """Show check-out history page - from CSV dataset"""
        self.page_title.configure(text="Riwayat Absen Pulang")
        self.clear_content()
        
        # Date selector
        date_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        date_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(date_frame, text="Pilih Tanggal:", font=ctk.CTkFont(size=14)).pack(side="left", padx=10)
        
        dates = self.attendance_dataset.get_all_dates()
        if not dates:
            dates = [datetime.now().strftime("%Y-%m-%d")]
        
        date_var = ctk.StringVar(value=dates[0] if dates else datetime.now().strftime("%Y-%m-%d"))
        
        date_combo = ctk.CTkComboBox(
            date_frame,
            values=dates,
            variable=date_var
        )
        date_combo.pack(side="left", padx=10)
        
        # Table frame
        table_frame = ctk.CTkScrollableFrame(self.content_frame, fg_color=self.COLORS['bg_light'])
        table_frame.pack(fill="both", expand=True, pady=10)
        
        headers = ["No", "Nama", "ID Karyawan", "Jam Pulang", "Tanggal"]
        
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                table_frame,
                text=header,
                font=ctk.CTkFont(weight="bold", size=14),
                width=150
            ).grid(row=0, column=i, padx=10, pady=15)
        
        # Get data from CSV
        from datetime import datetime
        selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d").date()
        records = self.attendance_dataset.get_attendance_by_date(selected_date)
        
        # Filter only 'pulang' type
        pulang_records = [r for r in records if len(r) > 4 and r[4] == 'pulang']
        
        for row_idx, record in enumerate(pulang_records[:50], start=1):
            data = [str(row_idx), record[2], record[3], record[5], record[6]]
            
            for col_idx, value in enumerate(data):
                ctk.CTkLabel(
                    table_frame,
                    text=str(value),
                    width=150
                ).grid(row=row_idx, column=col_idx, padx=10, pady=8)
        
        # Summary
        ctk.CTkLabel(
            self.content_frame,
            text=f"Total: {len(pulang_records)} records",
            font=ctk.CTkFont(size=12),
            text_color=self.COLORS['text_secondary']
        ).pack(pady=5)
    
    def show_attendance_history(self):
        """Show all attendance history page - from CSV dataset"""
        self.page_title.configure(text="Semua Riwayat Absensi")
        self.clear_content()
        
        # Date selector
        date_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        date_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(date_frame, text="Pilih Tanggal:", font=ctk.CTkFont(size=14)).pack(side="left", padx=10)
        
        dates = self.attendance_dataset.get_all_dates()
        if not dates:
            dates = [datetime.now().strftime("%Y-%m-%d")]
        
        date_var = ctk.StringVar(value=dates[0] if dates else datetime.now().strftime("%Y-%m-%d"))
        
        date_combo = ctk.CTkComboBox(
            date_frame,
            values=dates,
            variable=date_var
        )
        date_combo.pack(side="left", padx=10)
        
        # Table frame
        table_frame = ctk.CTkScrollableFrame(self.content_frame, fg_color=self.COLORS['bg_light'])
        table_frame.pack(fill="both", expand=True, pady=10)
        
        headers = ["No", "Nama", "ID", "Jenis", "Jam", "Tanggal"]
        
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                table_frame,
                text=header,
                font=ctk.CTkFont(weight="bold", size=14),
                width=100
            ).grid(row=0, column=i, padx=8, pady=15)
        
        # Get data from CSV
        from datetime import datetime
        selected_date = datetime.strptime(date_var.get(), "%Y-%m-%d").date()
        records = self.attendance_dataset.get_attendance_by_date(selected_date)
        
        for row_idx, record in enumerate(records[:50], start=1):
            type_icon = "📥" if record[4] == 'masuk' else "📤"
            data = [str(row_idx), record[2], record[3], f"{type_icon} {record[4].upper()}", record[5], record[6]]
            
            for col_idx, value in enumerate(data):
                ctk.CTkLabel(
                    table_frame,
                    text=str(value),
                    width=100
                ).grid(row=row_idx, column=col_idx, padx=8, pady=8)
        
        # Summary
        masuk_count = sum(1 for r in records if len(r) > 4 and r[4] == 'masuk')
        pulang_count = sum(1 for r in records if len(r) > 4 and r[4] == 'pulang')
        
        ctk.CTkLabel(
            self.content_frame,
            text=f"Total: {len(records)} | Masuk: {masuk_count} | Pulang: {pulang_count}",
            font=ctk.CTkFont(size=12),
            text_color=self.COLORS['text_secondary']
        ).pack(pady=5)
        
        # Export PDF button
        def export_to_pdf():
            pdf_exporter = get_pdf_exporter()
            result = pdf_exporter.export_attendance_pdf(records, date_var.get())
            
            if result['success']:
                messagebox.showinfo(
                    "Sukses", 
                    f"Laporan PDF berhasil dibuat!\n\nFile: {result['filename']}\nLokasi: {result['path']}"
                )
                self.log(f"Exported PDF: {result['filename']}")
            else:
                messagebox.showerror("Error", f"Gagal export PDF: {result.get('message', 'Unknown error')}")
        
        ctk.CTkButton(
            self.content_frame,
            text="📄 Export ke PDF",
            command=export_to_pdf,
            fg_color=self.COLORS['error'],
            height=40,
            font=ctk.CTkFont(size=14, weight="bold")
        ).pack(pady=10)
    
    def show_manage_users(self):
        """Show user management page with edit functionality"""
        self.page_title.configure(text="Kelola Pengguna")
        self.clear_content()
        
        # Search frame
        search_frame = ctk.CTkFrame(self.content_frame, fg_color="transparent")
        search_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(search_frame, text="🔍").pack(side="left", padx=10)
        
        search_entry = ctk.CTkEntry(search_frame, placeholder_text="Cari berdasarkan nama atau ID...", width=300)
        search_entry.pack(side="left", padx=10)
        
        def search_users():
            query = search_entry.get().lower()
            users = self.db.get_all_users()
            
            if query:
                filtered = [u for u in users if query in u['name'].lower() or query in str(u['employee_id']).lower()]
            else:
                filtered = users
            
            refresh_table(filtered)
        
        ctk.CTkButton(search_frame, text="Cari", command=search_users, width=80).pack(side="left", padx=10)
        
        # Table frame
        table_frame = ctk.CTkScrollableFrame(self.content_frame, fg_color=self.COLORS['bg_light'])
        table_frame.pack(fill="both", expand=True, pady=10)
        
        headers = ["No", "Nama", "ID Karyawan", "Departemen", "ID Finger", "Aksi"]
        
        for i, header in enumerate(headers):
            ctk.CTkLabel(
                table_frame,
                text=header,
                font=ctk.CTkFont(weight="bold", size=13),
                width=100
            ).grid(row=0, column=i, padx=5, pady=15)
        
        users = self.db.get_all_users()
        
        def refresh_table(users_list):
            # Clear existing rows (except header)
            for widget in table_frame.grid_slaves():
                if int(widget.grid_info()["row"]) > 0:
                    widget.destroy()
            
            for row_idx, user in enumerate(users_list[:20], start=1):
                data = [
                    str(row_idx),
                    user['name'],
                    user['employee_id'],
                    user['department'] or "-",
                    user['finger_id'] or "-"
                ]
                
                for col_idx, value in enumerate(data):
                    ctk.CTkLabel(
                        table_frame,
                        text=str(value),
                        width=100
                    ).grid(row=row_idx, column=col_idx, padx=5, pady=8)
                
                # Action buttons frame
                btn_frame = ctk.CTkFrame(table_frame, fg_color="transparent")
                btn_frame.grid(row=row_idx, column=5, padx=5, pady=8)
                
                ctk.CTkButton(
                    btn_frame,
                    text="✏️ Edit",
                    width=60,
                    fg_color=self.COLORS['secondary'],
                    command=lambda uid=user['id']: self._edit_user(uid)
                ).pack(side="left", padx=2)
                
                ctk.CTkButton(
                    btn_frame,
                    text="🗑️",
                    width=40,
                    fg_color=self.COLORS['error'],
                    command=lambda uid=user['id']: self._confirm_delete_user(uid)
                ).pack(side="left", padx=2)
        
        refresh_table(users)
    
    def _edit_user(self, user_id):
        """Edit user with admin password verification"""
        if not self.verify_admin_password():
            return
        
        user = self.db.get_user_by_id(user_id)
        if not user:
            messagebox.showerror("Error", "User tidak ditemukan!")
            return
        
        # Show edit dialog
        edit_window = ctk.CTkToplevel(self)
        edit_window.title("✏️ Edit Data Pengguna")
        edit_window.geometry("550x600")
        edit_window.configure(fg_color=self.COLORS['bg'])
        edit_window.resizable(False, False)
        
        ctk.CTkLabel(
            edit_window,
            text="✏️ Edit Data Pengguna",
            font=ctk.CTkFont(size=20, weight="bold")
        ).pack(pady=20)
        
        # Name
        ctk.CTkLabel(edit_window, text="Nama Lengkap:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=30, pady=(15, 5))
        name_entry = ctk.CTkEntry(edit_window, placeholder_text="Nama lengkap", height=40, font=ctk.CTkFont(size=14))
        name_entry.insert(0, user['name'])
        name_entry.pack(fill="x", padx=30, pady=5)
        
        # Employee ID
        ctk.CTkLabel(edit_window, text="ID Karyawan:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=30, pady=(15, 5))
        emp_id_entry = ctk.CTkEntry(edit_window, placeholder_text="ID Karyawan", height=40, font=ctk.CTkFont(size=14))
        emp_id_entry.insert(0, user['employee_id'])
        emp_id_entry.pack(fill="x", padx=30, pady=5)
        
        # Department
        ctk.CTkLabel(edit_window, text="Departemen:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=30, pady=(15, 5))
        dept_entry = ctk.CTkEntry(edit_window, placeholder_text="Departemen", height=40, font=ctk.CTkFont(size=14))
        dept_entry.insert(0, user['department'] or "")
        dept_entry.pack(fill="x", padx=30, pady=5)
        
        # Fingerprint ID
        ctk.CTkLabel(edit_window, text="ID Fingerprint:", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=30, pady=(15, 5))
        finger_entry = ctk.CTkEntry(edit_window, placeholder_text="ID Fingerprint", height=40, font=ctk.CTkFont(size=14))
        finger_entry.insert(0, user['finger_id'] or "")
        finger_entry.pack(fill="x", padx=30, pady=5)
        
        def save_changes():
            new_name = name_entry.get().strip()
            new_emp_id = emp_id_entry.get().strip()
            new_dept = dept_entry.get().strip()
            new_finger = finger_entry.get().strip()
            
            if not new_name or not new_emp_id:
                messagebox.showerror("Error", "Nama dan ID Karyawan wajib diisi!")
                return
            
            # Update in database
            try:
                cursor = self.db.connection.cursor()
                cursor.execute(
                    "UPDATE users SET name = ?, employee_id = ?, department = ?, finger_id = ? WHERE id = ?",
                    (new_name, new_emp_id, new_dept, new_finger if new_finger else None, user_id)
                )
                self.db.connection.commit()
                cursor.close()
                
                messagebox.showinfo("Sukses", "Data berhasil diperbarui!")
                self.log(f"User edited: {new_name} (ID: {new_emp_id})")
                edit_window.destroy()
                self.show_manage_users()
                
            except Exception as e:
                messagebox.showerror("Error", f"Gagal memperbarui data: {str(e)}")
        
        ctk.CTkButton(
            edit_window,
            text="💾 SIMPAN PERUBAHAN",
            command=save_changes,
            fg_color=self.COLORS['accent'],
            hover_color="#45a049",
            height=50,
            font=ctk.CTkFont(size=16, weight="bold")
        ).pack(pady=30, padx=30, fill="x")
    
    def _confirm_delete_user(self, user_id):
        """Delete user with admin password verification"""
        if not self.verify_admin_password():
            return
        
        user = self.db.get_user_by_id(user_id)
        if not user:
            messagebox.showerror("Error", "User tidak ditemukan!")
            return
        
        if messagebox.askyesno("Konfirmasi", f"Apakah Anda yakin ingin menghapus pengguna {user['name']}?"):
            if self.db.delete_user(user_id):
                messagebox.showinfo("Sukses", "Pengguna berhasil dihapus!")
                self.log(f"User deleted: {user['name']}")
                self.load_users()
                self.show_manage_users()
    

    def verify_admin_password(self):
        """Verify admin password for editing user data"""
        password = simpledialog.askstring(
            "Verifikasi Admin",
            "Masukkan Password Admin:",
            show="*",
            parent=self
        )
        
        if password == config.ADMIN_PASSWORD:
            return True
        else:
            messagebox.showerror("Error", "Password Admin salah!")
            return False

    def show_settings(self):
        """Show settings page"""
        self.page_title.configure(text="Pengaturan")
        self.clear_content()
        
        settings_frame = ctk.CTkFrame(self.content_frame, fg_color=self.COLORS['bg_light'])
        settings_frame.pack(pady=20, padx=50, fill="x")
        
        ctk.CTkLabel(
            settings_frame,
            text="⚙️ Pengaturan Sistem",
            font=ctk.CTkFont(size=18, weight="bold")
        ).pack(pady=20)
        
        ctk.CTkLabel(settings_frame, text="Indeks Kamera:").pack(anchor="w", padx=20, pady=(10, 5))
        self.setting_camera = ctk.CTkEntry(settings_frame, placeholder_text="0")
        self.setting_camera.insert(0, str(config.CAMERA_INDEX))
        self.setting_camera.pack(fill="x", padx=20, pady=5)
        
        ctk.CTkButton(
            settings_frame,
            text="✓ Simpan Pengaturan",
            command=self.save_settings,
            fg_color=self.COLORS['accent'],
            height=45
        ).pack(pady=20, padx=20, fill="x")
    
    def load_users(self):
        """Load users into face recognition"""
        users = self.db.get_all_users()
        user_data = []
        
        for user in users:
            user_data.append({
                'id': user['id'],
                'face_encoding': self.db.get_face_encoding(user['id'])
            })
        
        self.face_recognition.load_encodings(user_data)
        
        for user in users:
            if user.get('finger_id'):
                self.manual_fingerprint.add_enrolled_id(user['finger_id'])
        
        self.update_stats()
    
    def update_stats(self):
        """Update statistics display"""
        users = self.db.get_all_users()
        attendance = self.db.get_today_attendance()
        
        self.total_users_label.configure(text=f"👥 Total Pengguna: {len(users)}")
        self.today_attendance_label.configure(text=f"✅ Hadir Hari Ini: {len(attendance)}")
    
    def capture_face_registration(self):
        """Capture face for registration"""
        self.log("Memulai capture wajah...")
        
        self.btn_capture_face.configure(state="disabled", text="⏳ Mendeteksi...")
        
        def capture_thread():
            success, encoding = self.face_recognition.capture_face()
            self.after(0, lambda: self._on_face_captured(success, encoding))
        
        thread = threading.Thread(target=capture_thread)
        thread.daemon = True
        thread.start()
    
    def _on_face_captured(self, success, encoding):
        """Handle face capture result"""
        self.btn_capture_face.configure(state="normal", text="📷 Capture Wajah")
        
        if success:
            self.registration_data['face_encoding'] = encoding
            self.reg_face_status.configure(text="✓ Wajah berhasil dicapture!", text_color=self.COLORS['accent'])
            self.log("Wajah berhasil dicapture!")
        else:
            self.reg_face_status.configure(text="✗ Gagal - Pastikan wajah terlihat di kamera", text_color=self.COLORS['error'])
            self.log("Gagal capture wajah")
    
    def capture_fingerprint_registration(self):
        """Capture fingerprint for registration via manual input"""
        finger_id = simpledialog.askstring(
            "Input ID Fingerprint", 
            "Masukkan ID Fingerprint Anda:\n(Contoh: 1234, NIK, atau kode unik lainnya)",
            parent=self
        )
        
        if finger_id and finger_id.strip():
            finger_id = finger_id.strip()
            self.registration_data['finger_id'] = finger_id
            self.manual_fingerprint.add_enrolled_id(finger_id)
            self.reg_finger_status.configure(text=f"✓ Fingerprint ID: {finger_id}", text_color=self.COLORS['accent'])
            self.log(f"Fingerprint ID didaftarkan: {finger_id}")
        else:
            self.reg_finger_status.configure(text="❌ ID Fingerprint tidak valid", text_color=self.COLORS['error'])
    
    def submit_registration(self):
        """Submit registration form"""
        name = self.reg_name.get()
        employee_id = self.reg_employee_id.get()
        department = self.reg_department.get()
        
        if not name or not employee_id:
            messagebox.showerror("Error", "Nama dan ID Karyawan harus diisi!")
            return
        
        if 'face_encoding' not in self.registration_data:
            messagebox.showerror("Error", "Wajah harus dicapture terlebih dahulu!")
            return
        
        existing = self.db.get_user_by_employee_id(employee_id)
        if existing:
            messagebox.showerror("Error", "ID Karyawan sudah terdaftar!")
            return
        
        user_id = self.db.add_user(
            name=name,
            employee_id=employee_id,
            department=department,
            face_encoding=self.registration_data.get('face_encoding'),
            finger_id=self.registration_data.get('finger_id')
        )
        
        if user_id:
            self.face_recognition.add_encoding(user_id, self.registration_data['face_encoding'])
            
            if self.registration_data.get('finger_id'):
                self.manual_fingerprint.add_enrolled_id(self.registration_data['finger_id'])
            
            messagebox.showinfo("Sukses", f"Pengguna {name} berhasil didaftarkan!")
            self.log(f"Pengguna baru terdaftar: {name} (ID: {employee_id})")
            
            self.reg_name.delete(0, "end")
            self.reg_employee_id.delete(0, "end")
            self.reg_department.delete(0, "end")
            self.registration_data = {}
            self.reg_face_status.configure(text="❌ Wajah belum dicapture", text_color=self.COLORS['error'])
            self.reg_finger_status.configure(text="❌ Fingerprint belum diinput", text_color=self.COLORS['error'])
            
            self.update_stats()
            self.show_dashboard()
    
    def delete_user(self, user_id):
        """Delete user"""
        if messagebox.askyesno("Konfirmasi", "Apakah Anda yakin ingin menghapus pengguna ini?"):
            if self.db.delete_user(user_id):
                messagebox.showinfo("Sukses", "Pengguna berhasil dihapus!")
                self.log("Pengguna dihapus")
                self.load_users()
                self.show_manage_users()
    
    def save_settings(self):
        """Save settings"""
        messagebox.showinfo("Sukses", "Pengaturan disimpan!")
        self.log("Pengaturan disimpan")
    
    def on_closing(self):
        """Handle window closing"""
        self.stop_camera_preview()
        
        self.db.close()
        self.fingerprint_sensor.disconnect()
        
        self.destroy()
        sys.exit()


def main():
    """Main entry point"""
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    
    app = BiometricAttendanceApp()
    app.mainloop()


if __name__ == "__main__":
    main()
