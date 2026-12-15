"""
The multi-timeframe map's numbers, read from `config/params.yaml` → `mtfmap:`.

Every value is an unvalidated hypothesis (CLAUDE.md §9). The lookback limits come from
what the detector needs, not from a measurement:

- the widest detection window is 75 bars and ATR is 20, so a canvas much shorter than
  ~60 bars cannot hold a structure at all;
- a canvas that reaches years past the structure price is living in has no bearing on
  where price is now. It only costs time and adds references nobody will meet.

`gates_trades` is read so that it can be refused. A map with no outcome validation
must not be wired into a decision, and the cheapest place to stop that is the loader.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


class MtfConfigError(ValueError):
    """The `mtfmap:` section is inconsistent, or asks this layer to gate trades."""


@dataclass(frozen=True, slots=True)
class FrameSpec:
    tf: str
    #: The canvas is never shorter than this. With fewer bars available the frame says
    #: `INSUFFICIENT_HISTORY` rather than map a handful of bars.
    lookback_min_bars: int
    #: The canvas is never longer than this, however long ago the parent's flow began.
    lookback_max_bars: int

    def __post_init__(self) -> None:
        if not 0 < self.lookback_min_bars <= self.lookback_max_bars:
            raise MtfConfigError(
                f"{self.tf}: need 0 < lookback_min_bars <= lookback_max_bars, got "
                f"{self.lookback_min_bars} / {self.lookback_max_bars}")


@dataclass(frozen=True, slots=True)
class MtfParams:
    weekly: FrameSpec = FrameSpec("1w", 52, 156)
    daily: FrameSpec = FrameSpec("1d", 60, 250)
    m15: FrameSpec = FrameSpec("15m", 100, 500)
    #: Edges of different timeframes closer than this × the 15m ATR20 are one rung.
    confluence_tol_atr: Decimal = Decimal("0.5")
    #: Edges per side, per timeframe, in the merged ladder.
    ladder_per_frame: int = 3
    #: A scan reading (`reader.read_scan`) has no 15m frame, so its rung width is this
    #: × the DAILY ATR20, meant to come close to the full reading's 0.5 × 15m ATR20 in
    #: price. On the two golden sets the daily ATR20 was 3.7× and 4.4× the 15m one
    #: (medians), so 0.1 is 0.37–0.44 × 15m ATR there: a little narrower. Not tuned.
    scan_confluence_tol_atr: Decimal = Decimal("0.1")

    def __post_init__(self) -> None:
        if self.confluence_tol_atr < 0:
            raise MtfConfigError("confluence_tol_atr must not be negative")
        if self.ladder_per_frame < 1:
            raise MtfConfigError("ladder_per_frame must be at least 1")
        if self.scan_confluence_tol_atr < 0:
            raise MtfConfigError("scan_confluence_tol_atr must not be negative")

    def spec(self, tf: str) -> FrameSpec:
        return {"1w": self.weekly, "1d": self.daily, "15m": self.m15}[tf]

    @classmethod
    def from_config(cls, cfg) -> MtfParams:
        if cfg.get("mtfmap.gates_trades") is not False:
            raise MtfConfigError(
                "mtfmap.gates_trades must be false. This layer has no outcome "
                "validation; making it gate a trade is a reviewed decision (D-032), not "
                "a config edit.")
        return cls(
            weekly=FrameSpec("1w", int(cfg.get("mtfmap.weekly.lookback_min_bars")),
                             int(cfg.get("mtfmap.weekly.lookback_max_bars"))),
            daily=FrameSpec("1d", int(cfg.get("mtfmap.daily.lookback_min_bars")),
                            int(cfg.get("mtfmap.daily.lookback_max_bars"))),
            m15=FrameSpec("15m", int(cfg.get("mtfmap.m15.lookback_min_bars")),
                          int(cfg.get("mtfmap.m15.lookback_max_bars"))),
            confluence_tol_atr=Decimal(str(cfg.get("mtfmap.confluence_tol_atr"))),
            ladder_per_frame=int(cfg.get("mtfmap.ladder_per_frame")),
            scan_confluence_tol_atr=Decimal(str(cfg.get("mtfmap.scan_confluence_tol_atr"))))
