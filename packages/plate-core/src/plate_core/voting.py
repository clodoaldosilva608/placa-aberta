"""Votação temporal por veículo rastreado (ADR 0002).

Uma placa só vira fato (`confirmed`) após N leituras consistentes do mesmo
`track_id` com confiança média mínima. Leituras divergentes do mesmo
veículo competem entre si; a divergência observada no vídeo de referência
(mesmo carro lido como duas placas diferentes e consultado mesmo assim) é
exatamente o que esta camada impede: incerta não consulta e não alerta.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from enum import Enum

from .formats import PlateCandidate, correct


class VoteStatus(Enum):
    CONFIRMED = "confirmed"
    UNCERTAIN = "uncertain"


@dataclass(frozen=True)
class VoteResult:
    status: VoteStatus
    track_id: int
    plate: str | None
    votes: int
    mean_confidence: float
    newly_confirmed: bool = False


@dataclass
class _TrackVotes:
    # placa -> [votos, soma de confiança]
    tally: dict[str, list[float]] = field(default_factory=dict)
    confirmed_plates: set[str] = field(default_factory=set)
    last_seen: float = 0.0


class PlateVoter:
    def __init__(
        self,
        min_votes: int = 3,
        min_mean_confidence: float = 0.60,
        track_ttl_seconds: float = 30.0,
    ) -> None:
        if min_votes < 1:
            raise ValueError("min_votes deve ser >= 1")
        self.min_votes = min_votes
        self.min_mean_confidence = min_mean_confidence
        self.track_ttl_seconds = track_ttl_seconds
        self._tracks: dict[int, _TrackVotes] = {}

    def observe(
        self,
        track_id: int,
        raw_reading: str,
        ocr_confidence: float = 1.0,
        now: float | None = None,
    ) -> VoteResult:
        """Registra uma leitura e devolve o estado atual do veículo."""
        now = time.monotonic() if now is None else now
        self._prune(now)
        track = self._tracks.setdefault(track_id, _TrackVotes())
        track.last_seen = now

        candidate: PlateCandidate | None = correct(raw_reading, ocr_confidence)
        if candidate is not None:
            entry = track.tally.setdefault(candidate.plate, [0.0, 0.0])
            entry[0] += 1
            entry[1] += candidate.confidence

        # Confirma a placa observada agora pelos votos dela: no para-brisa
        # vários veículos passam pelo mesmo track de sessão e cada placa
        # confirma uma vez, sem a primeira bloquear as seguintes.
        plate, votes, mean = self._leader(track)
        confirmed = False
        newly = False
        if candidate is not None:
            c_votes, c_sum = track.tally[candidate.plate]
            c_mean = c_sum / c_votes if c_votes else 0.0
            if c_votes >= self.min_votes and c_mean >= self.min_mean_confidence:
                plate, votes, mean = candidate.plate, int(c_votes), c_mean
                confirmed = True
                if candidate.plate not in track.confirmed_plates:
                    track.confirmed_plates.add(candidate.plate)
                    newly = True
        return VoteResult(
            status=VoteStatus.CONFIRMED if confirmed else VoteStatus.UNCERTAIN,
            track_id=track_id,
            plate=plate if confirmed else None,
            votes=votes,
            mean_confidence=mean,
            newly_confirmed=newly,
        )

    def forget(self, track_id: int) -> None:
        self._tracks.pop(track_id, None)

    def _leader(self, track: _TrackVotes) -> tuple[str | None, int, float]:
        best_plate: str | None = None
        best_votes = 0
        best_mean = 0.0
        for plate, (votes, conf_sum) in track.tally.items():
            mean = conf_sum / votes if votes else 0.0
            if (votes, mean) > (best_votes, best_mean):
                best_plate, best_votes, best_mean = plate, int(votes), mean
        return best_plate, best_votes, best_mean

    def _prune(self, now: float) -> None:
        expired = [
            tid for tid, track in self._tracks.items()
            if now - track.last_seen > self.track_ttl_seconds
        ]
        for tid in expired:
            del self._tracks[tid]
