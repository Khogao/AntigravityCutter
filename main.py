import sys
import os
import subprocess
import re
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QLabel, QFileDialog, QTextEdit, QProgressBar, 
                             QGroupBox, QLineEdit, QListWidget, QListWidgetItem, QTimeEdit)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTime

class CutterWorker(QThread):
    progress = pyqtSignal(int)
    log = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, input_file, segments, output_dir, ffmpeg_path):
        super().__init__()
        self.input_file = input_file
        self.segments = segments # List of (start_str, end_str, label)
        self.output_dir = output_dir
        self.ffmpeg_path = ffmpeg_path

    def run(self):
        self.log.emit(f"🚀 Starting Lossless Cut for: {os.path.basename(self.input_file)}")
        total = len(self.segments)
        
        base_name = os.path.splitext(os.path.basename(self.input_file))[0]
        ext = os.path.splitext(self.input_file)[1]

        for i, (start, end, label) in enumerate(self.segments):
            seg_name = label if label else f"segment_{i+1:03d}"
            out_file = os.path.join(self.output_dir, f"{base_name}-{seg_name}{ext}")
            
            self.log.emit(f"✂️ Cutting Segment {i+1}/{total}: {start} -> {end}")
            
            # cmd = ffmpeg -i input -ss start -to end -c copy output
            # Note: -ss before -i is faster aka input seeking, but less accurate for copy. 
            # For exact copy cutting, better output seeking or re-encoding. 
            # "LosslessCut" implies -c copy. We'll use output seeking (-ss after -i) for accuracy relative to start?
            # Actually, standard efficient copy is: -ss before -i (keyframe) then decode? No, copy means NO decode.
            # Best practice for copy: -ss before -i. But it snaps to Keyframe.
            # Only exact if re-encode. User wants "Lossless", so we accept Keyframe snap.
            
            cmd = [
                self.ffmpeg_path, "-y",
                "-i", self.input_file,
                "-ss", start,
                "-to", end,
                "-c", "copy",
                "-map", "0",
                out_file
            ]
            
            try:
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, check=True, text=True)
                self.log.emit(f"✅ Created: {os.path.basename(out_file)}")
            except subprocess.CalledProcessError as e:
                self.log.emit(f"❌ Error cutting segment {i+1}: {e.stderr}")
            except Exception as e:
                 self.log.emit(f"❌ Unexpected Error: {e}")

            progress_pct = int(((i + 1) / total) * 100)
            self.progress.emit(progress_pct)

        self.log.emit("🎉 All tasks finished.")
        self.finished.emit()

class ACMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AntigravityCutter (Lossless)")
        self.setGeometry(100, 100, 900, 600)
        
        # Styles
        self.setStyleSheet("""
            QMainWindow { background-color: #1e1e1e; color: #ffffff; }
            QWidget { font-family: 'Segoe UI', sans-serif; font-size: 14px; }
            QGroupBox { border: 1px solid #333; margin-top: 10px; font-weight: bold; color: #aaa; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }
            QPushButton { background-color: #0d6efd; color: white; border: none; padding: 8px 16px; border-radius: 4px; }
            QPushButton:hover { background-color: #0b5ed7; }
            QPushButton:disabled { background-color: #444; color: #888; }
            QLineEdit, QTextEdit, QListWidget, QTimeEdit { background-color: #2d2d2d; color: #fff; border: 1px solid #444; border-radius: 4px; padding: 4px; }
            QProgressBar { border: 1px solid #444; border-radius: 4px; text-align: center; color: white; }
            QProgressBar::chunk { background-color: #198754; }
            QLabel { color: #ccc; }
        """)

        # Main Layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Left Panel (Controls)
        left_panel = QVBoxLayout()
        main_layout.addLayout(left_panel, 1)

        # 1. Input Section
        grp_input = QGroupBox("Input Source")
        l_input = QVBoxLayout()
        
        self.lbl_file = QLabel("No file selected")
        self.lbl_file.setWordWrap(True)
        btn_browse = QPushButton("📂 Open Media File")
        btn_browse.clicked.connect(self.browse_file)
        
        l_input.addWidget(btn_browse)
        l_input.addWidget(self.lbl_file)
        grp_input.setLayout(l_input)
        left_panel.addWidget(grp_input)

        # 2. Segments Section
        grp_seg = QGroupBox("Cut Segments")
        l_seg = QVBoxLayout()
        
        # Time Inputs
        row_time = QHBoxLayout()
        self.time_start = QLineEdit()
        self.time_start.setPlaceholderText("00:00:00.000")
        self.time_end = QLineEdit()
        self.time_end.setPlaceholderText("00:00:00.000")
        
        row_time.addWidget(QLabel("Start:"))
        row_time.addWidget(self.time_start)
        row_time.addWidget(QLabel("End:"))
        row_time.addWidget(self.time_end)
        
        # Label Input
        row_label = QHBoxLayout()
        self.txt_label = QLineEdit()
        self.txt_label.setPlaceholderText("Label (Optional)")
        btn_add = QPushButton("➕ Add Segment")
        btn_add.clicked.connect(self.add_segment)
        
        row_label.addWidget(QLabel("Label:"))
        row_label.addWidget(self.txt_label)
        row_label.addWidget(btn_add)
        
        l_seg.addLayout(row_time)
        l_seg.addLayout(row_label)
        
        # List
        self.list_segments = QListWidget()
        l_seg.addWidget(self.list_segments)
        
        btn_clear = QPushButton("Clear List")
        btn_clear.clicked.connect(self.list_segments.clear)
        l_seg.addWidget(btn_clear)
        
        grp_seg.setLayout(l_seg)
        left_panel.addWidget(grp_seg)

        # 3. Action Section
        self.btn_run = QPushButton("✂️ EXPORT CUTS")
        self.btn_run.setStyleSheet("background-color: #198754; font-size: 16px; font-weight: bold; padding: 12px;")
        self.btn_run.clicked.connect(self.start_processing)
        left_panel.addWidget(self.btn_run)

        # Right Panel (Logs)
        right_panel = QVBoxLayout()
        main_layout.addLayout(right_panel, 1) # Equal width

        grp_log = QGroupBox("Process Log")
        l_log = QVBoxLayout()
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        l_log.addWidget(self.txt_log)
        
        self.progress_bar = QProgressBar()
        l_log.addWidget(self.progress_bar)
        
        grp_log.setLayout(l_log)
        right_panel.addWidget(grp_log)

        # Internal Data
        self.current_file = None
        self.ffmpeg_path = self.find_ffmpeg()

        self.log("✅ Ready. Please load a file.")
        if not os.path.exists(self.ffmpeg_path):
             self.log(f"⚠️ FFmpeg not found at: {self.ffmpeg_path}")
             self.log("Please ensure bin/ffmpeg.exe exists.")
             self.btn_run.setEnabled(False)

    def find_ffmpeg(self):
        # Look in ./bin
        base_dir = os.path.dirname(os.path.abspath(__file__))
        path = os.path.join(base_dir, "bin", "ffmpeg.exe")
        return path

    def log(self, message):
        self.txt_log.append(message)
        # Auto scroll
        sb = self.txt_log.verticalScrollBar()
        sb.setValue(sb.maximum())

    def browse_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, "Open Media", "", "Media Files (*.mp4 *.mkv *.mp3 *.flac *.wav *.avi);;All Files (*)")
        if fname:
            self.current_file = fname
            self.lbl_file.setText(os.path.basename(fname))
            self.log(f"Loaded: {fname}")
            # Optional: Get Duration via ffmpeg/ffprobe if desired (omitted for speed)

    def add_segment(self):
        start = self.time_start.text().strip()
        end = self.time_end.text().strip()
        label = self.txt_label.text().strip()
        
        if not start or not end:
            self.log("⚠️ Start and End times are required.")
            return
            
        # Basic validation regex for HH:MM:SS or SS.ms
        # We rely on user inputting valid ffmpeg time format
        item_text = f"{start} -> {end}"
        if label:
            item_text += f" ({label})"
        
        item = QListWidgetItem(item_text)
        item.setData(Qt.ItemDataRole.UserRole, (start, end, label))
        self.list_segments.addItem(item)
        
        # Clear inputs
        self.txt_label.clear()
        # Keep End as next Start? Optional convenience
        self.time_start.setText(end)
        self.time_end.clear()

    def start_processing(self):
        if not self.current_file:
            self.log("❌ No input file loaded.")
            return
        
        count = self.list_segments.count()
        if count == 0:
            self.log("❌ No segments defined.")
            return
            
        segments = []
        for i in range(count):
            item = self.list_segments.item(i)
            data = item.data(Qt.ItemDataRole.UserRole)
            segments.append(data)
            
        output_dir = os.path.dirname(self.current_file)
        
        # Disable UI
        self.btn_run.setEnabled(False)
        self.progress_bar.setValue(0)
        
        self.worker = CutterWorker(self.current_file, segments, output_dir, self.ffmpeg_path)
        self.worker.log.connect(self.log)
        self.worker.progress.connect(self.progress_bar.setValue)
        self.worker.finished.connect(self.on_process_finished)
        self.worker.start()

    def on_process_finished(self):
        self.btn_run.setEnabled(True)
        self.progress_bar.setValue(100)

if __name__ == '__main__':
    app = QApplication(sys.argv)
    window = ACMainWindow()
    window.show()
    sys.exit(app.exec())
