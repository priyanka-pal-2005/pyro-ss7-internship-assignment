"""TBCD encode/decode for IMSI values carried in MAP messages.

TBCD = Telephony Binary Coded Decimal: two digits per byte, the FIRST digit in
the LOW nibble and the SECOND digit in the HIGH nibble (nibbles swapped).
An odd number of digits is padded with filler 0xF in the high nibble of the
last byte.

Author: Priyanka Pal
"""

import re

FILLER = 0xF


def decode_tbcd(hex_string: str) -> str:
    """'00 01 01 21 43 65 87 F9' -> '001010123456789'"""
    cleaned = re.sub(r"[\s:_-]", "", hex_string)            # allow spaces / separators
    if cleaned.lower().startswith("0x"):
        cleaned = cleaned[2:]
    if not cleaned:
        raise ValueError("empty TBCD string")
    if len(cleaned) % 2:
        raise ValueError("TBCD hex string must have an even number of hex digits")
    if not re.fullmatch(r"[0-9A-Fa-f]+", cleaned):
        raise ValueError(f"not a valid hex string: {hex_string!r}")

    data = bytes.fromhex(cleaned)
    digits = []
    for pos, byte in enumerate(data):
        low, high = byte & 0x0F, byte >> 4                  # swap: low nibble is first
        is_last = pos == len(data) - 1
        for nibble, is_high in ((low, False), (high, True)):
            if nibble == FILLER:
                if is_last and is_high:                     # filler allowed only here
                    continue
                raise ValueError(f"unexpected filler F in byte {pos}")
            if nibble > 9:                                  # A-E = *, #, a, b, c (not in an IMSI)
                raise ValueError(f"non-digit nibble {nibble:X} in byte {pos}")
            digits.append(str(nibble))
    return "".join(digits)


def encode_tbcd(digits: str) -> str:
    """'001010123456789' -> '00 01 01 21 43 65 87 F9'"""
    digits = digits.strip()
    if not digits.isascii() or not digits.isdigit():
        raise ValueError("IMSI must contain only the digits 0-9")
    if len(digits) % 2:
        digits += "F"                                       # filler for odd length
    out = []
    for i in range(0, len(digits), 2):
        first, second = digits[i], digits[i + 1]
        low = int(first, 16)
        high = int(second, 16)
        out.append(f"{(high << 4) | low:02X}")              # second digit in high nibble
    return " ".join(out)


if __name__ == "__main__":
    sample_hex = "00 01 01 21 43 65 87 F9"
    sample_imsi = "001010123456789"
    assert decode_tbcd(sample_hex) == sample_imsi
    assert encode_tbcd(sample_imsi) == sample_hex
    assert decode_tbcd(encode_tbcd("12345678")) == "12345678"   # even length, no filler
    assert encode_tbcd("12345678") == "21 43 65 87"
    assert decode_tbcd("2143 6587") == "12345678"               # spacing is flexible
    for bad in ("00 0A", "F1 23", "ZZ", "123"):
        try:
            decode_tbcd(bad)
        except ValueError:
            pass
        else:
            raise AssertionError(f"{bad!r} should have been rejected")
    print("decode_tbcd:", decode_tbcd(sample_hex))
    print("encode_tbcd:", encode_tbcd(sample_imsi))
    print("All TBCD self-tests passed.")
