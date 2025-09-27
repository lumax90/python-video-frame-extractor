#!/usr/bin/env python3
"""
Python Video Frame Extractor & Image Converter
A GUI application for extracting frames from videos and converting image formats
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageTk
import os
import subprocess
import threading
from pathlib import Path
import cv2
import json
from tqdm import tqdm
import time
try:
    from pillow_heif import register_heif_opener
    register_heif_opener()
    HEIF_SUPPORT = True
except ImportError:
    HEIF_SUPPORT = False

class MediaProcessor:
    def __init__(self, root):
        self.root = root
        self.root.title("Video Frame Extractor & Image Converter")
        self.root.geometry("900x700")
        self.root.resizable(True, True)
        
        # Video extraction variables
        self.selected_videos = []
        self.video_output_directory = tk.StringVar()
        self.video_quality_option = tk.StringVar(value="high")
        self.frame_interval = tk.StringVar(value="1")
        self.fps_preset = tk.StringVar(value="30")
        self.custom_fps = tk.StringVar(value="30")
        self.is_extracting = False
        self.jpeg_max_fidelity = tk.BooleanVar(value=False)
        
        # Image conversion variables
        self.selected_images = []
        self.image_output_directory = tk.StringVar()
        self.image_quality_option = tk.StringVar(value="original")  # Default to lossless for critical details
        self.image_format_option = tk.StringVar(value="jpg")
        self.is_converting = False
        
        # Video quality presets
        self.video_quality_presets = {
            "high": {
                "scale": "1920:1080",
                "quality": "2",
                "format": "jpg",
                "description": "High Quality JPEG (1920x1080, Maximum Quality)"
            },
            "max": {
                "scale": "-1:-1",
                "quality": "2",
                "format": "jpg",
                "description": "Max Quality JPEG (Original Resolution, 2K/4K/8K Support)"
            },
            "original": {
                "scale": "-1:-1",
                "quality": "2",
                "format": "png",
                "pix_fmt": "rgb48be",
                "description": "Original Quality (No Scaling, PNG 16-bit)"
            }
        }
        
        # Image quality presets
        self.image_quality_presets = {
            "low": {"quality": 60, "description": "Low Quality (60% compression)"},
            "medium": {"quality": 80, "description": "Medium Quality (80% compression)"},
            "high": {"quality": 95, "description": "High Quality (95% compression)"},
            "original": {"quality": 100, "description": "Original Quality (No compression)", "lossless": True}
        }
        
        self.setup_ui()
        self.check_ffmpeg()
    
    def setup_ui(self):
        """Setup the user interface with tabbed interface"""
        # Configure root grid
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        
        # Create notebook for tabs
        self.notebook = ttk.Notebook(self.root)
        self.notebook.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=10, pady=10)
        
        # Create tabs
        self.video_tab = ttk.Frame(self.notebook)
        self.image_tab = ttk.Frame(self.notebook)
        
        self.notebook.add(self.video_tab, text="Video Frame Extraction")
        self.notebook.add(self.image_tab, text="Image Conversion")
        
        # Setup individual tabs
        self.setup_video_tab()
        self.setup_image_tab()
    
    def setup_video_tab(self):
        """Setup the video frame extraction tab"""
        # Main frame for video tab
        main_frame = ttk.Frame(self.video_tab, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.video_tab.columnconfigure(0, weight=1)
        self.video_tab.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Video Frame Extractor", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # Video selection section
        ttk.Label(main_frame, text="Select Videos:", font=('Arial', 12, 'bold')).grid(
            row=1, column=0, sticky=tk.W, pady=(0, 5))
        
        # Video listbox with scrollbar
        video_frame = ttk.Frame(main_frame)
        video_frame.grid(row=2, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        video_frame.columnconfigure(0, weight=1)
        video_frame.rowconfigure(0, weight=1)
        
        self.video_listbox = tk.Listbox(video_frame, height=6, selectmode=tk.EXTENDED)
        self.video_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        video_scrollbar = ttk.Scrollbar(video_frame, orient=tk.VERTICAL, command=self.video_listbox.yview)
        video_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.video_listbox.configure(yscrollcommand=video_scrollbar.set)
        
        # Video selection buttons
        video_btn_frame = ttk.Frame(main_frame)
        video_btn_frame.grid(row=3, column=0, columnspan=3, pady=(0, 15))
        
        ttk.Button(video_btn_frame, text="Add Videos", command=self.add_videos).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(video_btn_frame, text="Remove Selected", command=self.remove_videos).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(video_btn_frame, text="Clear All", command=self.clear_videos).pack(side=tk.LEFT)
        
        # Output directory section
        ttk.Label(main_frame, text="Output Directory:", font=('Arial', 12, 'bold')).grid(
            row=4, column=0, sticky=tk.W, pady=(0, 5))
        
        output_frame = ttk.Frame(main_frame)
        output_frame.grid(row=5, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        output_frame.columnconfigure(0, weight=1)
        
        self.video_output_entry = ttk.Entry(output_frame, textvariable=self.video_output_directory, state="readonly")
        self.video_output_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(output_frame, text="Browse", command=self.select_video_output_directory).grid(row=0, column=1)
        
        # Settings section
        settings_frame = ttk.LabelFrame(main_frame, text="Extraction Settings", padding="10")
        settings_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        settings_frame.columnconfigure(1, weight=1)
        
        # Quality options
        ttk.Label(settings_frame, text="Quality:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        quality_frame = ttk.Frame(settings_frame)
        quality_frame.grid(row=0, column=1, sticky=(tk.W, tk.E))
        
        for i, (key, preset) in enumerate(self.video_quality_presets.items()):
            ttk.Radiobutton(quality_frame, text=preset["description"], 
                           variable=self.video_quality_option, value=key).grid(
                row=i, column=0, sticky=tk.W, pady=2)
        
        # Extra JPEG fidelity option
        fidelity_check = ttk.Checkbutton(settings_frame, text="JPEG Maksimum Fidelity (q=1, 4:4:4)", variable=self.jpeg_max_fidelity)
        fidelity_check.grid(row=0, column=2, sticky=tk.W, padx=(20,0))
        
        # FPS preset selection
        ttk.Label(settings_frame, text="FPS Preset:").grid(
            row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        
        fps_frame = ttk.Frame(settings_frame)
        fps_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 0))
        
        ttk.Radiobutton(fps_frame, text="24 FPS", variable=self.fps_preset, value="24", 
                       command=self.update_frame_interval).grid(row=0, column=0, sticky=tk.W, padx=(0, 15))
        ttk.Radiobutton(fps_frame, text="30 FPS", variable=self.fps_preset, value="30", 
                       command=self.update_frame_interval).grid(row=0, column=1, sticky=tk.W, padx=(0, 15))
        ttk.Radiobutton(fps_frame, text="60 FPS", variable=self.fps_preset, value="60", 
                       command=self.update_frame_interval).grid(row=0, column=2, sticky=tk.W, padx=(0, 15))
        ttk.Radiobutton(fps_frame, text="Custom", variable=self.fps_preset, value="custom", 
                       command=self.update_frame_interval).grid(row=0, column=3, sticky=tk.W)
        
        # Custom FPS input (initially hidden)
        self.custom_fps_frame = ttk.Frame(settings_frame)
        self.custom_fps_frame.grid(row=2, column=1, sticky=tk.W, pady=(5, 0))
        
        ttk.Label(self.custom_fps_frame, text="Custom FPS:").pack(side=tk.LEFT)
        self.custom_fps_entry = ttk.Entry(self.custom_fps_frame, textvariable=self.custom_fps, width=8)
        self.custom_fps_entry.pack(side=tk.LEFT, padx=(5, 0))
        self.custom_fps_entry.bind('<KeyRelease>', self.on_custom_fps_change)
        
        # Initially hide custom FPS input
        self.custom_fps_frame.grid_remove()
        
        # Frame interval
        ttk.Label(settings_frame, text="Extract every Nth frame:").grid(
            row=3, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        
        interval_frame = ttk.Frame(settings_frame)
        interval_frame.grid(row=3, column=1, sticky=tk.W, pady=(10, 0))
        
        self.frame_interval_entry = ttk.Entry(interval_frame, textvariable=self.frame_interval, width=10, state="readonly")
        self.frame_interval_entry.pack(side=tk.LEFT)
        ttk.Label(interval_frame, text="(Auto-calculated based on FPS preset)").pack(side=tk.LEFT, padx=(10, 0))
        
        # Initialize frame interval based on default FPS
        self.update_frame_interval()
        
        # Progress section
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding="10")
        progress_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        progress_frame.columnconfigure(0, weight=1)
        
        self.video_progress_var = tk.DoubleVar()
        self.video_progress_bar = ttk.Progressbar(progress_frame, variable=self.video_progress_var, maximum=100)
        self.video_progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.video_status_label = ttk.Label(progress_frame, text="Ready to extract frames")
        self.video_status_label.grid(row=1, column=0, sticky=tk.W)
        
        # Control buttons
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=8, column=0, columnspan=3, pady=(0, 10))
        
        self.extract_btn = ttk.Button(control_frame, text="Extract Frames", 
                                     command=self.start_extraction, style="Accent.TButton")
        self.extract_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_btn = ttk.Button(control_frame, text="Stop", command=self.stop_extraction, state="disabled")
        self.stop_btn.pack(side=tk.LEFT)
        
        # Configure main frame grid weights
        main_frame.rowconfigure(2, weight=1)
    
    def setup_image_tab(self):
        """Setup the image conversion tab"""
        # Main frame for image tab
        main_frame = ttk.Frame(self.image_tab, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.image_tab.columnconfigure(0, weight=1)
        self.image_tab.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        # Title
        title_label = ttk.Label(main_frame, text="Image Format Converter", 
                               font=('Arial', 16, 'bold'))
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # HEIC support warning
        if not HEIF_SUPPORT:
            warning_frame = ttk.Frame(main_frame)
            warning_frame.grid(row=1, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
            ttk.Label(warning_frame, text="⚠️ HEIC support not available. Install pillow-heif for HEIC conversion.", 
                     foreground="orange").pack()
        
        # Image selection section
        ttk.Label(main_frame, text="Select Images:", font=('Arial', 12, 'bold')).grid(
            row=2, column=0, sticky=tk.W, pady=(0, 5))
        
        # Image listbox with scrollbar
        image_frame = ttk.Frame(main_frame)
        image_frame.grid(row=3, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        image_frame.columnconfigure(0, weight=1)
        image_frame.rowconfigure(0, weight=1)
        
        self.image_listbox = tk.Listbox(image_frame, height=6, selectmode=tk.EXTENDED)
        self.image_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        image_scrollbar = ttk.Scrollbar(image_frame, orient=tk.VERTICAL, command=self.image_listbox.yview)
        image_scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.image_listbox.configure(yscrollcommand=image_scrollbar.set)
        
        # Image selection buttons
        image_btn_frame = ttk.Frame(main_frame)
        image_btn_frame.grid(row=4, column=0, columnspan=3, pady=(0, 15))
        
        ttk.Button(image_btn_frame, text="Add Images", command=self.add_images).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(image_btn_frame, text="Remove Selected", command=self.remove_images).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(image_btn_frame, text="Clear All", command=self.clear_images).pack(side=tk.LEFT)
        
        # Output directory section
        ttk.Label(main_frame, text="Output Directory:", font=('Arial', 12, 'bold')).grid(
            row=5, column=0, sticky=tk.W, pady=(0, 5))
        
        output_frame = ttk.Frame(main_frame)
        output_frame.grid(row=6, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        output_frame.columnconfigure(0, weight=1)
        
        self.image_output_entry = ttk.Entry(output_frame, textvariable=self.image_output_directory, state="readonly")
        self.image_output_entry.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=(0, 10))
        
        ttk.Button(output_frame, text="Browse", command=self.select_image_output_directory).grid(row=0, column=1)
        
        # Conversion settings section
        settings_frame = ttk.LabelFrame(main_frame, text="Conversion Settings", padding="10")
        settings_frame.grid(row=7, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        settings_frame.columnconfigure(1, weight=1)
        
        # Output format options
        ttk.Label(settings_frame, text="Output Format:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        
        format_frame = ttk.Frame(settings_frame)
        format_frame.grid(row=0, column=1, sticky=tk.W)
        
        ttk.Radiobutton(format_frame, text="JPEG", variable=self.image_format_option, value="jpg").pack(side=tk.LEFT, padx=(0, 20))
        ttk.Radiobutton(format_frame, text="PNG", variable=self.image_format_option, value="png").pack(side=tk.LEFT)
        
        # Quality options
        ttk.Label(settings_frame, text="Quality:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        
        quality_frame = ttk.Frame(settings_frame)
        quality_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 0))
        
        for i, (key, preset) in enumerate(self.image_quality_presets.items()):
            ttk.Radiobutton(quality_frame, text=preset["description"], 
                           variable=self.image_quality_option, value=key).grid(
                row=i, column=0, sticky=tk.W, pady=2)
        
        # Quality preservation note
        quality_note = ttk.Label(quality_frame, text="💡 Use 'Original Quality' for maximum detail preservation", 
                               font=("Arial", 9), foreground="#666666")
        quality_note.grid(row=len(self.image_quality_presets), column=0, sticky=tk.W, pady=(10, 0))
        
        # Progress section
        progress_frame = ttk.LabelFrame(main_frame, text="Progress", padding="10")
        progress_frame.grid(row=8, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 15))
        progress_frame.columnconfigure(0, weight=1)
        
        self.image_progress_var = tk.DoubleVar()
        self.image_progress_bar = ttk.Progressbar(progress_frame, variable=self.image_progress_var, maximum=100)
        self.image_progress_bar.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        
        self.image_status_label = ttk.Label(progress_frame, text="Ready to convert images")
        self.image_status_label.grid(row=1, column=0, sticky=tk.W)
        
        # Control buttons
        control_frame = ttk.Frame(main_frame)
        control_frame.grid(row=9, column=0, columnspan=3, pady=(0, 10))
        
        self.convert_btn = ttk.Button(control_frame, text="Convert Images", 
                                     command=self.start_conversion, style="Accent.TButton")
        self.convert_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.stop_convert_btn = ttk.Button(control_frame, text="Stop", command=self.stop_conversion, state="disabled")
        self.stop_convert_btn.pack(side=tk.LEFT, padx=(0, 10))
        
        self.preview_btn = ttk.Button(control_frame, text="Preview Selected", command=self.preview_image)
        self.preview_btn.pack(side=tk.LEFT)
        
        # Configure main frame grid weights
        main_frame.rowconfigure(3, weight=1)

    def update_frame_interval(self):
        """Update frame interval based on selected FPS preset"""
        fps_preset = self.fps_preset.get()
        
        if fps_preset == "custom":
            # Show custom FPS input
            self.custom_fps_frame.grid()
            try:
                custom_fps = float(self.custom_fps.get())
                self.frame_interval.set(f"Auto (Target: {custom_fps}fps)")
            except ValueError:
                self.frame_interval.set("Auto (Target: 30fps)")
        else:
            # Hide custom FPS input
            self.custom_fps_frame.grid_remove()
            
            # Show target FPS for preset
            target_fps = int(fps_preset)
            self.frame_interval.set(f"Auto (Target: {target_fps}fps)")
    
    def on_custom_fps_change(self, event=None):
        """Handle custom FPS input changes"""
        if self.fps_preset.get() == "custom":
            self.update_frame_interval()

    def check_ffmpeg(self):
        """Check if ffmpeg is installed"""
        try:
            subprocess.run(["ffmpeg", "-version"], capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            messagebox.showerror(
                "FFmpeg Not Found",
                "FFmpeg is required but not found on your system.\n\n"
                "Please install FFmpeg:\n"
                "• macOS: brew install ffmpeg\n"
                "• Windows: Download from https://ffmpeg.org/download.html\n"
                "• Linux: sudo apt-get install ffmpeg"
            )
    
    def get_video_metadata(self, video_path):
        """Extract video metadata using OpenCV"""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                return None
            
            # Get video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            # Calculate duration
            duration_seconds = frame_count / fps if fps > 0 else 0
            duration_minutes = int(duration_seconds // 60)
            duration_secs = int(duration_seconds % 60)
            
            cap.release()
            
            return {
                'fps': round(fps, 2) if fps > 0 else 'Unknown',
                'resolution': f"{width}x{height}",
                'duration': f"{duration_minutes:02d}:{duration_secs:02d}"
            }
        except Exception as e:
            return None
    
    def get_folder_size(self, folder_path):
        """Calculate total size of all files in a folder"""
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(folder_path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    if os.path.exists(filepath):
                        total_size += os.path.getsize(filepath)
            return total_size
        except Exception:
            return 0
    
    def format_file_size(self, size_bytes):
        """Format file size in human readable format"""
        if size_bytes == 0:
            return "0 B"
        size_names = ["B", "KB", "MB", "GB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"
    
    def add_videos(self):
        """Add video files to the list with metadata display"""
        filetypes = [
            ("Video files", "*.mp4 *.avi *.mov *.mkv *.wmv *.flv *.webm *.m4v"),
            ("All files", "*.*")
        ]
        
        files = filedialog.askopenfilenames(
            title="Select Video Files",
            filetypes=filetypes
        )
        
        for file in files:
            if file not in self.selected_videos:
                self.selected_videos.append(file)
                
                # Get video metadata
                metadata = self.get_video_metadata(file)
                filename = os.path.basename(file)
                
                if metadata:
                    # Format: filename (30fps, 1920x1080, 02:45)
                    display_text = f"{filename} ({metadata['fps']}fps, {metadata['resolution']}, {metadata['duration']})"
                else:
                    # Fallback if metadata detection fails
                    display_text = f"{filename} (metadata unavailable)"
                
                self.video_listbox.insert(tk.END, display_text)
    
    def remove_videos(self):
        """Remove selected videos from the list"""
        selected_indices = self.video_listbox.curselection()
        for index in reversed(selected_indices):
            self.video_listbox.delete(index)
            del self.selected_videos[index]
    
    def clear_videos(self):
        """Clear all videos from the list"""
        self.video_listbox.delete(0, tk.END)
        self.selected_videos.clear()
    
    def add_images(self):
        """Add image files to the list"""
        filetypes = [
            ("Image files", "*.jpg *.jpeg *.png *.bmp *.tiff *.webp *.heic *.heif"),
            ("HEIC files", "*.heic *.heif"),
            ("JPEG files", "*.jpg *.jpeg"),
            ("PNG files", "*.png"),
            ("All files", "*.*")
        ]
        
        files = filedialog.askopenfilenames(
            title="Select Image Files",
            filetypes=filetypes
        )
        
        for file in files:
            if file not in self.selected_images:
                self.selected_images.append(file)
                self.image_listbox.insert(tk.END, os.path.basename(file))
    
    def remove_images(self):
        """Remove selected images from the list"""
        selected_indices = self.image_listbox.curselection()
        for index in reversed(selected_indices):
            self.image_listbox.delete(index)
            del self.selected_images[index]
    
    def clear_images(self):
        """Clear all selected images"""
        self.image_listbox.delete(0, tk.END)
        self.selected_images.clear()
    
    def select_video_output_directory(self):
        """Select output directory for extracted frames"""
        directory = filedialog.askdirectory(title="Select Output Directory for Video Frames")
        if directory:
            self.video_output_directory.set(directory)
    
    def select_image_output_directory(self):
        """Select output directory for converted images"""
        directory = filedialog.askdirectory(title="Select Output Directory for Converted Images")
        if directory:
            self.image_output_directory.set(directory)
    
    def validate_video_inputs(self):
        """Validate user inputs before extraction"""
        if not self.selected_videos:
            messagebox.showerror("Error", "Please select at least one video file.")
            return False
        
        if not self.video_output_directory.get():
            messagebox.showerror("Error", "Please select an output directory.")
            return False
        
        # Validate FPS preset selection
        fps_preset = self.fps_preset.get()
        if fps_preset == "custom":
            try:
                custom_fps = float(self.custom_fps.get())
                if custom_fps <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Error", "Custom FPS must be a positive number.")
                return False
        
        return True
    
    def validate_image_inputs(self):
        """Validate user inputs before image conversion"""
        if not self.selected_images:
            messagebox.showerror("Error", "Please select at least one image file.")
            return False
        
        if not self.image_output_directory.get():
            messagebox.showerror("Error", "Please select an output directory.")
            return False
        
        return True
    
    def start_extraction(self):
        """Start the frame extraction process"""
        if not self.validate_video_inputs():
            return
        
        self.is_extracting = True
        self.extract_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        
        # Start extraction in a separate thread
        self.extraction_thread = threading.Thread(target=self.extract_frames)
        self.extraction_thread.daemon = True
        self.extraction_thread.start()
    
    def stop_extraction(self):
        """Stop the frame extraction process"""
        self.is_extracting = False
        
        # Terminate any running ffmpeg processes
        if hasattr(self, 'current_process') and self.current_process:
            try:
                self.current_process.terminate()
                self.current_process.wait(timeout=5)
            except Exception:
                try:
                    self.current_process.kill()
                except Exception:
                    pass
            finally:
                self.current_process = None
        
        self.extract_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self.video_status_label.config(text="Extraction stopped by user")
    
    def start_conversion(self):
        """Start the image conversion process"""
        if not self.validate_image_inputs():
            return
        
        self.is_converting = True
        self.convert_btn.config(state="disabled")
        self.stop_convert_btn.config(state="normal")
        
        # Start conversion in a separate thread
        self.conversion_thread = threading.Thread(target=self.convert_images)
        self.conversion_thread.daemon = True
        self.conversion_thread.start()
    
    def stop_conversion(self):
        """Stop the image conversion process"""
        self.is_converting = False
        self.convert_btn.config(state="normal")
        self.stop_convert_btn.config(state="disabled")
        self.image_status_label.config(text="Conversion stopped by user")
    
    def convert_images(self):
        """Convert images to specified format and quality"""
        try:
            total_images = len(self.selected_images)
            quality_preset = self.image_quality_presets[self.image_quality_option.get()]
            output_format = self.image_format_option.get()
            
            for image_index, image_path in enumerate(self.selected_images):
                if not self.is_converting:
                    break
                
                image_name = Path(image_path).stem
                
                # Update status
                self.root.after(0, lambda: self.image_status_label.config(
                    text=f"Converting image {image_index + 1}/{total_images}: {image_name}"))
                
                try:
                    # Open and convert image
                    with Image.open(image_path) as img:
                        # Convert to RGB if saving as JPEG
                        if output_format.lower() == 'jpg' and img.mode in ('RGBA', 'LA', 'P'):
                            img = img.convert('RGB')
                        
                        # Generate output filename
                        output_filename = f"{image_name}.{output_format}"
                        output_path = os.path.join(self.image_output_directory.get(), output_filename)
                        
                        # Save with quality settings - preserve maximum quality for critical details
                        if quality_preset.get('lossless', False):
                            # Force PNG for truly lossless conversion
                            output_filename = f"{image_name}.png"
                            output_path = os.path.join(self.image_output_directory.get(), output_filename)
                            img.save(output_path, format='PNG', compress_level=0)  # No compression
                        elif output_format.lower() == 'jpg':
                            # Use highest quality JPEG settings
                            img.save(output_path, format='JPEG', quality=quality_preset['quality'], 
                                   optimize=False, subsampling=0)  # Disable subsampling for max quality
                        else:
                            img.save(output_path, format='PNG', compress_level=1)  # Minimal compression
                
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Conversion Error", f"Error converting {image_name}:\n{str(e)}"))
                
                # Update progress
                progress = ((image_index + 1) / total_images) * 100
                self.root.after(0, lambda p=progress: self.image_progress_var.set(p))
            
            if self.is_converting:
                self.root.after(0, lambda: self.image_status_label.config(
                    text=f"Conversion completed! Images saved to {self.image_output_directory.get()}"))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Success", f"Image conversion completed!\nImages saved to:\n{self.image_output_directory.get()}"))
        
        except Exception as e:
            error_msg = str(e)  # Capture the error message immediately
            self.root.after(0, lambda: messagebox.showerror("Error", f"Conversion failed:\n{error_msg}"))
        
        finally:
             self.is_converting = False
             self.root.after(0, lambda: self.convert_btn.config(state="normal"))
             self.root.after(0, lambda: self.stop_convert_btn.config(state="disabled"))
    
    def preview_image(self):
        """Preview selected image with conversion settings"""
        selected_indices = self.image_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("Warning", "Please select an image to preview.")
            return
        
        image_index = selected_indices[0]
        image_path = self.selected_images[image_index]
        
        try:
            # Create preview window
            preview_window = tk.Toplevel(self.root)
            preview_window.title(f"Preview: {os.path.basename(image_path)}")
            preview_window.geometry("800x600")
            
            # Create main frame with scrollbars
            main_frame = ttk.Frame(preview_window)
            main_frame.pack(fill="both", expand=True, padx=10, pady=10)
            
            # Title
            title_label = ttk.Label(main_frame, text=f"Preview: {os.path.basename(image_path)}", font=("Arial", 12, "bold"))
            title_label.pack(pady=(0, 10))
            
            # Create canvas for images
            canvas_frame = ttk.Frame(main_frame)
            canvas_frame.pack(fill="both", expand=True)
            
            # Load and process original image
            with Image.open(image_path) as original_img:
                # Create preview of converted image
                converted_img = original_img.copy()
                quality_preset = self.image_quality_presets[self.image_quality_option.get()]
                output_format = self.image_format_option.get()
                
                # Convert to RGB if saving as JPEG
                if output_format.lower() == 'jpg' and converted_img.mode in ('RGBA', 'LA', 'P'):
                    converted_img = converted_img.convert('RGB')
                
                # Simulate compression for preview
                if output_format.lower() == 'jpg':
                    import io
                    buffer = io.BytesIO()
                    converted_img.save(buffer, format='JPEG', quality=quality_preset['quality'], optimize=True)
                    buffer.seek(0)
                    converted_img = Image.open(buffer)
                
                # Resize images for display (max 350px width/height)
                max_size = 350
                
                def resize_for_display(img):
                    img_copy = img.copy()
                    img_copy.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                    return img_copy
                
                original_display = resize_for_display(original_img)
                converted_display = resize_for_display(converted_img)
                
                # Convert to PhotoImage
                original_photo = ImageTk.PhotoImage(original_display)
                converted_photo = ImageTk.PhotoImage(converted_display)
                
                # Create side-by-side layout
                images_frame = ttk.Frame(canvas_frame)
                images_frame.pack(expand=True)
                
                # Original image
                original_frame = ttk.LabelFrame(images_frame, text="Original", padding=10)
                original_frame.pack(side="left", padx=(0, 10), pady=10)
                
                original_label = ttk.Label(original_frame, image=original_photo)
                original_label.pack()
                
                original_info = ttk.Label(original_frame, 
                    text=f"Size: {original_img.size[0]}x{original_img.size[1]}\nMode: {original_img.mode}\nFormat: {original_img.format or 'Unknown'}")
                original_info.pack(pady=(5, 0))
                
                # Converted image
                converted_frame = ttk.LabelFrame(images_frame, text=f"Converted ({output_format.upper()})", padding=10)
                converted_frame.pack(side="left", padx=(10, 0), pady=10)
                
                converted_label = ttk.Label(converted_frame, image=converted_photo)
                converted_label.pack()
                
                converted_info = ttk.Label(converted_frame, 
                    text=f"Size: {converted_img.size[0]}x{converted_img.size[1]}\nMode: {converted_img.mode}\nQuality: {quality_preset['description']}")
                converted_info.pack(pady=(5, 0))
                
                # Keep references to prevent garbage collection
                preview_window.original_photo = original_photo
                preview_window.converted_photo = converted_photo
                
                # Close button
                close_btn = ttk.Button(main_frame, text="Close", command=preview_window.destroy)
                close_btn.pack(pady=(10, 0))
        
        except Exception as e:
            messagebox.showerror("Preview Error", f"Error creating preview:\n{str(e)}")
    
    def extract_frames(self):
        """Extract frames from videos using ffmpeg"""
        try:
            total_videos = len(self.selected_videos)
            quality_preset = self.video_quality_presets[self.video_quality_option.get()]
            
            # Get desired extraction FPS
            fps_preset = self.fps_preset.get()
            if fps_preset == "custom":
                try:
                    desired_fps = float(self.custom_fps.get())
                except ValueError:
                    desired_fps = 30  # Default fallback
            else:
                desired_fps = int(fps_preset)
            
            for video_index, video_path in enumerate(self.selected_videos):
                if not self.is_extracting:
                    break
                
                video_name = Path(video_path).stem
                quality_name = self.video_quality_option.get()
                file_format = quality_preset["format"].upper()
                output_folder = os.path.join(self.video_output_directory.get(), f"{video_name}_frames_{quality_name}_{file_format}")
                os.makedirs(output_folder, exist_ok=True)
                
                # Get video metadata to determine actual FPS
                metadata = self.get_video_metadata(video_path)
                video_fps = metadata.get('fps', 30)  # Default to 30 if unable to detect
                
                # Calculate interval based on video FPS vs desired extraction FPS
                if desired_fps >= video_fps:
                    # Extract every frame if desired FPS is higher than or equal to video FPS
                    interval = 1
                else:
                    # Calculate interval to match desired FPS
                    interval = max(1, int(video_fps / desired_fps))
                
                # Update status
                self.root.after(0, lambda: self.video_status_label.config(
                    text=f"Processing video {video_index + 1}/{total_videos}: {video_name} (Video: {video_fps}fps, Extracting: {desired_fps}fps, Interval: {interval})"))
                
                # Build ffmpeg command
                vf_filters = [f"select=not(mod(n\\,{interval}))"]
                if quality_preset["scale"] != "-1:-1":
                    vf_filters.append(f"scale={quality_preset['scale']}")
                
                cmd = [
                    "ffmpeg",
                    "-i", video_path,
                    "-vf", ",".join(vf_filters),
                    "-vsync", "vfr"
                ]
                
                if quality_preset["format"] == "jpg":
                    if self.jpeg_max_fidelity.get():
                        # Force maximum JPEG quality with 4:4:4 full range
                        cmd.extend(["-q:v", "1", "-pix_fmt", "yuvj444p"]) 
                    else:
                        cmd.extend(["-q:v", quality_preset["quality"]])
                else:
                    # Apply pixel format if provided by preset (works for PNG)
                    if "pix_fmt" in quality_preset:
                        cmd.extend(["-pix_fmt", quality_preset["pix_fmt"]])
                
                # Output pattern
                output_pattern = os.path.join(output_folder, f"frame_%06d.{quality_preset['format']}")
                cmd.append(output_pattern)
                
                # Run ffmpeg
                try:
                    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    self.current_process = process  # Store reference for stopping
                    
                    # Monitor progress during extraction
                    while process.poll() is None:
                        if not self.is_extracting:
                            process.terminate()
                            break
                        
                        # Update progress with frame count and folder size
                        if os.path.exists(output_folder):
                            try:
                                # Count only valid image files with correct extension
                                files = os.listdir(output_folder)
                                frame_count = len([f for f in files 
                                                 if f.lower().endswith(f'.{quality_preset["format"].lower()}') 
                                                 and f.startswith('frame_') 
                                                 and os.path.isfile(os.path.join(output_folder, f))])
                                folder_size = self.get_folder_size(output_folder)
                                size_str = self.format_file_size(folder_size)
                                
                                self.root.after(0, lambda fc=frame_count, sz=size_str: self.video_status_label.config(
                                    text=f"Processing {video_name}: {fc} frames extracted, {sz}"))
                            except Exception:
                                pass  # Continue if folder access fails temporarily
                        
                        time.sleep(0.5)  # Check every 0.5 seconds
                    
                    # Wait for process to complete and get return code
                    stdout, stderr = process.communicate()
                    
                    if process.returncode == 0:
                        # Final count and size after completion
                        try:
                            files = os.listdir(output_folder)
                            frame_count = len([f for f in files 
                                             if f.lower().endswith(f'.{quality_preset["format"].lower()}') 
                                             and f.startswith('frame_') 
                                             and os.path.isfile(os.path.join(output_folder, f))])
                            folder_size = self.get_folder_size(output_folder)
                            size_str = self.format_file_size(folder_size)
                            
                            self.root.after(0, lambda fc=frame_count, sz=size_str: self.video_status_label.config(
                                text=f"Completed {video_name}: {fc} frames extracted, {sz}"))
                        except Exception:
                            self.root.after(0, lambda: self.video_status_label.config(
                                text=f"Completed {video_name}"))
                    else:
                        self.root.after(0, lambda err=stderr: messagebox.showerror(
                            "Extraction Error", f"Error processing {video_name}:\n{err}"))
                
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror(
                        "Error", f"Failed to process {video_name}:\n{str(e)}"))
                
                # Update progress
                progress = ((video_index + 1) / total_videos) * 100
                self.root.after(0, lambda p=progress: self.video_progress_var.set(p))
            
            # Show completion message if any frames were extracted
            total_frames_extracted = 0
            for video_path in self.selected_videos:
                video_name = Path(video_path).stem
                quality_name = self.video_quality_option.get()
                quality_preset = self.video_quality_presets[quality_name]
                file_format = quality_preset["format"].upper()
                output_folder = os.path.join(self.video_output_directory.get(), f"{video_name}_frames_{quality_name}_{file_format}")
                if os.path.exists(output_folder):
                    files = os.listdir(output_folder)
                    frame_count = len([f for f in files 
                                     if f.lower().endswith(f'.{quality_preset["format"].lower()}') 
                                     and f.startswith('frame_') 
                                     and os.path.isfile(os.path.join(output_folder, f))])
                    total_frames_extracted += frame_count
            
            if total_frames_extracted > 0:
                self.root.after(0, lambda: self.video_status_label.config(
                    text=f"Extraction completed! {total_frames_extracted} frames saved to {self.video_output_directory.get()}"))
                self.root.after(0, lambda: messagebox.showinfo(
                    "Success", f"Frame extraction completed!\n{total_frames_extracted} frames saved to:\n{self.video_output_directory.get()}"))
            else:
                self.root.after(0, lambda: self.video_status_label.config(
                    text="Extraction finished - no frames were extracted"))
        
        except Exception as e:
            error_msg = str(e)  # Capture the error message immediately
            self.root.after(0, lambda: messagebox.showerror("Error", f"Extraction failed:\n{error_msg}"))
        
        finally:
            self.is_extracting = False
            self.root.after(0, lambda: self.extract_btn.config(state="normal"))
            self.root.after(0, lambda: self.stop_btn.config(state="disabled"))

def main():
    """Main function to run the application"""
    root = tk.Tk()
    app = MediaProcessor(root)
    root.mainloop()

if __name__ == "__main__":
    main()