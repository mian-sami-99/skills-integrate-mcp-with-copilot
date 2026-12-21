import getpass
import json
import os
import sys

if __package__:
    from .auth import TEACHERS_FILE, hash_password, load_teachers
else:
    from auth import TEACHERS_FILE, hash_password, load_teachers


def main() -> int:
    if len(sys.argv) != 2 or not sys.argv[1].strip():
        print("Usage: python src/manage_teachers.py <username>")
        return 2

    username = sys.argv[1].strip()
    password = getpass.getpass("Teacher password (minimum 8 characters): ")
    if len(password) < 8:
        print("Password must be at least 8 characters.")
        return 2

    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        print("Passwords do not match.")
        return 2

    teachers = load_teachers()
    teachers[username] = hash_password(password)
    TEACHERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor = os.open(
        TEACHERS_FILE,
        os.O_WRONLY | os.O_CREAT | os.O_TRUNC,
        0o600,
    )
    with os.fdopen(file_descriptor, "w", encoding="utf-8") as credentials_file:
        json.dump(teachers, credentials_file, indent=2)
        credentials_file.write("\n")
    os.chmod(TEACHERS_FILE, 0o600)

    print(f"Teacher credentials saved for {username}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
