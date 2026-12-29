#!/usr/bin/env python3
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

import qrcode


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python gerar_qr.py URL_DA_RECEITA")

    url = sys.argv[1]
    nome_arquivo_url = unquote(Path(urlparse(url).path).name)

    match = re.fullmatch(
        r"Receita_([A-Za-z0-9]+)\.html",
        nome_arquivo_url,
        re.IGNORECASE,
    )
    if not match:
        raise SystemExit("Não foi possível extrair o código da URL.")

    codigo = match.group(1).upper()
    destino = Path(f"QRCode_{codigo}.png")

    qrcode.make(url).save(destino)
    print(f"QR Code salvo em: {destino.resolve()}")


if __name__ == "__main__":
    main()