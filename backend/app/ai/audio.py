"""Pure-Python server-side audio container sniffing & duration validation.

Supports zero-dependency inspection for:
  * WAV  (RIFF/WAVE via stdlib `wave`, requires nframes > 0)
  * FLAC (STREAMINFO metadata block, requires total_samples > 0)
  * OGG  (Vorbis & Opus granule scan — ignores BOS header page & negative granules)
  * MP3  (ID3v2 skip + strict MPEG frame validation + Xing/Info/VBRI or CBR estimate)
  * MP4 / M4A (`moov` -> `mvhd` v0/v1 box parser; duration==0 treated as unverified)
  * WebM / Matroska (EBML `Segment` -> `Info` -> `TimecodeScale` & `Duration`)
  * ADTS AAC (strict frame-header verification; container duration unverified)

Hardened (SR-03):
  * Never misclassifies arbitrary `0xFF 0xE0` garbage bytes as MP3.
  * Never reports unknown/streaming durations (0.0s fragmented MP4, OGG BOS-only,
    negative granule, zero-sample FLAC, streaming WebM) as `duration_verified=True`.

Privacy invariant: inspects container headers in RAM only; never writes audio
to disk or logs audio bytes.
"""

from __future__ import annotations

import io
import struct
import wave
from dataclasses import dataclass

_MP3_BITRATES_V1_L1 = (0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448, 0)
_MP3_BITRATES_V1_L2 = (0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384, 0)
_MP3_BITRATES_V1_L3 = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
_MP3_BITRATES_V2_L1 = (0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256, 0)
_MP3_BITRATES_V2_L23 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
_MP3_SAMPLE_RATES = {
    3: (44100, 48000, 32000),  # MPEG 1
    2: (22050, 24000, 16000),  # MPEG 2
    0: (11025, 12000, 8000),   # MPEG 2.5
}

_MP4_BRAND_PREFIXES = (b"isom", b"iso2", b"mp41", b"mp42", b"M4A ", b"M4B ", b"qt  ", b"3gp", b"dash")


@dataclass(frozen=True)
class AudioInspection:
    detected_format: str | None  # wav, flac, ogg, mp3, mp4, webm, aac, or None
    duration_seconds: float | None = None
    duration_verified: bool = False


def _skip_id3v2(data: bytes) -> int:
    if len(data) >= 10 and data[:3] == b"ID3":
        # Synchsafe 28-bit integer
        if any(b & 0x80 for b in data[6:10]):
            return 0
        size = (
            ((data[6] & 0x7F) << 21)
            | ((data[7] & 0x7F) << 14)
            | ((data[8] & 0x7F) << 7)
            | (data[9] & 0x7F)
        )
        return min(len(data), 10 + size)
    return 0


def _parse_mpeg_header(data: bytes, pos: int) -> tuple[int, int, int, int, int, int] | None:
    """Validate and decode a 4-byte MPEG Audio frame header at `pos`.

    Returns (version_id, layer, bitrate_kbps, sample_rate, channel_mode, frame_len) or None.
    """
    if pos + 4 > len(data):
        return None
    if data[pos] != 0xFF or (data[pos + 1] & 0xE0) != 0xE0:
        return None
    hdr = struct.unpack_from(">I", data, pos)[0]
    version_id = (hdr >> 19) & 0x3
    layer = (hdr >> 17) & 0x3  # 3=Layer I, 2=Layer II, 1=Layer III
    bitrate_idx = (hdr >> 12) & 0xF
    sr_idx = (hdr >> 10) & 0x3
    padding = (hdr >> 9) & 0x1
    channel_mode = (hdr >> 6) & 0x3
    if version_id == 1 or layer == 0 or bitrate_idx in (0, 15) or sr_idx == 3:
        return None
    sr_table = _MP3_SAMPLE_RATES.get(version_id)
    if not sr_table:
        return None
    sample_rate = sr_table[sr_idx]
    if version_id == 3:
        if layer == 3:
            bitrate_kbps = _MP3_BITRATES_V1_L1[bitrate_idx]
        elif layer == 2:
            bitrate_kbps = _MP3_BITRATES_V1_L2[bitrate_idx]
        else:
            bitrate_kbps = _MP3_BITRATES_V1_L3[bitrate_idx]
    else:
        bitrate_kbps = _MP3_BITRATES_V2_L1[bitrate_idx] if layer == 3 else _MP3_BITRATES_V2_L23[bitrate_idx]
    if bitrate_kbps <= 0 or sample_rate <= 0:
        return None
    if layer == 3:
        frame_len = (12 * bitrate_kbps * 1000 // sample_rate + padding) * 4
    elif layer == 1 and version_id != 3:
        frame_len = 72 * bitrate_kbps * 1000 // sample_rate + padding
    else:
        frame_len = 144 * bitrate_kbps * 1000 // sample_rate + padding
    if frame_len < 24:
        return None
    return version_id, layer, bitrate_kbps, sample_rate, channel_mode, frame_len


def _has_valid_adts_aac(data: bytes) -> bool:
    if len(data) < 7:
        return False
    if data[0] != 0xFF or (data[1] & 0xF6) != 0xF0:
        return False
    sr_idx = (data[2] >> 2) & 0xF
    if sr_idx >= 13:  # 13, 14, 15 reserved
        return False
    frame_len = ((data[3] & 0x3) << 11) | (data[4] << 3) | ((data[5] >> 5) & 0x7)
    return frame_len >= 7


def _has_valid_mp3_structure(data: bytes) -> bool:
    start = _skip_id3v2(data)
    if data[:3] == b"ID3" and start == 0:
        return False
    limit = min(len(data) - 4, start + 4096)
    pos = start
    while pos <= limit:
        parsed = _parse_mpeg_header(data, pos)
        if parsed is not None:
            return True
        pos += 1
    return False


def detect_audio_format(data: bytes) -> str | None:
    """Detect supported audio container from strict magic bytes / frame headers."""
    if len(data) < 12:
        return None
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:4] == b"fLaC":
        return "flac"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if data[4:8] == b"ftyp" and any(data[8:12].startswith(p[: len(data[8:12])]) for p in _MP4_BRAND_PREFIXES):
        return "mp4"
    if _has_valid_adts_aac(data):
        return "aac"
    if data[:3] == b"ID3" or (data[0] == 0xFF and (data[1] & 0xE0) == 0xE0):
        return "mp3" if _has_valid_mp3_structure(data) else None
    return None


def _wav_duration(data: bytes) -> float | None:
    try:
        with wave.open(io.BytesIO(data), "rb") as wf:
            rate = wf.getframerate()
            frames = wf.getnframes()
            if rate <= 0 or frames <= 0:
                return None
            return frames / float(rate)
    except Exception:
        return None


def _flac_duration(data: bytes) -> float | None:
    """Parse FLAC STREAMINFO block (first metadata block)."""
    if len(data) < 42 or data[:4] != b"fLaC":
        return None
    try:
        block_type = data[4] & 0x7F
        block_len = int.from_bytes(data[5:8], "big")
        if block_type != 0 or block_len < 34:
            return None
        streaminfo = data[8:42]
        packed = int.from_bytes(streaminfo[10:18], "big")
        sample_rate = (packed >> 44) & 0xFFFFF
        total_samples = packed & 0xFFFFFFFFF
        if sample_rate <= 0 or total_samples <= 0:
            return None
        return total_samples / float(sample_rate)
    except Exception:
        return None


def _ogg_duration(data: bytes) -> float | None:
    """Parse OGG Vorbis/Opus sample rate and final non-BOS granule position."""
    if len(data) < 28 or data[:4] != b"OggS":
        return None
    try:
        sample_rate: int | None = None
        pre_skip = 0
        seg_count = data[26]
        body_start = 27 + seg_count
        if body_start + 16 > len(data):
            return None
        header = data[body_start : body_start + 64]
        if header.startswith(b"OpusHead") and len(header) >= 12:
            sample_rate = 48000
            pre_skip = struct.unpack_from("<H", header, 10)[0]
        elif header.startswith(b"\x01vorbis") and len(header) >= 16:
            sample_rate = struct.unpack_from("<I", header, 12)[0]
        if not sample_rate or sample_rate <= 0:
            return None

        tail_offset = max(0, len(data) - 65536)
        pos = data.rfind(b"OggS", tail_offset)
        while pos >= 0:
            if pos + 27 <= len(data) and data[pos + 4] == 0:  # version 0
                header_type = data[pos + 5]
                granule = struct.unpack_from("<q", data, pos + 6)[0]
                page_seq = struct.unpack_from("<I", data, pos + 18)[0]
                is_bos = bool(header_type & 0x02) or page_seq == 0
                # SR-03: ignore BOS header pages & negative/zero granules so unknown duration isn't claimed as 0.0s.
                if not is_bos and granule > 0:
                    effective_samples = max(0, granule - pre_skip)
                    if effective_samples > 0:
                        return effective_samples / float(sample_rate)
            if pos == 0:
                break
            pos = data.rfind(b"OggS", tail_offset, pos)
        return None
    except Exception:
        return None


def _mp4_find_mvhd(data: bytes, start: int, end: int, depth: int = 0) -> float | None:
    if depth > 4:
        return None
    pos = start
    while pos + 8 <= end:
        size = struct.unpack_from(">I", data, pos)[0]
        box_type = data[pos + 4 : pos + 8]
        header_len = 8
        if size == 1:
            if pos + 16 > end:
                return None
            size = struct.unpack_from(">Q", data, pos + 8)[0]
            header_len = 16
        elif size == 0:
            size = end - pos
        if size < header_len or pos + size > end:
            return None

        body_start = pos + header_len
        body_end = pos + size

        if box_type == b"mvhd":
            if body_start + 20 > body_end:
                return None
            version = data[body_start]
            if version == 0:
                timescale, duration = struct.unpack_from(">II", data, body_start + 12)
            elif version == 1 and body_start + 32 <= body_end:
                timescale, duration = struct.unpack_from(">IQ", data, body_start + 20)
            else:
                return None
            # SR-03: fragmented MP4 sets mvhd.duration == 0 (actual duration lives in moof/trun).
            if timescale > 0 and duration > 0:
                return duration / float(timescale)
            return None

        if box_type == b"moov":
            found = _mp4_find_mvhd(data, body_start, body_end, depth + 1)
            if found is not None:
                return found

        pos += size
    return None


def _mp4_duration(data: bytes) -> float | None:
    try:
        return _mp4_find_mvhd(data, 0, len(data))
    except Exception:
        return None


def _mp3_duration(data: bytes) -> float | None:
    """Parse first valid MPEG audio frame header (Xing/Info/VBRI VBR or CBR fallback)."""
    try:
        start = _skip_id3v2(data)
        if len(data) - start < 4:
            return None
        limit = min(len(data) - 4, start + 4096)
        pos = start
        while pos <= limit:
            parsed = _parse_mpeg_header(data, pos)
            if parsed is not None:
                version_id, layer, bitrate_kbps, sample_rate, channel_mode, _frame_len = parsed
                samples_per_frame = 1152 if version_id == 3 else (384 if layer == 3 else 576)

                if layer == 1:
                    if version_id == 3:
                        side_info = 17 if channel_mode == 3 else 32
                    else:
                        side_info = 9 if channel_mode == 3 else 17
                    xing_pos = pos + 4 + side_info
                    if xing_pos + 12 <= len(data) and data[xing_pos : xing_pos + 4] in (b"Xing", b"Info"):
                        flags = struct.unpack_from(">I", data, xing_pos + 4)[0]
                        if flags & 0x1:
                            total_frames = struct.unpack_from(">I", data, xing_pos + 8)[0]
                            if total_frames > 0:
                                return (total_frames * samples_per_frame) / float(sample_rate)

                    vbri_pos = pos + 4 + 32
                    if vbri_pos + 18 <= len(data) and data[vbri_pos : vbri_pos + 4] == b"VBRI":
                        total_frames = struct.unpack_from(">I", data, vbri_pos + 14)[0]
                        if total_frames > 0:
                            return (total_frames * samples_per_frame) / float(sample_rate)

                if bitrate_kbps > 0:
                    payload_bytes = max(0, len(data) - pos)
                    dur = (payload_bytes * 8.0) / (bitrate_kbps * 1000.0)
                    return dur if dur > 0 else None
            pos += 1
        return None
    except Exception:
        return None


def _read_ebml_id(data: bytes, pos: int, end: int) -> tuple[int, int] | None:
    if pos >= end:
        return None
    first = data[pos]
    for length in range(1, 5):
        mask = 0x80 >> (length - 1)
        if first & mask:
            if pos + length > end:
                return None
            return int.from_bytes(data[pos : pos + length], "big"), pos + length
    return None


def _read_ebml_vint_size(data: bytes, pos: int, end: int) -> tuple[int | None, int] | None:
    if pos >= end:
        return None
    first = data[pos]
    for length in range(1, 9):
        mask = 0x80 >> (length - 1)
        if first & mask:
            if pos + length > end:
                return None
            raw = bytearray(data[pos : pos + length])
            raw[0] &= mask - 1
            val = int.from_bytes(raw, "big")
            if val == (1 << (7 * length)) - 1:
                return None, pos + length
            return val, pos + length
    return None


def _webm_duration(data: bytes) -> float | None:
    """Parse EBML Segment -> Info -> TimecodeScale & Duration (when muxed)."""
    if len(data) < 16 or data[:4] != b"\x1a\x45\xdf\xa3":
        return None
    try:
        end = len(data)
        pos = 0
        while pos < end:
            el = _read_ebml_id(data, pos, end)
            if el is None:
                return None
            el_id, p2 = el
            sz = _read_ebml_vint_size(data, p2, end)
            if sz is None:
                return None
            el_size, body_start = sz
            body_end = end if el_size is None else min(end, body_start + el_size)

            if el_id == 0x18538067:  # Segment
                spos = body_start
                while spos < body_end:
                    sub = _read_ebml_id(data, spos, body_end)
                    if sub is None:
                        return None
                    sub_id, sp2 = sub
                    ssz = _read_ebml_vint_size(data, sp2, body_end)
                    if ssz is None:
                        return None
                    sub_size, sbody = ssz
                    sbody_end = body_end if sub_size is None else min(body_end, sbody + sub_size)

                    if sub_id == 0x1549A966:  # Info
                        timecode_scale = 1_000_000
                        duration_units: float | None = None
                        ipos = sbody
                        while ipos < sbody_end:
                            iel = _read_ebml_id(data, ipos, sbody_end)
                            if iel is None:
                                break
                            iel_id, ip2 = iel
                            isz = _read_ebml_vint_size(data, ip2, sbody_end)
                            if isz is None:
                                break
                            iel_size, ibody = isz
                            if iel_size is None or ibody + iel_size > sbody_end:
                                break
                            payload = data[ibody : ibody + iel_size]
                            if iel_id == 0x2AD7B1 and 1 <= len(payload) <= 8:
                                timecode_scale = int.from_bytes(payload, "big")
                            elif iel_id == 0x4489:
                                if len(payload) == 4:
                                    duration_units = struct.unpack(">f", payload)[0]
                                elif len(payload) == 8:
                                    duration_units = struct.unpack(">d", payload)[0]
                            ipos = ibody + iel_size
                        if duration_units is not None and duration_units > 0 and timecode_scale > 0:
                            return (duration_units * timecode_scale) / 1_000_000_000.0
                        return None

                    if sub_size is None:
                        break
                    spos = sbody_end
                return None

            if el_size is None:
                return None
            pos = body_end
        return None
    except Exception:
        return None


def inspect_audio(data: bytes) -> AudioInspection:
    """Sniff audio format from strict signatures and inspect duration server-side."""
    fmt = detect_audio_format(data)
    if fmt is None:
        return AudioInspection(detected_format=None, duration_seconds=None, duration_verified=False)

    duration: float | None = None
    if fmt == "wav":
        duration = _wav_duration(data)
    elif fmt == "flac":
        duration = _flac_duration(data)
    elif fmt == "ogg":
        duration = _ogg_duration(data)
    elif fmt == "mp4":
        duration = _mp4_duration(data)
    elif fmt == "mp3":
        duration = _mp3_duration(data)
    elif fmt == "webm":
        duration = _webm_duration(data)

    if duration is not None and duration > 0:
        return AudioInspection(detected_format=fmt, duration_seconds=duration, duration_verified=True)
    return AudioInspection(detected_format=fmt, duration_seconds=None, duration_verified=False)
