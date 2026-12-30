"""NIST CAVP GCMVS, CAVS 14.0. Correctness tests, not certification.

https://csrc.nist.gov/CSRC/media/Projects/Cryptographic-Algorithm-Validation-Program/documents/mac/gcmtestvectors.zip
Archive SHA-256: f9fc479e134cde2980b3bb7cddbcb567b2cd96fd753835243ed067699f26a023
All sections with Keylen=256, IVlen=96, Taglen=128 in source order:
gcmEncryptExtIV256.rsp (E), then gcmDecrypt256.rsp (D or F for FAIL).
Colon-delimited: operation:Count:Key:IV:AAD:CT:PT:Tag; PT absent on FAIL.
PTlen and AADlen correspond to the ciphertext and AAD bit lengths.
"""

from collections import Counter
from pathlib import Path

import pytest
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROWS = Path(__file__).with_name("gcm256.txt").read_text("ascii").splitlines()


def test_corpus():
    assert Counter(row[0] for row in ROWS) == {"E": 375, "D": 184, "F": 191}
    assert len(set(ROWS)) == 750


@pytest.mark.parametrize("index", range(len(ROWS)))
def test_nist_gcm(index):
    op, count, *fields = ROWS[index].split(":")
    assert int(count) == index % 15
    key, iv, aad, ct, pt, tag = map(bytes.fromhex, fields)
    assert (len(key), len(iv), len(tag)) == (32, 12, 16)
    cipher = AESGCM(key)
    if op == "E":
        assert cipher.encrypt(iv, pt, aad) == ct + tag
    elif op == "D":
        assert cipher.decrypt(iv, ct + tag, aad) == pt
    else:
        assert op == "F" and not pt
        with pytest.raises(InvalidTag):
            cipher.decrypt(iv, ct + tag, aad)
