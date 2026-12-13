"""Regras puras de placa brasileira: formato, correção e votação.

Sem câmera, sem modelo e sem dependências externas — o mesmo contrato é
portado para o Android (Kotlin) e reutilizado pelo Studio (Python).
"""

from .formats import (
    PlateCandidate,
    PlateFormat,
    classify,
    correct,
    is_valid,
    normalize,
)
from .voting import PlateVoter, VoteResult, VoteStatus

__all__ = [
    "PlateCandidate",
    "PlateFormat",
    "PlateVoter",
    "VoteResult",
    "VoteStatus",
    "classify",
    "correct",
    "is_valid",
    "normalize",
]

__version__ = "0.1.0"
