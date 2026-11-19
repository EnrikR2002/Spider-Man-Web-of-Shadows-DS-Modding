"""Independent byte-scope verifier for an appended ARM9 autoload post-pass."""
import struct


def verify(old, new, *, allowed_offsets, payload):
    """Check old bytes, exact payload/padding and relocated trailing autoload table.

    Hook words, allocator pointer values, and resource counts are caller contracts.
    """
    trailer_size, alignment = 36, 0x1000
    if len(old) < trailer_size or len(new) < trailer_size:
        raise ValueError('Invalid autoload trailer size')
    old_end, new_end = len(old) - trailer_size, len(new) - trailer_size
    growth = new_end - old_end
    if growth <= 0 or growth % alignment:
        raise ValueError('Invalid allocation size')
    allowed = set(allowed_offsets)
    if any(not isinstance(i, int) or i < 0 or i >= old_end for i in allowed):
        raise ValueError('Invalid existing-byte allow-list')
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(old[:old_end], new[:old_end]))):
        raise ValueError('Unexpected existing ARM9 byte changed')
    if old[old_end:old_end+24] != new[new_end:new_end+24]:
        raise ValueError('Autoload trailer changed')
    before = struct.unpack_from('<3I', old, old_end+24)
    after = struct.unpack_from('<3I', new, new_end+24)
    if after != (before[0], before[1] + growth, before[2]):
        raise ValueError('Autoload table relocation changed')
    payload = bytes(payload)
    if len(payload) > growth or new[old_end:new_end] != payload + bytes(growth-len(payload)):
        raise ValueError('Unexpected code block or allocation padding')
    return growth
