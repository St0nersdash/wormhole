#!/usr/bin/env python3
import argparse
import hashlib
import struct
import sys
import time

try:
    from Crypto.Hash import RIPEMD160
except ImportError:
    RIPEMD160 = None


def sha256d(data: bytes) -> bytes:
    return hashlib.sha256(hashlib.sha256(data).digest()).digest()


def hash160(data: bytes) -> bytes:
    h = hashlib.sha256(data).digest()
    if RIPEMD160 is not None:
        return RIPEMD160.new(h).digest()
    return hashlib.new("ripemd160", h).digest()


def encode_varint(n: int) -> bytes:
    if n < 0xFD:
        return struct.pack("<B", n)
    if n <= 0xFFFF:
        return struct.pack("<BH", 0xFD, n)
    if n <= 0xFFFFFFFF:
        return struct.pack("<BI", 0xFE, n)
    return struct.pack("<BQ", 0xFF, n)


def encode_pushdata(data: bytes) -> bytes:
    length = len(data)
    if length < 0x4C:
        return struct.pack("<B", length) + data
    if length <= 0xFF:
        return struct.pack("<BB", 0x4C, length) + data
    if length <= 0xFFFF:
        return struct.pack("<BH", 0x4D, length) + data
    return struct.pack("<BI", 0x4E, length) + data


def bits_to_target(bits: int) -> int:
    exponent = bits >> 24
    mantissa = bits & 0x007FFFFF
    if exponent <= 3:
        return mantissa >> (8 * (3 - exponent))
    return mantissa << (8 * (exponent - 3))


def build_coinbase_tx(timestamp_str: str, reward_satoshis: int = 50 * 10**8, version: int = 1) -> bytes:
    msg_bytes = timestamp_str.encode("utf-8")
    # BIP34/genesis-style scriptSig: push 4-byte height/extra + push timestamp string
    script_sig = encode_pushdata(b"\x04\xff\xff\x00\x1d\x01\x04") + encode_pushdata(msg_bytes)

    # Dummy uncompressed-style 65-byte pubkey -> P2PK scriptPubKey
    dummy_pubkey = b"\x04" + (b"\x11" * 64)
    pubkey_hash = hash160(dummy_pubkey)
    script_pubkey = b"\x76\xa9\x14" + pubkey_hash + b"\x88\xac"

    tx_in = (
        (b"\x00" * 32)                     # prev txid (null for coinbase)
        + struct.pack("<I", 0xFFFFFFFF)     # prev vout index
        + encode_varint(len(script_sig))
        + script_sig
        + struct.pack("<I", 0xFFFFFFFF)     # sequence
    )

    tx_out = (
        struct.pack("<Q", reward_satoshis)
        + encode_varint(len(script_pubkey))
        + script_pubkey
    )

    return (
        struct.pack("<i", version)
        + encode_varint(1)
        + tx_in
        + encode_varint(1)
        + tx_out
        + struct.pack("<I", 0)              # locktime
    )


def mine_genesis(timestamp_str: str, start_nonce: int, ntime: int, nbits: int, version: int = 1):
    target = bits_to_target(nbits)
    coinbase = build_coinbase_tx(timestamp_str, version=version)
    merkle_root = sha256d(coinbase)  # Single tx -> merkle root == coinbase txid
    prev_block_hash = b"\x00" * 32

    nonce = start_nonce & 0xFFFFFFFF
    start_time = time.time()
    checked = 0

    while True:
        header = (
            struct.pack("<i", version)
            + prev_block_hash
            + merkle_root
            + struct.pack("<III", ntime, nbits, nonce)
        )
        block_hash = sha256d(header)
        checked += 1

        # Little-endian numeric comparison against PoW target
        if int.from_bytes(block_hash, "little") <= target:
            elapsed = max(time.time() - start_time, 1e-6)
            return {
                "nonce": nonce,
                "ntime": ntime,
                "nbits": f"0x{nbits:08x}",
                "merkle_root_be": merkle_root[::-1].hex(),
                "block_hash_be": block_hash[::-1].hex(),
                "hashes_checked": checked,
                "elapsed_sec": round(elapsed, 2),
            }

        nonce = (nonce + 1) & 0xFFFFFFFF
        if checked % 500_000 == 0:
            elapsed = max(time.time() - start_time, 1e-6)
            rate = checked / elapsed
            print(f"Checked {checked:,} nonces ({rate:,.0f} H/s)...", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description="Mine a custom Bitcoin-style genesis block.")
    parser.add_argument("-z", "--timestamp", required=True, help="Coinbase timestamp string")
    parser.add_argument("-n", "--nonce", type=int, default=0, help="Starting nonce")
    parser.add_argument("-t", "--time", type=int, default=int(time.time()), help="Unix epoch timestamp")
    parser.add_argument("-b", "--bits", type=lambda x: int(x, 0), default=0x1D00FFFF, help="Compact target (nBits)")
    parser.add_argument("-v", "--version", type=int, default=1, help="Block version")
    args = parser.parse_args()

    result = mine_genesis(args.timestamp, args.nonce, args.time, args.bits, args.version)
    for k, v in result.items():
        print(f"{k}: {v}")


if __name__ == "__main__":
    main()
