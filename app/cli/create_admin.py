import sys
from getpass import getpass

from pydantic import ValidationError

from app.api.users_router import UserCreate
from app.db.database import Database
from app.db.objects.roles import Role
from app.services.user_service import EmailAlreadyExists, UserService


def main() -> int:
    email = input("[+] Email: ").strip()
    password = getpass("[+] Password: ")
    repeat_password = getpass("[+] Ripeti password: ")

    if password != repeat_password:
        print("[!] Le due password non coincidono", file=sys.stderr)
        return 1

    try:
        UserCreate(email=email, password=password)
    except ValidationError:
        print("[!] Email non valida o password fuori dai limiti (8-128 caratteri)", file=sys.stderr)
        return 1

    user_service = UserService(Database())

    try:
        new_user = user_service.create_user(
            email=email, password=password, role=Role.ADMIN, is_verified=True
        )
        print(f"[*] Nuovo admin creato. ID: {new_user.id}")
    except EmailAlreadyExists:
        print("[!] Un utente con questo indirizzo email esiste già!", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
