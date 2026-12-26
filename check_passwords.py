#!/usr/bin/env python3
"""
Запуск:
  python3 check_passwords.py --pdf test_data/sample_R2_password.pdf --wordlist wordlist.txt
  python3 check_passwords.py --dir test_data --wordlist wordlist.txt
"""

import argparse
import hashlib
import struct
import time
from pathlib import Path

import pypdf

# Таблица дополнения пароля (Algorithm 2, шаг a) - фиксированная строка из спецификации
PAD = bytes(
    [
        0x28, 0xBF, 0x4E, 0x5E, 0x4E, 0x75, 0x8A, 0x41,
        0x64, 0x00, 0x4E, 0x56, 0xFF, 0xFA, 0x01, 0x08,
        0x2E, 0x2E, 0x00, 0xB6, 0xD0, 0x68, 0x3E, 0x80,
        0x2F, 0x0C, 0xA9, 0xFE, 0x64, 0x53, 0x69, 0x7A,
    ]
)


def pad_password(password: bytes) -> bytes:
    password = password[:32]
    return password + PAD[: 32 - len(password)]


def rc4(key: bytes, data: bytes) -> bytes:
    S = list(range(256))
    j = 0
    klen = len(key)
    for i in range(256):
        j = (j + S[i] + key[i % klen]) % 256
        S[i], S[j] = S[j], S[i]
    out = bytearray(len(data))
    i = j = 0
    for n, byte in enumerate(data):
        i = (i + 1) % 256
        j = (j + S[i]) % 256
        S[i], S[j] = S[j], S[i]
        out[n] = byte ^ S[(S[i] + S[j]) % 256]
    return bytes(out)


def compute_encryption_key(password: bytes, O: bytes, P: int, ID0: bytes,
                            R: int, key_len_bytes: int,
                            encrypt_metadata: bool = True) -> bytes:
    h = hashlib.md5()
    h.update(pad_password(password))
    h.update(O[:32])
    h.update(struct.pack("<i", P))          # P как 4 байта little-endian
    h.update(ID0)
    if R >= 4 and not encrypt_metadata:
        h.update(b"\xff\xff\xff\xff")
    digest = h.digest()
    if R >= 3:
        for _ in range(50):
            digest = hashlib.md5(digest[:key_len_bytes]).digest()
    return digest[:key_len_bytes]


def compute_U_r2(key: bytes) -> bytes:
    return rc4(key, PAD)


def compute_U_r34(key: bytes, ID0: bytes) -> bytes:
    h = hashlib.md5()
    h.update(PAD)
    h.update(ID0)
    digest = h.digest()
    result = rc4(key, digest)
    for i in range(1, 20):
        xored_key = bytes(b ^ i for b in key)
        result = rc4(xored_key, result)
    return result  # сверяются только первые 16 байт из 32


def check_user_password(password: str, O: bytes, U: bytes, P: int, ID0: bytes,
                         R: int, key_len_bytes: int) -> bool:
    key = compute_encryption_key(password.encode("latin-1", "replace"), O, P, ID0, R, key_len_bytes)
    if R == 2:
        candidate_U = compute_U_r2(key)
        return candidate_U == U
    else:
        candidate_U = compute_U_r34(key, ID0)
        return candidate_U[:16] == U[:16]


def extract_encrypt_params(pdf_path: Path) -> dict:
    reader = pypdf.PdfReader(str(pdf_path))
    enc = reader.trailer["/Encrypt"].get_object()
    doc_id = reader.trailer["/ID"][0].original_bytes

    def as_bytes(v):
        return v.original_bytes

    return {
        "O": as_bytes(enc["/O"]),
        "U": as_bytes(enc["/U"]),
        "P": int(enc["/P"]),
        "ID0": doc_id,
        "R": int(enc["/R"]),
        "V": int(enc.get("/V", 1)),
        "length_bits": int(enc.get("/Length", 40)),
    }


def crack_file(pdf_path: Path, wordlist: list[str]) -> dict:
    params = extract_encrypt_params(pdf_path)
    key_len_bytes = params["length_bits"] // 8

    t0 = time.perf_counter()
    found = None
    tried = 0
    for candidate in wordlist:
        tried += 1
        if check_user_password(candidate, params["O"], params["U"], params["P"],
                                params["ID0"], params["R"], key_len_bytes):
            found = candidate
            break
    elapsed = time.perf_counter() - t0

    return {
        "file": pdf_path.name,
        "R": params["R"],
        "V": params["V"],
        "key_len_bits": params["length_bits"],
        "found_password": found,
        "attempts": tried,
        "elapsed_sec": elapsed,
        "attempts_per_sec": tried / elapsed if elapsed > 0 else float("inf"),
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pdf", type=Path, help="один PDF-файл для проверки")
    ap.add_argument("--dir", type=Path, help="каталог с *.pdf для пакетной проверки")
    ap.add_argument("--wordlist", type=Path, required=True, help="файл со списком паролей-кандидатов")
    args = ap.parse_args()

    wordlist = [w.rstrip("\n") for w in args.wordlist.read_text(encoding="utf-8").splitlines() if w.strip()]

    files = []
    if args.pdf:
        files.append(args.pdf)
    if args.dir:
        files.extend(sorted(args.dir.glob("sample_*.pdf")))
    if not files:
        ap.error("укажите --pdf или --dir")

    results = []
    for f in files:
        try:
            res = crack_file(f, wordlist)
        except Exception as exc:  # noqa: BLE001
            res = {"file": f.name, "error": str(exc)}
        results.append(res)
        if "error" in res:
            status = f"ОШИБКА: {res['error']}"
        else:
            status = res["found_password"] if res["found_password"] else "НЕ НАЙДЕН"
        print(f"{res['file']:35s} R={res.get('R','?')}  -> {status}   "
              f"({res.get('attempts','?')} попыток, {res.get('elapsed_sec',0):.4f} с)")

    import json
    Path("check_results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\nПодробные результаты сохранены в check_results.json")


if __name__ == "__main__":
    main()
