"""Synthetic corruption checks for the independent autoload verifier."""
import struct
import unittest
from tools import postpass_scope


class ScopeTests(unittest.TestCase):
    def test_unlisted_existing_allocation_trailer_and_table_corruption(self):
        old = b'\x00' * 64 + b'\x23' * 24 + struct.pack('<3I', 1, 2, 3)
        new = bytearray(old[:64] + b'code' + bytes(4092) + old[64:88] + struct.pack('<3I', 1, 4098, 3))
        self.assertEqual(postpass_scope.verify(old, new, allowed_offsets={1}, payload=b'code'), 4096)
        for offset in (2, 64, 70, 4160, 4188):
            damaged = bytearray(new)
            damaged[offset] ^= 1
            with self.assertRaises(ValueError, msg=f'offset {offset}'):
                postpass_scope.verify(old, damaged, allowed_offsets={1}, payload=b'code')
        new[1] = 4
        self.assertEqual(postpass_scope.verify(old, new, allowed_offsets={1}, payload=b'code'), 4096)
        with self.assertRaises(ValueError):
            postpass_scope.verify(old, new, allowed_offsets={99999}, payload=b'code')
