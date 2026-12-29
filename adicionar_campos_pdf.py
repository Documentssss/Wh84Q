#!/usr/bin/env python3
"""Adiciona campos de formulário a um PDF usando PyMuPDF."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def cor_rgb(valor, padrão):
    if valor is None:
        return tuple(padrão)
    if (
        not isinstance(valor, list)
        or len(valor) != 3
        or not all(isinstance(item, (int, float)) for item in valor)
    ):
        raise ValueError("cor inválida; use [r, g, b] com valores entre 0 e 1")
    return tuple(float(item) for item in valor)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Adiciona campos de formulário a um PDF sem campos."
    )
    parser.add_argument("entrada", type=Path, help="PDF original")
    parser.add_argument("saida", type=Path, help="PDF com os campos")
    parser.add_argument("config", type=Path, help="JSON com a posição dos campos")
    args = parser.parse_args()

    try:
        import fitz  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "PyMuPDF não está instalado. Execute: python -m pip install pymupdf"
        ) from exc

    if not args.entrada.is_file():
        raise SystemExit(f"PDF não encontrado: {args.entrada}")
    if not args.config.is_file():
        raise SystemExit(f"Configuração não encontrada: {args.config}")
    if args.entrada.resolve() == args.saida.resolve():
        raise SystemExit("Use um arquivo de saída diferente do PDF de entrada.")

    dados = json.loads(args.config.read_text(encoding="utf-8"))
    if not isinstance(dados, list):
        raise SystemExit("O JSON deve conter uma lista de campos.")

    documento = fitz.open(args.entrada)
    nomes_existentes = set()

    for indice, campo in enumerate(dados, start=1):
        if not isinstance(campo, dict):
            raise SystemExit(f"Campo {indice} deve ser um objeto JSON.")

        nome = campo.get("nome")
        pagina_numero = campo.get("pagina")
        retangulo = campo.get("rect")

        if not nome:
            raise SystemExit(f"Campo {indice}: informe 'nome'.")
        if nome in nomes_existentes:
            raise SystemExit(f"Nome de campo duplicado: {nome}")
        nomes_existentes.add(nome)

        if not isinstance(pagina_numero, int) or not (
            1 <= pagina_numero <= len(documento)
        ):
            raise SystemExit(
                f"Campo {nome}: 'pagina' deve estar entre 1 e {len(documento)}."
            )

        if (
            not isinstance(retangulo, list)
            or len(retangulo) != 4
            or not all(isinstance(item, (int, float)) for item in retangulo)
        ):
            raise SystemExit(
                f"Campo {nome}: 'rect' deve conter quatro números "
                "[x1, y1, x2, y2]."
            )

        pagina = documento[pagina_numero - 1]
        area = fitz.Rect(retangulo)
        if area.is_empty or not pagina.rect.contains(area):
            raise SystemExit(
                f"Campo {nome}: retângulo fora dos limites da página {pagina_numero}."
            )

        widget = fitz.Widget()
        widget.field_name = nome
        widget.field_label = campo.get("rotulo", nome)
        widget.rect = area

        tipo = str(campo.get("tipo", "texto")).lower()
        if tipo in {"texto", "text"}:
            widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
            widget.field_value = str(campo.get("valor", ""))
            widget.text_font = "Helv"
            widget.text_fontsize = float(campo.get("tamanho_fonte", 10))
            widget.text_color = cor_rgb(campo.get("cor_texto"), (0, 0, 0))
            if campo.get("multilinha"):
                widget.field_flags |= fitz.PDF_TX_FIELD_IS_MULTILINE
        elif tipo in {"checkbox", "caixa"}:
            widget.field_type = fitz.PDF_WIDGET_TYPE_CHECKBOX
            widget.field_value = bool(campo.get("valor", False))
        else:
            raise SystemExit(
                f"Campo {nome}: tipo não suportado '{tipo}'. Use 'texto' ou 'checkbox'."
            )

        widget.border_width = float(campo.get("largura_borda", 1))
        widget.border_color = cor_rgb(campo.get("cor_borda"), (0, 0, 0))
        widget.fill_color = cor_rgb(campo.get("cor_preenchimento"), (1, 1, 1))

        pagina.add_widget(widget)

    args.saida.parent.mkdir(parents=True, exist_ok=True)
    documento.save(args.saida, garbage=4, deflate=True)
    print(f"PDF com campos gerado: {args.saida}")


if __name__ == "__main__":
    main()
