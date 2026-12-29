#!/usr/bin/env python3
"""Lista e preenche campos de formulário de um PDF usando PyMuPDF."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Lista ou preenche campos de formulário de um PDF."
    )
    parser.add_argument("entrada", type=Path, help="PDF de entrada")
    parser.add_argument("saida", nargs="?", type=Path, help="PDF de saída")
    parser.add_argument(
        "--listar",
        action="store_true",
        help="Lista os campos encontrados no PDF e encerra.",
    )
    parser.add_argument(
        "--campo",
        action="append",
        default=[],
        metavar="NOME=VALOR",
        help="Valor para um campo. Pode ser repetido.",
    )
    parser.add_argument(
        "--json",
        type=Path,
        dest="json_path",
        help="Arquivo JSON com os nomes dos campos e valores.",
    )
    parser.add_argument(
        "--achatar",
        action="store_true",
        help="Remove a interatividade dos campos no PDF de saída.",
    )
    args = parser.parse_args()

    try:
        import fitz  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "PyMuPDF não está instalado. Execute: python -m pip install pymupdf"
        ) from exc

    if not args.entrada.is_file():
        raise SystemExit(f"PDF não encontrado: {args.entrada}")

    documento = fitz.open(args.entrada)

    campos = []
    for numero_pagina, pagina in enumerate(documento, start=1):
        for widget in pagina.widgets() or []:
            campos.append(
                {
                    "pagina": numero_pagina,
                    "nome": widget.field_name,
                    "tipo": widget.field_type_string,
                    "valor_atual": widget.field_value,
                }
            )

    if args.listar:
        print(json.dumps(campos, ensure_ascii=False, indent=2))
        return

    if args.saida is None:
        parser.error("informe o arquivo PDF de saída")

    valores = {}
    if args.json_path:
        dados = json.loads(args.json_path.read_text(encoding="utf-8"))
        if not isinstance(dados, dict):
            raise SystemExit("O arquivo JSON deve conter um objeto nome/valor.")
        valores.update(dados)

    for item in args.campo:
        if "=" not in item:
            raise SystemExit(f"Campo inválido: {item}. Use NOME=VALOR.")
        nome, valor = item.split("=", 1)
        valores[nome] = valor

    if not valores:
        raise SystemExit("Nenhum valor informado. Use --campo ou --json.")

    encontrados = set()
    for pagina in documento:
        for widget in pagina.widgets() or []:
            if widget.field_name in valores:
                widget.field_value = valores[widget.field_name]
                widget.update()
                encontrados.add(widget.field_name)

    ausentes = sorted(set(valores) - encontrados)
    if ausentes:
        raise SystemExit(
            "Campos não encontrados no PDF: " + ", ".join(map(str, ausentes))
        )

    if args.achatar:
        if not hasattr(documento, "bake"):
            raise SystemExit(
                "Esta versão do PyMuPDF não oferece --achatar. Atualize com: "
                "python -m pip install --upgrade pymupdf"
            )
        documento.bake(annots=True, widgets=True)

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    documento.save(args.saida, garbage=4, deflate=True)
    print(f"PDF gerado: {args.saida}")


if __name__ == "__main__":
    main()
