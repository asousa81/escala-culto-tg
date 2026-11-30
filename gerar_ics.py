#!/usr/bin/env python3
"""Gera os arquivos .ics (um por pastor) a partir do bloco JSON do index.html.
Uso: python3 gerar_ics.py   (rode depois de atualizar a escala no index.html)"""
import json, re, shutil, unicodedata
from datetime import datetime, timedelta, timezone
from pathlib import Path

raiz = Path(__file__).parent
html = (raiz / "index.html").read_text(encoding="utf-8")
D = json.loads(re.search(r'<script id="escala" type="application/json">(.*?)</script>', html, re.S).group(1))

def slug(n):
    s = unicodedata.normalize("NFD", n.lower())
    s = re.sub(r"[\u0300-\u036f]", "", s)
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def esc(t):
    return t.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")

saida = raiz / "ics"
if saida.exists():
    shutil.rmtree(saida)
saida.mkdir()

pessoas = {}
for r in D["escala"]:
    pessoas.setdefault(r["p"], []).append(r)

for nome, itens in pessoas.items():
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Igreja TG//Escala//PT", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    for r in sorted(itens, key=lambda x: (x["d"], x["c"])):
        c = D["cultos"][r["c"]]
        culto = datetime(D["ano"], D["mes"], r["d"], c["hh"], c["mm"])
        inicio = culto - timedelta(minutes=c["chegar"]) + timedelta(hours=3)   # Brasília (UTC-3) -> UTC
        fim = culto + timedelta(minutes=D["duracaoMin"]) + timedelta(hours=3)
        desc = f'Culto às {c["hh"]}h{c["mm"]:02d}. Chegar {c["chegar"]} minutos antes.\n{c["dica"]}'
        L += ["BEGIN:VEVENT",
              f'UID:escala-{D["ano"]}-{D["mes"]:02d}-{r["d"]:02d}-{r["c"]}-{slug(nome)}@igrejatg',
              "DTSTAMP:" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"),
              "DTSTART:" + inicio.strftime("%Y%m%dT%H%M%SZ"),
              "DTEND:" + fim.strftime("%Y%m%dT%H%M%SZ"),
              "SUMMARY:" + esc(f'{c["titulo"]} · {nome}'),
              "DESCRIPTION:" + esc(desc),
              "LOCATION:" + esc(D["local"]),
              "BEGIN:VALARM", "ACTION:DISPLAY", "DESCRIPTION:Chegada", f'TRIGGER:-PT{D["alarmeMin"]}M', "END:VALARM",
              "END:VEVENT"]
    L.append("END:VCALENDAR")
    (saida / f"{slug(nome)}.ics").write_text("\r\n".join(L) + "\r\n", encoding="utf-8", newline="")
    print(slug(nome), len(itens))
