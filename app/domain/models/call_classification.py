from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


CallClassificationKind = Literal["ignore", "matrixrtc_start", "matrixrtc_end", "legacy_start", "legacy_end"]


@dataclass(slots=True)
class CallClassification:
    kind: CallClassificationKind
    call_id: str | None = None
    reason: str | None = None
