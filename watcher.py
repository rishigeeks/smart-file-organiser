import time
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from organiser import SmartFileOrganiser
from pathlib import Path

class OrganiserHandler(FileSystemEventHandler):
    def __init__(self, organiser):
        self.organiser = organiser

    def on_created(self, event):
        if not event.is_directory:
            print(f"🆕 New file detected: {event.src_path}")
            # Small delay to ensure the file is fully written
            time.sleep(1)
            self.organiser.organise()

class BackgroundWatcher:
    def __init__(self, target_dir):
        self.target_dir = target_dir
        self.organiser = SmartFileOrganiser(target_dir)
        self.event_handler = OrganiserHandler(self.organiser)
        self.observer = Observer()

    def start(self):
        self.observer.schedule(self.event_handler, self.target_dir, recursive=False)
        self.observer.start()
        print(f"👀 Watcher started on: {self.target_dir}")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            self.observer.stop()
        self.observer.join()

if __name__ == "__main__":
    import os
    watcher = BackgroundWatcher(os.getcwd())
    watcher.start()
