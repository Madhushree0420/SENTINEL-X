import os
import zipfile
import shutil
from pathlib import Path

SOURCE_DIR = Path(r"C:\Users\Madhushree\Downloads\datasets")
TARGET_DIR = Path(r"d:\agy2-projects\PWP\decentralized-surveillance\data\videos")

def import_videos():
    TARGET_DIR.mkdir(parents=True, exist_ok=True)
    
    print(f"Scanning source directory: {SOURCE_DIR}")
    print(f"Target directory: {TARGET_DIR}")
    
    # 1. Extract all zip files
    for item in SOURCE_DIR.rglob("*.zip"):
        print(f"\nProcessing zip archive: {item.name}")
        try:
            with zipfile.ZipFile(item, 'r') as zip_ref:
                for file_info in zip_ref.infolist():
                    if file_info.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
                        # Extract directly into TARGET_DIR without nested folders if desired, or sanitize filename
                        filename = Path(file_info.filename).name
                        if not filename:
                            continue
                        dest_path = TARGET_DIR / filename
                        print(f"  Extracting: {filename} -> {dest_path}")
                        with zip_ref.open(file_info) as source, open(dest_path, "wb") as target:
                            shutil.copyfileobj(source, target)
        except Exception as e:
            print(f"  Error extracting {item.name}: {e}")

    # 2. Copy any standalone .mp4/.avi/.mov/.mkv files
    for item in SOURCE_DIR.rglob("*"):
        if item.is_file() and item.suffix.lower() in [".mp4", ".avi", ".mov", ".mkv"]:
            # Check if it's already copied
            dest_path = TARGET_DIR / item.name
            if not dest_path.exists() or dest_path.stat().st_size == 0:
                print(f"\nCopying video file: {item.name} -> {dest_path}")
                shutil.copy2(item, dest_path)
            else:
                print(f"\nSkipping existing video file: {item.name}")

    print("\n" + "="*50)
    print(f"Import complete! Videos currently in {TARGET_DIR}:")
    for vid in sorted(TARGET_DIR.glob("*.mp4")):
        size_mb = vid.stat().st_size / (1024 * 1024)
        print(f"  - {vid.name} ({size_mb:.2f} MB)")

if __name__ == "__main__":
    import_videos()
