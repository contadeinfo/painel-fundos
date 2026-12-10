#!/usr/bin/env python3
"""Monta os números da Reunião de Portfólio a partir dos dados do repositório (depois de 'privado.py abrir').

Uso: python gera_dados.py SAIDA.json   (imprime só o mês de referência)
Entradas: fundos.json e alertas.json (fundo de referência), data/cvm/AAAAMM.csv, data/referencia.json, data/reuniao/config.json.
Mês de referência: o último mês fechado (último dia útil presente nos dados do fundo de referência).
"""
import csv, datetime as dt, json, os, sys
from collections import defaultdict

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = lambda *p: json.load(open(os.path.join(RAIZ, *p), encoding='utf-8'))
dig = lambda s: ''.join(c for c in (s or '') if c.isdigit()).zfill(14)


def ultimo_util(a, m):
    d = (dt.date(a + (m == 12), m % 12 + 1, 1) - dt.timedelta(days=1))
    while d.weekday() >= 5:
        d -= dt.timedelta(days=1)
    return d


def main():
    out = sys.argv[1]
    REFF = dig(J('alertas.json')['fundo_referencia'])
    cfg = J('data', 'reuniao', 'config.json')
    F = J('fundos.json')
    R = J('data', 'referencia.json')
    hoje = dt.date.today()
    fech = [x for x in R['mensal'] if x['m'] < f'{hoje:%Y-%m}']
    ult = fech[-1]
    a, m = int(ult['m'][:4]), int(ult['m'][5:])
    if ult['ate'] < (ultimo_util(a, m) - dt.timedelta(days=1)).isoformat():   # mês ainda sem o último dia na CVM
        ult = fech[-2]
        a, m = int(ult['m'][:4]), int(ult['m'][5:])
    REF = ult['ate']
    ant = dt.date(a, m, 1) - dt.timedelta(days=1)
    DEZ = f'{a - 1}-12-31'
    meses = [f'{a - 1}12'] + [f'{a}{x:02d}' for x in range(1, m + 1)]
    S = defaultdict(list)
    for am in meses:
        p = os.path.join(RAIZ, 'data', 'cvm', f'{am}.csv')
        if not os.path.exists(p):
            continue
        for r in csv.DictReader(open(p, encoding='utf-8')):
            S[r['cnpj']].append((r['data'], float(r['cota']), float(r['pl']), float(r['capt'] or 0), float(r['resg'] or 0)))

    for o in cfg.get('cotas_oficiais', []):   # cotas oficiais valem sobre a CVM (dias que faltam ou vieram diferentes)
        L = [x for x in S.get(REFF, []) if x[0] != o[0]]
        if L or REFF in S:
            pl = o[2] if len(o) > 2 else max((x for x in L if x[0] < o[0]), default=(None, 0, 0))[2]
            S[REFF] = L + [(o[0], float(o[1]), float(pl), 0.0, 0.0)]

    def em(L, d):
        v = None
        for x in sorted(L):
            if x[0] <= d:
                v = x
        return v
    rows = []
    for f in F:
        c = dig(f['cnpj'])
        L = S.get(c)
        if not L:
            continue
        x1, x0, xd = em(L, REF), em(L, ant.isoformat()), em(L, DEZ)
        if not (x1 and x0 and xd) or x1[0] < (dt.date.fromisoformat(REF) - dt.timedelta(days=5)).isoformat():
            continue
        mov = [x for x in L if DEZ < x[0] <= REF]
        capt = sum(x[3] - x[4] for x in mov)
        ref = c == REFF
        rows.append({'nome': cfg['nome_curto'].upper() if ref else f['nome'], 'set': ref, 'cnpj': c,
                     'mes': (x1[1] / x0[1] - 1) * 100, 'ano': (x1[1] / xd[1] - 1) * 100, 'capt': capt, 'pl0': xd[2], 'pl': x1[2],
                     'pct': capt / xd[2] * 100 if xd[2] else 0.0, 'q_ref': x1[1], 'd_ref': x1[0], 'q_mant': x0[1], 'd_mant': x0[0],
                     'q_dez': xd[1], 'd_dez': xd[0], 'aplic': sum(x[3] for x in mov), 'resg': sum(x[4] for x in mov)})
    M = {x['m']: x for x in R['mensal']}
    def acum(k):
        p = 1.0
        for x in range(1, m + 1):
            p *= 1 + M[f'{a}-{x:02d}'][k] / 100
        return (p - 1) * 100
    km = f'{a}-{m:02d}'
    rows.append({'nome': 'IBOV', 'idx': True, 'mes': M[km]['ibov'], 'ano': acum('ibov')})
    rows.append({'nome': 'CDI', 'idx': True, 'mes': M[km]['cdi'], 'ano': acum('cdi')})
    json.dump({'ref': REF, 'peers': rows, 'mensal': [x for x in R['mensal'] if x['m'] <= km], 'nome_curto': cfg['nome_curto'],
               'inicio': R['inicio'], 'cota_inicial': R['cota_inicial']}, open(out, 'w', encoding='utf-8'), ensure_ascii=False)
    print(REF)


if __name__ == '__main__':
    main()
