"""SPKI DER conversion for raw public keys.

The provider returns raw public keys. OpenSSL consumes Subject Public Key
Info (SPKI) in Distinguished Encoding Rules (DER). Parameters are absent.
"""

from __future__ import annotations

OIDS: dict[str, tuple[int, ...]] = {
    "ML-KEM-768": (2, 16, 840, 1, 101, 3, 4, 4, 2),
    "ML-DSA-65": (2, 16, 840, 1, 101, 3, 4, 3, 18),
    "SLH-DSA-SHA2-128s": (2, 16, 840, 1, 101, 3, 4, 3, 20),
}

RAW_LENGTHS: dict[str, int] = {
    "ML-KEM-768": 1184,
    "ML-DSA-65": 1952,
    "SLH-DSA-SHA2-128s": 32,
}


class SpkiError(ValueError):
    """Raised when a public key encoding does not match the expected algorithm."""


def _base128(value: int) -> bytes:
    if value < 0:
        raise SpkiError("negative OID arc")
    if value == 0:
        return b"\x00"
    parts: list[int] = []
    while value:
        parts.append(value & 0x7F)
        value >>= 7
    parts.reverse()
    encoded = bytearray()
    for index, part in enumerate(parts):
        encoded.append(part if index == len(parts) - 1 else 0x80 | part)
    return bytes(encoded)


def _length(size: int) -> bytes:
    if size < 0:
        raise SpkiError("negative length")
    if size < 0x80:
        return bytes([size])
    body = size.to_bytes((size.bit_length() + 7) // 8, "big")
    return bytes([0x80 | len(body)]) + body


def _tlv(tag: int, content: bytes) -> bytes:
    return bytes([tag]) + _length(len(content)) + content


def _oid(arcs: tuple[int, ...]) -> bytes:
    if len(arcs) < 2:
        raise SpkiError("OID too short")
    body = bytes([40 * arcs[0] + arcs[1]])
    for arc in arcs[2:]:
        body += _base128(arc)
    return _tlv(0x06, body)


def oid_text(algorithm: str) -> str:
    return ".".join(str(arc) for arc in OIDS[algorithm])


def encode_spki(algorithm: str, raw_public_key: bytes) -> bytes:
    expected = RAW_LENGTHS[algorithm]
    if len(raw_public_key) != expected:
        raise SpkiError(
            f"{algorithm} public key length {len(raw_public_key)} != {expected}"
        )
    algorithm_id = _tlv(0x30, _oid(OIDS[algorithm]))
    bit_string = _tlv(0x03, b"\x00" + raw_public_key)
    return _tlv(0x30, algorithm_id + bit_string)


class _Reader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.offset = 0

    def read(self, size: int) -> bytes:
        end = self.offset + size
        if end > len(self.data):
            raise SpkiError("truncated DER")
        chunk = self.data[self.offset:end]
        self.offset = end
        return chunk

    def read_tlv(self, expected_tag: int) -> bytes:
        tag = self.read(1)[0]
        if tag != expected_tag:
            raise SpkiError(f"DER tag {tag:#x} != {expected_tag:#x}")
        first = self.read(1)[0]
        if first < 0x80:
            length = first
        else:
            count = first & 0x7F
            if count == 0 or count > 4:
                raise SpkiError("unsupported DER length")
            length = int.from_bytes(self.read(count), "big")
        return self.read(length)


def _parse_oid(content: bytes) -> tuple[int, ...]:
    if not content:
        raise SpkiError("empty OID")
    first = content[0]
    arcs = [first // 40, first % 40]
    value = 0
    pending = False
    for byte in content[1:]:
        value = (value << 7) | (byte & 0x7F)
        pending = True
        if byte < 0x80:
            arcs.append(value)
            value = 0
            pending = False
    if pending:
        raise SpkiError("truncated OID")
    return tuple(arcs)


def decode_spki(algorithm: str, der: bytes) -> bytes:
    reader = _Reader(der)
    body = reader.read_tlv(0x30)
    if reader.offset != len(der):
        raise SpkiError("trailing bytes after SPKI")
    inner = _Reader(body)
    algorithm_id = inner.read_tlv(0x30)
    bit_string = inner.read_tlv(0x03)
    if inner.offset != len(body):
        raise SpkiError("trailing bytes inside SPKI")
    alg_reader = _Reader(algorithm_id)
    oid_content = alg_reader.read_tlv(0x06)
    if alg_reader.offset != len(algorithm_id):
        raise SpkiError("algorithm parameters are present")
    if _parse_oid(oid_content) != OIDS[algorithm]:
        raise SpkiError(f"OID is not {oid_text(algorithm)}")
    if not bit_string or bit_string[0] != 0:
        raise SpkiError("public key BIT STRING is not byte-aligned")
    raw = bit_string[1:]
    if len(raw) != RAW_LENGTHS[algorithm]:
        raise SpkiError(
            f"{algorithm} SPKI payload {len(raw)} != {RAW_LENGTHS[algorithm]}"
        )
    if encode_spki(algorithm, raw) != der:
        raise SpkiError("SPKI re-encode is not identical")
    return raw
