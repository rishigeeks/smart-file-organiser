import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QPushButton, QLabel, QFileDialog, QTextEdit, QHBoxLayout)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QPalette
from organiser import SmartFileOrganiser
from watcher import BackgroundWatcher

class WorkerThread(QThread):
    finished = pyqtSignal(str)

    def __init__(self, directory):
        super().__init__()
        self.directory = directory

    def run(self):
        organiser = SmartFileOrganiser(self.directory)
        organiser.organise()
        self.finished.emit("Organization task completed!")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart File Organiser Pro")
        self.setMinimumSize(600, 400)
        self.selected_directory = ""
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            QMainWindow { background-color: #121212; }
            QWidget { background-color: #121212; color: #E0E0E0; font-family: 'Segoe UI', sans-serif; }
            QPushButton { background-color: #1DB954; color: white; border-radius: 8px; padding: 10px; font-weight: bold; font-size: 14px; }
            QPushButton:hover { background-color: #1ED760; }
            QPushButton#secondary { background-color: #333333; }
            QTextEdit { background-color: #1E1E1E; border: 1px solid #333333; border-radius: 5px; padding: 10px; font-family: 'Consolas', monospace; }
            QLabel#title { font-size: 24px; font-weight: bold; color: #1DB954; margin-bottom: 20px; }
        """)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(15)

        title_label = QLabel("Smart File Organiser")
        title_label.setObjectName("title")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        folder_layout = QHBoxLayout()
        self.path_label = QLabel("No folder selected...")
        self.path_label.setStyleSheet("color: #888888; font-style: italic;")
        select_btn = QPushButton("Select Folder")
        select_btn.setObjectName("secondary")
        select_btn.clicked.connect(self.select_folder)
        folder_layout.addWidget(self.path_label)
        folder_layout.addWidget(select_btn)
        layout.addLayout(folder_layout)

        button_layout = QHBoxLayout()
        self.start_btn = QPushButton("🚀 Run Organiser Now")
        self.start_btn.setEnabled(False)
        self.start_btn.clicked.connect(self.run_organiser)
        
        self.watch_btn = QPushButton("👀 Start Watch Mode")
        self.watch_btn.setObjectName("secondary")
        self.watch_btn.setEnabled(False)
        self.watch_btn.clicked.connect(self.toggle_watch_mode)

        self.undo_btn = QPushButton("⏪ Undo Last")
        self.undo_btn.setObjectName("secondary")
        self.undo_btn.setEnabled(False)
        self.undo_btn.clicked.connect(self.run_undo)
        
        button_layout.addWidget(self.start_btn)
        button_layout.addWidget(self.watch_btn)
        button_layout.addWidget(self.undo_btn)
        layout.addLayout(button_layout)

        layout.addWidget(QLabel("Activity Log:"))
        self.log_output = QTextEdit()
        self.log_output.setReadOnly(True)
        layout.addWidget(self.log_output)

        self.watcher_thread = None

    def select_folder(self):
        dir_path = QFileDialog.getExistingDirectory(self, "Select Directory to Organise")
        if dir_path:
            self.selected_directory = dir_path
            self.path_label.setText(dir_path)
            self.start_btn.setEnabled(True)
            self.watch_btn.setEnabled(True)
            self.log_message(f"Selected: {dir_path}")

    def toggle_watch_mode(self):
        if self.watcher_thread and self.watcher_thread.isRunning():
            self.watcher_thread.stop()
            self.watch_btn.setText("👀 Start Watch Mode")
            self.watch_btn.setObjectName("secondary")
            self.log_message("Watch mode stopped.")
        else:
            self.watcher_thread = WatcherThread(self.selected_directory)
            self.watcher_thread.log_signal.connect(self.log_message)
            self.watcher_thread.start()
            self.watch_btn.setText("🛑 Stop Watch Mode")
            self.watch_btn.setStyleSheet("background-color: #E91E63; color: white;")
            self.log_message("Watch mode started - Monitoring for new files...")

    def log_message(self, message):
        self.log_output.append(f"> {message}")

    def run_organiser(self):
        self.log_message("Starting organization...")
        self.start_btn.setEnabled(False)
        self.undo_btn.setEnabled(False)
        self.worker = WorkerThread(self.selected_directory)
        self.worker.finished.connect(self.on_finished)
        self.worker.start()

    def run_undo(self):
        self.log_message("Undoing last operation...")
        organiser = SmartFileOrganiser(self.selected_directory)
        if organiser.undo():
            self.log_message("Undo successful!")
            self.undo_btn.setEnabled(False)
        else:
            self.log_message("Nothing to undo.")

    def on_finished(self, msg):
        self.log_message(msg)
        self.start_btn.setEnabled(True)
        self.undo_btn.setEnabled(True)

class WatcherThread(QThread):
    log_signal = pyqtSignal(str)
    def __init__(self, directory):
        super().__init__()
        self.directory = directory
        self.watcher = BackgroundWatcher(directory)
    def run(self):
        self.watcher.organiser.organise = self.wrap_organise(self.watcher.organiser.organise)
        self.watcher.start()
    def wrap_organise(self, func):
        def wrapper():
            self.log_signal.emit("Auto-organizing new files...")
            func()
        return wrapper
    def stop(self):
        self.watcher.observer.stop()
        self.terminate()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
