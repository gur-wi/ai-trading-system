from dataclasses import dataclass
from typing import Optional

@dataclass
class Signal:
    symbol: str
    side: str
    score: int
    entry: Optional[float] = None
    stop: Optional[float] = None
    target: Optional[float] = None
    rr: Optional[float] = None
    reason: str = ""
    trend: str = "RANGE"
    pattern: str = "NONE"
    bos: bool = False
    fib_in_zone: bool = False
