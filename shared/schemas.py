"""Shared protocol types and CRC32 validation for GlidEx messages.

Checksums are lowercase, eight-character IEEE CRC32 values over the UTF-8
encoding of compact, key-sorted JSON for the envelope with ``checksum``
omitted. Payload object keys are sorted recursively as part of this encoding.
"""

import json
import re
import zlib
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Mapping, Optional


_UINT64_MAX = (1 << 64) - 1
_CHECKSUM_PATTERN = re.compile(r"^[0-9a-fA-F]{8}$")


class Sender(str, Enum):
    PROBE = "PROBE"
    AIRCRAFT = "AIRCRAFT"
    PARACHUTE = "PARACHUTE"


@dataclass(frozen=True)
class GeoPosition:
    """WGS84 latitude and longitude in decimal degrees."""

    lat: float
    lon: float


@dataclass(frozen=True)
class Altitude:
    """Altitude in meters above mean sea level and/or ground level."""

    alt_msl: Optional[float] = None
    alt_agl: Optional[float] = None

    def __post_init__(self) -> None:
        if self.alt_msl is None and self.alt_agl is None:
            raise ValueError("at least one of alt_msl or alt_agl is required")


@dataclass(frozen=True)
class VelocityVector:
    """Velocity or wind vector in m/s: east, north, and up."""

    vx: float
    vy: float
    vz: float


@dataclass(frozen=True)
class AtmosphericData:
    """Atmospheric pressure in Pa and temperature in degrees Celsius."""

    pressure_pa: float
    temperature_c: float


@dataclass(frozen=True)
class Mass:
    """Total payload and parachute mass in kilograms."""

    mass_kg: float


def _validate_uint64(name: str, value: int) -> None:
    if type(value) is not int or value < 0 or value > _UINT64_MAX:
        raise ValueError("{} must be an unsigned 64-bit integer".format(name))


def _canonical_message(
    msg_type: str,
    msg_id: int,
    timestamp_ms: int,
    sender: Sender,
    payload: Mapping[str, Any],
) -> bytes:
    message = {
        "msg_type": msg_type,
        "msg_id": msg_id,
        "timestamp_ms": timestamp_ms,
        "sender": sender.value,
        "payload": dict(payload),
    }
    return json.dumps(
        message,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def crc32_checksum(data: bytes) -> str:
    """Return an eight-character lowercase IEEE CRC32 checksum."""

    return "{:08x}".format(zlib.crc32(data) & 0xFFFFFFFF)


@dataclass(frozen=True)
class MessageEnvelope:
    """Common JSON message envelope used across system components."""

    msg_type: str
    msg_id: int
    timestamp_ms: int
    sender: Sender
    payload: Mapping[str, Any]
    checksum: str

    def __post_init__(self) -> None:
        if not self.msg_type:
            raise ValueError("msg_type must not be empty")
        if not isinstance(self.sender, Sender):
            raise TypeError("sender must be a Sender")
        if not isinstance(self.payload, Mapping):
            raise TypeError("payload must be a mapping")
        _validate_uint64("msg_id", self.msg_id)
        _validate_uint64("timestamp_ms", self.timestamp_ms)

    @classmethod
    def create(
        cls,
        msg_type: str,
        msg_id: int,
        timestamp_ms: int,
        sender: Sender,
        payload: Mapping[str, Any],
    ) -> "MessageEnvelope":
        checksum = crc32_checksum(
            _canonical_message(msg_type, msg_id, timestamp_ms, sender, payload)
        )
        return cls(msg_type, msg_id, timestamp_ms, sender, payload, checksum)

    def validate_checksum(self) -> bool:
        if not _CHECKSUM_PATTERN.fullmatch(self.checksum):
            return False
        expected = crc32_checksum(
            _canonical_message(
                self.msg_type,
                self.msg_id,
                self.timestamp_ms,
                self.sender,
                self.payload,
            )
        )
        return self.checksum.lower() == expected

    def to_dict(self) -> Dict[str, Any]:
        return {
            "msg_type": self.msg_type,
            "msg_id": self.msg_id,
            "timestamp_ms": self.timestamp_ms,
            "sender": self.sender.value,
            "payload": dict(self.payload),
            "checksum": self.checksum,
        }
