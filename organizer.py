import os
import shutil
import hashlib
import json
import sys
import argparse
import logging


logging.basicConfig(
    filename="organizer.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8"
)

def get_files_in_directory(directory_path):
    result = []

    for name in os.listdir(directory_path):
        full_path = os.path.join(directory_path, name)

        if os.path.isfile(full_path):
            result.append(name)

    return result

CATEGORIES = {
    "Images": [".jpg", ".jpeg", ".png", ".gif"],
    "Documents": [".pdf", ".doc", ".docx", ".txt"],
    "Videos": [".mp4", ".avi", ".mov"],
    "Music": [".mp3", ".wav"],
}

def get_unique_path(filepath):
    if not os.path.exists(filepath):
        return filepath
    base, ext = os.path.splitext(filepath)
    counter = 1
    while(os.path.exists(f"{base}_{counter}{ext}")):
        counter += 1
    return f"{base}_{counter}{ext}"

def get_file_hash(filepath):
    hasher = hashlib.md5()
    try:
        with open(filepath, 'rb') as f:
            data = f.read()
        hasher.update(data)
        return hasher.hexdigest()
    except Exception:
        return None

 

class FileOrganizer:
    def __init__(self, config_file="organizer_config.json", undo_file="organizer_undo_log.json"):
        self.config_file = config_file
        self.undo_file = undo_file
        self.config = self.load_config(self.config_file)

    def load_config(self, config_file):
        if not os.path.exists(config_file):
            with open(config_file, 'w') as f:
                json.dump(CATEGORIES, f, indent=2)
            return CATEGORIES
        else:
            with open(config_file, 'r') as f:
                return json.load(f)

    def get_category(self, filename):
        tmp = os.path.splitext(filename.lower())[1]
        for category, extensions in self.config.items():
            if tmp in extensions:
                return category
        return "Others"

    def is_dangerous_path(self, directory_path):
        drive, tail = os.path.splitdrive(directory_path)
        if drive != "" and tail.strip("\\.") == "":
            return True
        return False

    def load_undo_log(self, undo_file):
        if not os.path.exists(undo_file):
            return []
        with open(undo_file, 'r') as f:
            return json.load(f)

    def undo(self):
        # undo_file không còn là tham số nữa -> lấy từ self.undo_file
        all_history = self.load_undo_log(self.undo_file)
        if all_history == []:
            print("Không có gì để undo.")
            return
        for record in reversed(all_history):
            src = record["src"]
            dest = record["dest"]
            if os.path.exists(dest):
                shutil.move(dest, src)
                print(f"Đã hoàn tác file {dest} về {src}.")
            else:
                print("Không tìm thấy file -> Bỏ qua.")
        os.remove(self.undo_file)
        print("Hoàn tất undo.")

    def organize(self, directory_path, dry_run=False):
        if self.is_dangerous_path(directory_path):
            print(f"[NGUY HIỂM]'{directory_path}' là gốc ổ đĩa - sẽ phá hỏng hệ điều hành nếu sắp xếp ổ đĩa.")
            print("Vui lòng chỉ định 1 thư mục cụ thể hơn, ví dụ: C:\\Users\\Downloads")
            return

        try:
            files = get_files_in_directory(directory_path)
        except Exception as e:
            print(f"[LỖI] Không thể đọc thư mục '{directory_path}': {e}")
            logging.error(f"Không thể đọc thư mục '{directory_path}': {e}")
            return

        moved_history = []

        for filename in files:
            try:
                category = self.get_category(filename)
                path = os.path.join(directory_path, category)
                if not dry_run:
                    os.makedirs(path, exist_ok=True)
                src = os.path.join(directory_path, filename)
                dest = os.path.join(path, filename)
                if os.path.exists(dest):
                    tmp1 = get_file_hash(src)
                    tmp2 = get_file_hash(dest)
                    if tmp1 == tmp2 and tmp1 is not None:
                        if not dry_run:
                            os.remove(src)
                            print(f"{filename} removed")
                            logging.info(f"Đã xóa file trùng: {src}")
                        else:
                            print(f"{filename} will remove")
                        continue
                    else:
                        dest = get_unique_path(dest)
                final_name = os.path.basename(dest)
                if not dry_run:
                    shutil.move(src, dest)
                    moved_history.append({"src": src, "dest": dest})
                    print(f"{filename} moved to {category}/{final_name}")
                    logging.info(f"Đã move: {src} -> {dest}")
                else:
                    print(f"{filename} will move to {category}/{final_name}")
            except Exception as e:
                print(f"[LỖI] Bỏ qua {filename}: {e}")
                logging.warning(f"Bỏ qua {filename}: {e}")
                continue

        if not moved_history == [] and not dry_run:
            all_history = self.load_undo_log(self.undo_file)
            all_history.extend(moved_history)
            with open(self.undo_file, 'w') as f:
                json.dump(all_history, f, indent=2)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Công cụ tự động sắp xếp file theo loại.")
    parser.add_argument("path", nargs="?", default=".", help="Thư mục cần sắp xếp (mặc định: thư mục hiện tại)")
    parser.add_argument("--dry-run", action="store_true", help="Chỉ xem trước, không di chuyển file thật")
    parser.add_argument("--undo", action="store_true", help="Hoàn tác lần sắp xếp gần nhất")
    args = parser.parse_args()

    organizer = FileOrganizer()

    # Nhánh 1: dùng cả --undo và path -> mơ hồ, từ chối chạy
    if args.undo and args.path != ".":
        print("[LỖI] Không thể dùng --undo cùng lúc với đường dẫn thư mục.")
        print("Chạy 'python organizer.py --undo' riêng để hoàn tác.")
        sys.exit()

    # Nhánh 2: chỉ có --undo
    if args.undo:
        check = input("Bạn có chắc muốn hoàn tác lần sắp xếp gần nhất? (y/n): ").lower().strip()
        while check != "y" and check != "n":
            check = input("Vui lòng nhập y hoặc n: ").lower().strip()
        if check == "n":
            print("Đã hủy.")
            sys.exit()
        organizer.undo()
        sys.exit()

    # Nhánh 3: organize bình thường
    organizer.organize(args.path, dry_run=True)

    if args.dry_run:
        sys.exit()

    check = input("Bạn có muốn tiếp tục? (y/n): ").lower().strip()
    while check != "y" and check != "n":
        check = input("Vui lòng nhập y hoặc n: ").lower().strip()
    if check == "n":
        print("Hủy chương trình.")
        sys.exit()
    organizer.organize(args.path, dry_run=False)