#!/usr/bin/env python3
"""Test-only Ed25519 + OpenSSH SSHSIG helper (R1 test harness).

Uses real Ed25519 (via the `cryptography` package available in the offline
test environment). Ephemeral keys are generated under the temporary test
directory and deleted when the test run finishes; no private key is packaged.

This module is a TEST DOUBLE for `ssh-keygen -Y sign/verify` because the local
offline shell has no ssh-keygen binary. It implements the SSHSIG wire format:
  signed_data = MAGIC || string(namespace) || string(reserved) ||
                string(hash_algorithm) || string(H(message))
  signature file = string(MAGIC) || uint32(1) || string(publickey) ||
                   string(namespace) || string(reserved) ||
                   string(hash_algorithm) || string(ssh-signature-blob)
"""
from __future__ import annotations

import base64
import hashlib
import json
import os
import struct
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

MAGIC = b"SSHSIG"
KEYTYPE = b"ssh-ed25519"


def _s(b: bytes) -> bytes:
    return struct.pack(">I", len(b)) + b


def _parse_s(data: bytes, off: int = 0):
    (n,) = struct.unpack(">I", data[off:off + 4])
    return data[off + 4:off + 4 + n], off + 4 + n


def ssh_pubkey_blob(pub: Ed25519PublicKey) -> bytes:
    raw = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return _s(KEYTYPE) + _s(raw)


def keygen(key_path: str) -> None:
    priv = Ed25519PrivateKey.generate()
    raw_priv = priv.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    pub = priv.public_key()
    with open(key_path, "w", encoding="utf-8") as fh:
        json.dump({"alg": "ssh-ed25519", "test_only": True, "private_raw_b64": base64.b64encode(raw_priv).decode()}, fh)
    os.chmod(key_path, 0o600)
    pub_path = key_path + ".pub"
    blob = ssh_pubkey_blob(pub)
    with open(pub_path, "w", encoding="utf-8") as fh:
        fh.write("ssh-ed25519 %s test-ephemeral\n" % base64.b64encode(blob).decode())


def allowed_signers_line(signer_id: str, pub_path: str) -> str:
    with open(pub_path, encoding="utf-8") as fh:
        parts = fh.read().split()
    return "%s %s %s\n" % (signer_id, parts[0], parts[1])


def load_priv(key_path: str) -> Ed25519PrivateKey:
    doc = json.load(open(key_path, encoding="utf-8"))
    return Ed25519PrivateKey.from_private_bytes(base64.b64decode(doc["private_raw_b64"]))


def sign_bytes(key_path: str, namespace: str, message: bytes, hashalg: str = "sha512") -> bytes:
    priv = load_priv(key_path)
    pub_blob = ssh_pubkey_blob(priv.public_key())
    digest = hashlib.sha512(message).digest() if hashalg == "sha512" else hashlib.sha256(message).digest()
    signed_data = MAGIC + _s(namespace.encode()) + _s(b"") + _s(hashalg.encode()) + _s(digest)
    sig = priv.sign(signed_data)
    sig_blob = _s(KEYTYPE) + _s(sig)
    return _s(MAGIC) + struct.pack(">I", 1) + _s(pub_blob) + _s(namespace.encode()) + _s(b"") + _s(hashalg.encode()) + _s(sig_blob)


def sign_file(key_path: str, namespace: str, file_path: str) -> str:
    with open(file_path, "rb") as fh:
        msg = fh.read()
    blob = sign_bytes(key_path, namespace, msg)
    sig_path = file_path + ".sig"
    with open(sig_path, "wb") as fh:
        fh.write(blob)
    return sig_path


def verify_file(allowed_signers: str, signer_id: str, namespace: str, sig_path: str, message: bytes) -> bool:
    blob = open(sig_path, "rb").read()
    magic, off = _parse_s(blob, 0)
    if magic != MAGIC:
        return False
    (version,) = struct.unpack(">I", blob[off:off + 4])
    off += 4
    if version != 1:
        return False
    pub_blob, off = _parse_s(blob, off)
    sig_ns, off = _parse_s(blob, off)
    reserved, off = _parse_s(blob, off)
    hashalg, off = _parse_s(blob, off)
    sig_blob, off = _parse_s(blob, off)
    if sig_ns.decode() != namespace:
        return False
    if hashalg not in (b"sha256", b"sha512"):
        return False
    # allowed_signers lookup
    key_ok = False
    for line in open(allowed_signers, encoding="utf-8").read().splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        sid, ktype, b64 = parts[0], parts[1], parts[2]
        if sid != signer_id or ktype != "ssh-ed25519":
            continue
        if base64.b64decode(b64) == pub_blob:
            key_ok = True
            break
    if not key_ok:
        return False
    # parse ssh signature blob
    inner_type, o2 = _parse_s(sig_blob, 0)
    inner_sig, _ = _parse_s(sig_blob, o2)
    if inner_type != KEYTYPE:
        return False
    # parse public key blob -> raw 32 bytes
    kt, o3 = _parse_s(pub_blob, 0)
    raw_pub, _ = _parse_s(pub_blob, o3)
    if kt != KEYTYPE:
        return False
    digest = hashlib.sha512(message).digest() if hashalg == b"sha512" else hashlib.sha256(message).digest()
    signed_data = MAGIC + _s(sig_ns) + _s(reserved) + _s(hashalg) + _s(digest)
    try:
        Ed25519PublicKey.from_public_bytes(raw_pub).verify(inner_sig, signed_data)
        return True
    except Exception:
        return False


def main_cli(argv):
    # -Y verify -f allowed_signers -I signer -n ns -s sigfile   (message on stdin)
    if len(argv) >= 2 and argv[0] == "-Y" and argv[1] == "verify":
        allowed = signer = ns = sig = None
        i = 2
        while i < len(argv):
            if argv[i] == "-f":
                allowed = argv[i + 1]; i += 2
            elif argv[i] == "-I":
                signer = argv[i + 1]; i += 2
            elif argv[i] == "-n":
                ns = argv[i + 1]; i += 2
            elif argv[i] == "-s":
                sig = argv[i + 1]; i += 2
            else:
                i += 1
        if not all([allowed, signer, ns, sig]):
            print("usage error", file=sys.stderr)
            return 2
        msg = sys.stdin.buffer.read()
        try:
            ok = verify_file(allowed, signer, ns, sig, msg)
        except Exception as exc:
            print("verify error: %s" % exc, file=sys.stderr)
            return 1
        if ok:
            print('Good "%s" signature for %s with ED25519 key (test double)' % (ns, signer), file=sys.stderr)
            return 0
        print('FAILED: signature verification failed (test double)', file=sys.stderr)
        return 1
    print("unsupported ssh-keygen test-double invocation: %r" % (argv,), file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main_cli(sys.argv[1:]))
