"""Constroi o payload da pagina de sucesso de simulado pra POST /pages."""
from __future__ import annotations

import re

from src.lp_creator import (
    MESES_PT,
    get_area_para_form,  # nao usado aqui, mas pode ser util
    parse_data_hora,
    slugify,
    split_titulo,
)

TEMPLATE_TITULO_CONCURSO = "Simulados Finais TCE SC"
TEMPLATE_TITULO_CARGO_EDITAL = "Auditor Fiscal De Controle Externo - Pós Edital"
TEMPLATE_CARGO_H1 = "Gestor Governamental - Especialidade: Administrativa"
TEMPLATE_CARGOS_H2 = ["Administração", "Ciências Contábeis", "Ciências Da Computação", "Direito"]
TEMPLATE_REALIZACAO_A = "Realização: 16 de maio"
TEMPLATE_REALIZACAO_B = "Realização: 17 de maio"
TEMPLATE_HORA_APLIC = "Horário de Aplicação: 08:00"
TEMPLATE_HORA_CORR = "Horário de Correção: 14:00"
TEMPLATE_URL_SIMULADO = "https://www.estrategiaconcursos.com.br/blog/simulado-final-concurso-tce-sc-2026/"
TEMPLATE_URL_YOUTUBE = "https://www.youtube.com/playlist?list=PL70rxKg7qWNVHXNr51hfhG7MlLIkHrmdi"


def _detect_edital_status(titulo: str) -> str:
    """Detecta '... - Pós Edital' / 'Pré Edital' no titulo do briefing."""
    if re.search(r"P[óoò]s[\s\-]?Edital", titulo, re.IGNORECASE):
        return "Pós Edital"
    if re.search(r"Pr[éeè][\s\-]?Edital", titulo, re.IGNORECASE):
        return "Pré Edital"
    return ""


# Offsets do template TCE-SC pra cirurgia "reduzir 4 cards -> 1 card".
# Validados em 2026-05-29 contra sucesso-simulados-finais-tce-sc-...html.
# Se o template trocar, _reduzir_para_um_card detecta e retorna o html inalterado.
_CARDS_INICIO = 1842    # [et_pb_row column_structure="1_2,1_2" ...]
_CARDS_FIM = 43705      # fim do row 2 (apos Direito)
_COL1_INICIO = 2080     # [et_pb_column type="1_2" ...] da Administração
_COL1_FIM = 12418       # fim do [/et_pb_column] da Administração
_SENTINELA_INICIO = '[et_pb_row column_structure="1_2,1_2"'


def _reduzir_para_um_card(html: str, cargo: str, edital_status: str) -> str:
    """Substitui os 4 cards de cargo do template TCE-SC por 1 card unico.

    No template TCE-SC, ha 2 rows com 2 colunas cada, totalizando 4 cards.
    Quando o simulado tem 1 cargo (caso default hoje), faz sentido mostrar
    apenas 1. Cirurgia baseada em offsets fixos (validados acima).
    """
    if html[_CARDS_INICIO:_CARDS_INICIO + len(_SENTINELA_INICIO)] != _SENTINELA_INICIO:
        return html

    col1 = html[_COL1_INICIO:_COL1_FIM]
    col1 = col1.replace('type="1_2"', 'type="4_4"', 1)
    cargo_label = f"{cargo} - {edital_status}" if edital_status else cargo
    col1 = re.sub(r"<h2>\s*Administração\s*</h2>", f"<h2>{cargo_label}</h2>", col1)

    novo_row = (
        '[et_pb_row _builder_version="4.27.6" width="85%" max_width="1001px" '
        'custom_padding="3px||31px|||" locked="off" global_colors_info="{}"]'
        + col1
        + '[/et_pb_row]'
    )
    return html[:_CARDS_INICIO] + novo_row + html[_CARDS_FIM:]


def render_sucesso_content(
    template_raw: str,
    *,
    concurso: str,
    cargo: str,
    edital_status: str,
    date_iso: str,
    dia: int,
    mes_nome: str,
    hora_aplic: int,
    hora_corr: int,
    link_artigo: str | None,
    link_youtube: str | None,
) -> str:
    """Substitui as variaveis do template sucesso TCE-SC.

    MVP: todos os 4 sub-cards ficam com o mesmo cargo (limitacao temporaria,
    sera resolvida na fase de cards matriz / multi-cargo).
    Botao ASSISTIR CORRECAO usa link_youtube (Link Transmissao do card) quando
    disponivel — caso 1 cargo. No multi-cargo sera a playlist (Pass 2). Cai pra
    '#' se vazio.
    Botao ACESSAR SIMULADO usa link_artigo do briefing quando disponivel.
    """
    out = template_raw

    cargo_label = cargo or "Cargo"

    # IMPORTANTE: a cirurgia de offsets fixos precisa rodar no template PRISTINO,
    # antes de qualquer .replace() que altere o tamanho da string (ex: o titulo do
    # concurso, que fica ANTES da sentinela em offset 1712). Se rodar depois, os
    # offsets desalinham, a sentinela nao bate e a reducao falha silenciosamente.
    out = _reduzir_para_um_card(out, cargo_label, edital_status)

    novo_concurso = f"Simulado {concurso}" if concurso else "Simulado"
    out = out.replace(TEMPLATE_TITULO_CONCURSO, novo_concurso)

    nova_linha2 = f"{cargo_label} - {edital_status}" if edital_status else cargo_label
    out = out.replace(TEMPLATE_TITULO_CARGO_EDITAL, nova_linha2)

    out = out.replace(TEMPLATE_CARGO_H1, cargo_label)

    realizacao_str = f"Realização: {dia:02d} de {mes_nome}"
    out = out.replace(TEMPLATE_REALIZACAO_A, realizacao_str)
    out = out.replace(TEMPLATE_REALIZACAO_B, realizacao_str)
    out = out.replace(TEMPLATE_HORA_APLIC, f"Horário de Aplicação: {hora_aplic:02d}:00")
    out = out.replace(TEMPLATE_HORA_CORR, f"Horário de Correção: {hora_corr:02d}:00")

    out = out.replace(TEMPLATE_URL_SIMULADO, link_artigo or "#")
    out = out.replace(TEMPLATE_URL_YOUTUBE, link_youtube or "#")

    return out


def build_sucesso_payload(card: dict, briefing: dict, template_raw: str, lp_slug: str) -> dict:
    titulo = briefing.get("titulo_evento") or ""
    concurso, cargo = split_titulo(titulo)
    edital_status = _detect_edital_status(titulo)
    date_iso, hora_aplic, hora_corr = parse_data_hora(briefing.get("data_hora_evento"))
    if not date_iso:
        raise ValueError("Nao consegui parsear data do briefing")
    dia, mes = int(date_iso[8:10]), int(date_iso[5:7])
    mes_nome = MESES_PT[mes]

    content = render_sucesso_content(
        template_raw,
        concurso=concurso,
        cargo=cargo,
        edital_status=edital_status,
        date_iso=date_iso,
        dia=dia,
        mes_nome=mes_nome,
        hora_aplic=hora_aplic,
        hora_corr=hora_corr,
        link_artigo=briefing.get("link_artigo_simulado") or briefing.get("link_artigo"),
        link_youtube=briefing.get("link_transmissao"),
    )

    sucesso_slug = f"sucesso-{lp_slug}"
    title = f"Sucesso - {titulo}"

    return {
        "title": title,
        "slug": sucesso_slug,
        "status": "draft",
        "content": content,
        "meta": {"_et_pb_use_builder": "on"},
        "_internals": {
            "concurso": concurso,
            "cargo": cargo,
            "edital_status": edital_status,
            "date_iso": date_iso,
            "dia": dia,
            "mes_nome": mes_nome,
            "hora_aplic": hora_aplic,
            "hora_corr": hora_corr,
            "link_artigo": briefing.get("link_artigo_simulado") or briefing.get("link_artigo"),
        },
    }
