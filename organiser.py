import shutil
import json
from pathlib import Path
from config import EXTENSION_MAP, DEFAULT_FOLDER

UNDO_LOG = "undo_log.json"

class SmartFileOrganiser:
    def __init__(self, target_dir):
        self.target_dir = Path(target_dir)
        
    def get_safe_path(self, dest_folder, file_name):
        """
        Generates a unique path if a file with the same name already exists.
        Example: file.txt -> file_1.txt
        """
        base_name = file_name.stem
        extension = file_name.suffix
        counter = 1
        new_path = dest_folder / file_name
        
        while new_path.exists():
            new_path = dest_folder / f"{base_name}_{counter}{extension}"
            counter += 1
        return new_path

    def get_file_hash(self, file_path):
        """Generates SHA-256 hash of a file to check for content duplicates."""
        import hashlib
        hash_sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_sha256.update(chunk)
        return hash_sha256.hexdigest()

    def organise(self):
        print(f"🚀 Starting organization in: {self.target_dir}")
        
        if not self.target_dir.exists():
            print(f"❌ Error: Directory '{self.target_dir}' does not exist.")
            return

        stats = {}
        files_moved = 0
        existing_hashes = {}
        move_history = []
        
        for item in self.target_dir.iterdir():
            if item.is_dir() or item.name in ['organiser.py', 'config.py', 'watcher.py', 'gui.py', 'README.md', UNDO_LOG]:
                continue
            
            try:
                f_hash = self.get_file_hash(item)
                if f_hash in existing_hashes:
                    dest_folder = self.target_dir / "Duplicates"
                    dest_folder.mkdir(exist_ok=True)
                    dest_path = dest_folder / item.name
                    shutil.move(str(item), str(dest_path))
                    move_history.append({"src": str(dest_path), "dest": str(item)})
                    stats['Duplicates'] = stats.get('Duplicates', 0) + 1
                    continue
                
                existing_hashes[f_hash] = item.name
                
                extension = item.suffix.lower()
                category = EXTENSION_MAP.get(extension, DEFAULT_FOLDER)
                
                dest_folder = self.target_dir / category
                dest_folder.mkdir(exist_ok=True)
                
                dest_path = self.get_safe_path(dest_folder, item)
                shutil.move(str(item), str(dest_path))
                move_history.append({"src": str(dest_path), "dest": str(item)})
                
                stats[category] = stats.get(category, 0) + 1
                files_moved += 1
                
            except PermissionError:
                print(f"⚠️ Skipped: {item.name} (File is currently in use)")
            except Exception as e:
                print(f"❌ Error moving {item.name}: {str(e)}")

        # Save history for undo
        with open(self.target_dir / UNDO_LOG, 'w') as f:
            json.dump(move_history, f)

        # Print detailed summary

        # Print detailed summary
        print("\n--- Organization Summary ---")
        for cat, count in stats.items():
            print(f"{cat}: {count} files")
        print(f"Total files processed: {files_moved}")
        print("----------------------------\n")
        return stats

    def undo(self):
        log_path = self.target_dir / UNDO_LOG
        if not log_path.exists():
            print("❌ No undo history found.")
            return False
        
        with open(log_path, 'r') as f:
            history = json.load(f)
        
        undone_count = 0
        for entry in history:
            try:
                if Path(entry['src']).exists():
                    shutil.move(entry['src'], entry['dest'])
                    undone_count += 1
            except Exception as e:
                print(f"❌ Failed to undo {entry['src']}: {e}")
        
        log_path.unlink() # Delete log after undo
        print(f"⏪ Undo complete! {undone_count} files restored.")
        return True

if __name__ == "__main__":
    # For testing, we'll use the current directory
    # In the final version, this will be passed from the GUI
    current_dir = os.getcwd()
    organiser = SmartFileOrganiser(current_dir)
    organiser.organise()
