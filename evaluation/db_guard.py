"""Garde de sécurité : l'évaluation ne doit JAMAIS écrire dans la base de l'application.

Bibliothèque standard uniquement (testable en CI).
"""

EVAL_DATABASE = "sua_eval"
FORBIDDEN_DATABASES = ("sua",)


class ForbiddenDatabaseError(RuntimeError):
    """La base visée est celle de l'application : on refuse de continuer."""


def check_target_database(name: str) -> str:
    """Renvoie le nom de la base s'il est autorisé ; lève ForbiddenDatabaseError sinon."""
    if not name or not name.strip():
        raise ForbiddenDatabaseError("Nom de base vide.")
    if name.strip().lower() in FORBIDDEN_DATABASES:
        raise ForbiddenDatabaseError(
            f"Refus : la base « {name} » est celle de l'application. "
            f"L'évaluation travaille uniquement sur « {EVAL_DATABASE} »."
        )
    return name.strip()
