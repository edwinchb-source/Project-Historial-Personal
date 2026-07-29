import hashlib
import hmac
import os


class PasswordService:
    """Hash de contraseñas con PBKDF2-HMAC-SHA256, sin dependencias externas."""

    ALGORITMO = "pbkdf2_sha256"
    ITERACIONES = 260_000

    @classmethod
    def generar_hash(cls, password: str) -> str:
        if not isinstance(password, str) or len(password) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres.")

        salt = os.urandom(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt,
            cls.ITERACIONES,
        )
        return f"{cls.ALGORITMO}${cls.ITERACIONES}${salt.hex()}${digest.hex()}"

    @classmethod
    def verificar(cls, password: str, almacenado: str) -> bool:
        try:
            algoritmo, iteraciones, salt_hex, digest_hex = almacenado.split("$", 3)
            if algoritmo != cls.ALGORITMO:
                return False
            calculado = hashlib.pbkdf2_hmac(
                "sha256",
                password.encode("utf-8"),
                bytes.fromhex(salt_hex),
                int(iteraciones),
            )
            return hmac.compare_digest(calculado.hex(), digest_hex)
        except (ValueError, TypeError, AttributeError):
            return False
