"""Lê os boletins mensais da ANBIMA (texto guardado pelo robô em data/anbima/boletins.json) e extrai a captação por classe.

Uso: python3 anbima_le.py boletins.json AAAA-MM SAIDA.json
Para no erro se não achar um número: os textos da ANBIMA mudam de redação, então cada mês é conferido.
"""
import json, re, sys, unicodedata

ARQ, REF, OUT = sys.argv[1:4]
MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro']
B = json.load(open(ARQ, encoding='utf-8'))['boletins']
ano, mes = int(REF[:4]), int(REF[5:7])
nome_mes = MESES[mes - 1]


def valor(txt):
    """'R$ 3,4 bilhões' / 'R$ 488,7 milhões' -> bilhões (float)."""
    m = re.search(r'R\$\s*([\d.]+,\d+|\d+)\s*(bilh|milh)', txt)
    v = float(m.group(1).replace('.', '').replace(',', '.'))
    return v if m.group(2) == 'bilh' else v / 1000


def boletim(a, m):
    alvo = MESES[m - 1]
    for b in B:
        if alvo in (b['titulo'] or '').lower() and (b['data'] or '')[:4] in (str(a), str(a + (m == 12))):
            if b['data'][:7] > f'{a}-{m:02d}':
                return b
    raise SystemExit(f'boletim de {alvo}/{a} não encontrado')


b = boletim(ano, mes)
t = b['texto']
R = {}
# renda fixa e multimercado no mês: "As maiores saídas foram registradas pelas classes de Renda Fixa (R$ 72,4 bilhões) e Multimercados (R$ 18,1 bilhões)"
m = re.search(r'maiores (saídas|entradas)[^.]*?Renda Fixa \((R\$[^)]*)\)', t)
if m:
    R.setdefault('Renda Fixa', {})['mes'] = valor(m.group(2)) * (-1 if m.group(1) == 'saídas' else 1)
m = re.search(r'maiores (saídas|entradas)[^.]*?Multimercados \((R\$[^)]*)\)', t)
if m:
    R.setdefault('Multimercado', {})['mes'] = valor(m.group(2)) * (-1 if m.group(1) == 'saídas' else 1)
# acumulado no ano
m = re.search(r'Duração[^.]*\.[^.]*?No acumulado do ano, a classe mantém (entrada|saída) líquida de (R\$ [\d.,]+ \w+)', t)
if m:
    R.setdefault('Renda Fixa', {})['ano'] = valor(m.group(2)) * (1 if m.group(1) == 'entrada' else -1)
m = re.search(r'multimercados.*?a classe acumulou (resgates|captações|entradas) líquid[oa]s de (R\$ [\d.,]+ \w+) no ano', t)
if m:
    R.setdefault('Multimercado', {})['ano'] = valor(m.group(2)) * (-1 if m.group(1) == 'resgates' else 1)
m = re.search(r'No conjunto, a classe apresentou (resgate|captação|entrada) líquid[oa] de (R\$ [\d.,]+ \w+) em ' + nome_mes +
              r' e de (R\$ [\d.,]+ \w+) no acumulado do ano', t)
if m:
    s = -1 if m.group(1) == 'resgate' else 1
    R['Ações'] = {'mes': s * valor(m.group(2)), 'ano': s * valor(m.group(3))}
# ações no ano anterior (boletim de dezembro do ano anterior)
anterior = None
try:
    bd = boletim(ano - 1, 12)
    m = re.search(r'resgate líquido da classe de ações neste ano é de (R\$ [\d.,]+ \w+)', bd['texto'])
    if m:
        anterior = {'ano': ano - 1, 'Ações': -valor(m.group(1)), 'titulo': bd['titulo'], 'data': bd['data']}
except SystemExit:
    pass
faltam = [f'{c}.{k}' for c in ('Renda Fixa', 'Multimercado', 'Ações') for k in ('mes', 'ano') if k not in R.get(c, {})]
if faltam:
    raise SystemExit(f'não achei no texto da ANBIMA: {faltam}')
json.dump({'ref': REF, 'classes': R, 'anterior': anterior, 'fonte': {'titulo': b['titulo'], 'data': b['data'], 'slug': b['slug']},
           'url': 'https://data.anbima.com.br/publicacoes/boletim-de-fundos-de-investimento/' + (b['slug'] or '')},
          open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(R, ensure_ascii=False), anterior)
