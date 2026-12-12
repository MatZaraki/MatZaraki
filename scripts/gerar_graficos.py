"""Gera os gráficos do README do perfil a partir dos dados públicos do GitHub.

Roda sozinho toda semana pelo GitHub Actions (.github/workflows/graficos.yml)
e grava os SVGs em assets/. Para rodar à mão:  GITHUB_TOKEN=... python scripts/gerar_graficos.py
"""
import json
import os
import urllib.request
from pathlib import Path

USUARIO = os.environ.get("USUARIO", "MatZaraki")
IGNORAR_REPOS = {USUARIO.lower()}          # o repositório do próprio perfil
IGNORAR_LINGUAGENS = {"Batchfile"}         # scripts de atalho, não representam o que eu uso
SAIDA = Path(__file__).resolve().parent.parent / "assets"

CORES = {
    "Python": "#3776AB", "HTML": "#E34F26", "CSS": "#663399", "JavaScript": "#F7DF1E",
    "TypeScript": "#3178C6", "SQL": "#336791", "PLpgSQL": "#336791", "Jupyter Notebook": "#F37626",
    "Shell": "#89E051", "PowerShell": "#5391FE", "Java": "#B07219", "C#": "#178600",
}
FUNDO, BORDA, TEXTO, SUAVE, DESTAQUE = "#0D1117", "#30363D", "#E6EDF3", "#8B949E", "#58A6FF"
FONTE = "Segoe UI, Ubuntu, Helvetica, Arial, sans-serif"


def api(caminho):
    req = urllib.request.Request(f"https://api.github.com/{caminho}")
    req.add_header("Accept", "application/vnd.github+json")
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def coletar():
    repos = [r for r in api(f"users/{USUARIO}/repos?per_page=100&type=owner")
             if not r["fork"] and r["name"].lower() not in IGNORAR_REPOS]
    linguagens, commits, estrelas = {}, 0, 0
    for r in repos:
        for lang, n in api(f"repos/{USUARIO}/{r['name']}/languages").items():
            if lang not in IGNORAR_LINGUAGENS:
                linguagens[lang] = linguagens.get(lang, 0) + n
        commits += len(api(f"repos/{USUARIO}/{r['name']}/commits?per_page=100&author={USUARIO}"))
        estrelas += r["stargazers_count"]
    return linguagens, {"Repositórios": len(repos), "Commits": commits,
                        "Estrelas": estrelas, "Linguagens": len(linguagens)}


def card(largura, altura, titulo, corpo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" '
            f'viewBox="0 0 {largura} {altura}" font-family="{FONTE}">'
            f'<rect x="0.5" y="0.5" width="{largura-1}" height="{altura-1}" rx="10" fill="{FUNDO}" stroke="{BORDA}"/>'
            f'<text x="24" y="36" font-size="17" font-weight="600" fill="{DESTAQUE}">{titulo}</text>'
            f'{corpo}</svg>')


def grafico_linguagens(linguagens):
    total = sum(linguagens.values()) or 1
    itens = sorted(linguagens.items(), key=lambda x: -x[1])[:6]
    largura, x0, barra = 460, 24, 412
    corpo, x = [], x0
    corpo.append(f'<clipPath id="c"><rect x="{x0}" y="54" width="{barra}" height="12" rx="6"/></clipPath><g clip-path="url(#c)">')
    for lang, n in itens:
        w = barra * n / total
        corpo.append(f'<rect x="{x:.1f}" y="54" width="{w + 0.5:.1f}" height="12" fill="{CORES.get(lang, SUAVE)}"/>')
        x += w
    corpo.append("</g>")
    for i, (lang, n) in enumerate(itens):
        cx, cy = x0 + (i % 2) * 210, 96 + (i // 2) * 28
        corpo.append(f'<circle cx="{cx + 6}" cy="{cy - 5}" r="6" fill="{CORES.get(lang, SUAVE)}"/>'
                     f'<text x="{cx + 20}" y="{cy}" font-size="14" fill="{TEXTO}">{lang} '
                     f'<tspan fill="{SUAVE}">{100 * n / total:.1f}%</tspan></text>')
    altura = max(134, 96 + ((len(itens) + 1) // 2) * 28)
    return card(largura, altura, "Linguagens mais usadas nos meus projetos", "".join(corpo))


def grafico_numeros(numeros):
    largura, corpo = 460, []
    for i, (rotulo, valor) in enumerate(numeros.items()):
        cx = 24 + i * 108
        corpo.append(f'<text x="{cx}" y="86" font-size="30" font-weight="700" fill="{TEXTO}">{valor}</text>'
                     f'<text x="{cx}" y="110" font-size="12" fill="{SUAVE}">{rotulo}</text>')
    return card(largura, 134, "Meu GitHub em números", "".join(corpo))


if __name__ == "__main__":
    linguagens, numeros = coletar()
    SAIDA.mkdir(exist_ok=True)
    (SAIDA / "linguagens.svg").write_text(grafico_linguagens(linguagens), encoding="utf-8")
    (SAIDA / "numeros.svg").write_text(grafico_numeros(numeros), encoding="utf-8")
    print(linguagens, numeros)
