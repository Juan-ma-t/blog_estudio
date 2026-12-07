"""CLI para crear o actualizar al único usuario administrador del blog.

Uso desde la carpeta backend/:
    python -m app.modules.auth.cli --email juanma@ejemplo.com
"""
from __future__ import annotations

import argparse
import getpass
import sys

from app.core.database import SessionLocal
from app.modules.auth.service import upsert_single_admin


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Crea o actualiza el usuario administrador único del blog."
    )
    parser.add_argument("--email", required=True, help="Correo del autor administrador")
    parser.add_argument(
        "--name",
        default="Juanma",
        help="Nombre público del autor (por defecto: Juanma)",
    )
    parser.add_argument(
        "--password",
        default=None,
        help="Contraseña (si se omite, se solicitará de forma segura en terminal)",
    )
    args = parser.parse_args()

    password = args.password
    if not password:
        password = getpass.getpass("Contraseña (mínimo 8 caracteres): ")
        confirm = getpass.getpass("Confirmar contraseña: ")
        if password != confirm:
            print("Error: las contraseñas no coinciden.", file=sys.stderr)
            sys.exit(1)

    with SessionLocal() as db:
        try:
            admin = upsert_single_admin(
                db,
                email=args.email,
                password=password,
                name=args.name,
            )
        except ValueError as exc:
            print(f"Error: {exc}", file=sys.stderr)
            sys.exit(1)

    print(f"Administrador configurado correctamente: id={admin.id}, email={admin.email}")


if __name__ == "__main__":
    main()
