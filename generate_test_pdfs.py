#!/usr/bin/env python3
"""
Запуск:
  python3 generate_test_pdfs.py --outdir test_data
"""

import argparse
import json
import os
from pathlib import Path

import pikepdf
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4


TEST_PASSWORDS = [
    "1234",
    "password",
    "qwerty",
    "admin123",
    "Secret42",
    "zzNotInDict99",
]

REVISIONS = {
    "R2": dict(R=2, V=1, key_len=40 // 8),
    "R3": dict(R=3, V=2, key_len=128 // 8),
    "R4": dict(R=4, V=4, key_len=128 // 8, aes=True),
}

OWNER_PASSWORD_SUFFIX = "-owner"


def make_plain_pdf(path: Path, text: str) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setFont("Helvetica", 14)
    c.drawString(72, 800, "Учебный документ для проверки парольной защиты PDF")
    c.drawString(72, 770, text)
    c.showPage()
    c.save()


def encrypt_pdf(src: Path, dst: Path, user_pwd: str, owner_pwd: str, rev_cfg: dict) -> None:
    with pikepdf.open(src) as pdf:
        if rev_cfg["R"] == 2:
            enc = pikepdf.Encryption(user=user_pwd, owner=owner_pwd, R=2, aes=False, metadata=False)
        elif rev_cfg["R"] == 3:
            enc = pikepdf.Encryption(user=user_pwd, owner=owner_pwd, R=3, aes=False, metadata=False)
        else:  # R4, AES-128
            enc = pikepdf.Encryption(user=user_pwd, owner=owner_pwd, R=4, aes=True)
        pdf.save(dst, encryption=enc)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outdir", default="test_data", help="каталог для результатов")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    plain_path = outdir / "_plain_source.pdf"
    make_plain_pdf(plain_path, "Содержимое используется только как заглушка для теста.")

    ground_truth = []
    for rev_name, rev_cfg in REVISIONS.items():
        for pwd in TEST_PASSWORDS:
            owner_pwd = pwd + OWNER_PASSWORD_SUFFIX
            fname = f"sample_{rev_name}_{pwd}.pdf".replace(" ", "_")
            dst = outdir / fname
            encrypt_pdf(plain_path, dst, user_pwd=pwd, owner_pwd=owner_pwd, rev_cfg=rev_cfg)
            ground_truth.append(
                {
                    "file": fname,
                    "revision": rev_name,
                    "R": rev_cfg["R"],
                    "V": rev_cfg["V"],
                    "user_password": pwd,
                    "owner_password": owner_pwd,
                }
            )
            print(f"[+] {fname:40s} R={rev_cfg['R']} user='{pwd}'")

    gt_path = outdir / "ground_truth.json"
    gt_path.write_text(json.dumps(ground_truth, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nГотово: {len(ground_truth)} файлов в {outdir}/")
    print(f"Эталонные ответы (НЕ использовать в чекере!): {gt_path}")


if __name__ == "__main__":
    main()
