#!/usr/bin/env python3
"""Série longa da captação líquida da indústria de fundos por classe CVM (dados abertos da CVM).

Saída: data/industria_longa.json  ->  {"gerado_em", "meses": {"AAAAMM": {"ate": "AAAA-MM-DD", "classes": {classe: captação R$}}}}

- Classe de cada fundo: cadastro novo (Resolução 175, registro_classe) e, para fundos antigos ou encerrados,
  o cadastro antigo (cad_fi.csv). Classes antigas são agrupadas: curto prazo, referenciado e dívida externa
  entram em Renda Fixa.
- Para não contar o mesmo dinheiro duas vezes, "classes" deixa de fora os fundos de cotas (que aplicam em outros fundos);
  "com_fic" soma todos, inclusive os de cotas (critério usado por alguns provedores, para comparação);
  "investidor" soma todos menos os fundos "master" (pelo nome), perto da visão da ANBIMA (dinheiro na porta de entrada).
- Captação líquida = soma diária de aplicações menos resgates (CAPTC_DIA - RESG_DIA), sem as subclasses.
- Meses já calculados não são refeitos, exceto os 3 mais recentes (a CVM revisa).
"""
import csv, io, json, os, sys, zipfile, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atualiza import baixa, so_digitos, CVM, CVM_HIST, RAIZ  # noqa: E402

CAD_175 = 'https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip'
CAD_ANT = 'https://dados.cvm.gov.br/dados/FI/CAD/DADOS/cad_fi.csv'
SAIDA = os.path.join(RAIZ, 'data', 'industria_longa.json')
INICIO = 2005
csv.field_size_limit(10 ** 8)

ANTIGA = {'fundo de ações': 'Ações', 'fundo de acoes': 'Ações', 'fundo multimercado': 'Multimercado',
          'fundo cambial': 'Cambial', 'fundo de renda fixa': 'Renda Fixa', 'fundo de curto prazo': 'Renda Fixa',
          'fundo referenciado': 'Renda Fixa', 'fundo da dívida externa': 'Renda Fixa', 'fundo da divida externa': 'Renda Fixa'}


def cadastro():
    cad = {}
    try:
        raw = baixa(CAD_ANT)
        for r in csv.DictReader(io.StringIO(raw.decode('latin-1')), delimiter=';'):
            c = so_digitos(r.get('CNPJ_FUNDO'))
            cl = ANTIGA.get((r.get('CLASSE') or '').strip().lower())
            if cl:
                nm = (r.get('DENOM_SOCIAL') or '').upper()
                cad[c] = (cl, (r.get('FUNDO_COTAS') or '').strip().upper(), 'MASTER' in nm, (r.get('FUNDO_EXCLUSIVO') or '').strip().upper() == 'S')
    except Exception as e:
        print('cadastro antigo falhou:', e)
    z = zipfile.ZipFile(io.BytesIO(baixa(CAD_175)))
    nome = next(n for n in z.namelist() if 'registro_classe' in n.lower())
    with z.open(nome) as f:
        for r in csv.DictReader(io.TextIOWrapper(f, encoding='latin-1'), delimiter=';'):
            cl = (r.get('Classificacao') or '').strip()
            if cl:
                nm = (r.get('Denominacao_Social') or '').upper()
                cad[so_digitos(r.get('CNPJ_Classe'))] = (cl, (r.get('Classe_Cotas') or '').strip().upper(), 'MASTER' in nm,
                                                         (r.get('Exclusivo') or '').strip().upper() == 'S')
    print('cadastro:', len(cad), 'fundos')
    return cad


def soma_zip(z, CAD, so_mes=None):
    """{AAAAMM: {'classes': {...}, 'ate': data}} a partir de um zip do informe diário."""
    out = {}
    with zipfile.ZipFile(io.BytesIO(z)) as zz:
        for n in zz.namelist():
            with zz.open(n) as f:
                rd = csv.reader(io.TextIOWrapper(f, encoding='latin-1', newline=''), delimiter=';')
                cab = [c.strip().upper() for c in next(rd)]
                ic = next(i for i, c in enumerate(cab) if c.startswith('CNPJ_FUNDO'))
                isub = cab.index('ID_SUBCLASSE') if 'ID_SUBCLASSE' in cab else None
                idt, icap, ires = (cab.index(x) for x in ('DT_COMPTC', 'CAPTC_DIA', 'RESG_DIA'))
                visto = {}
                for r in rd:
                    if len(r) <= max(ires, icap) or (isub is not None and r[isub].strip()):
                        continue
                    c = r[ic]
                    info = visto.get(c)
                    if info is None:
                        info = visto[c] = CAD.get(so_digitos(c), ('Sem cadastro', '', False, False))
                    d = r[idt][:10]
                    am = d[:4] + d[5:7]
                    if so_mes and am != so_mes:
                        continue
                    try:
                        v = float(r[icap] or 0) - float(r[ires] or 0)
                    except ValueError:
                        continue
                    m = out.setdefault(am, {'classes': {}, 'com_fic': {}, 'investidor': {}, 'ate': d})
                    if not info[2]:     # visão do investidor (como a ANBIMA): fundos que recebem o dinheiro do cotista, sem os "master"
                        m['investidor'][info[0]] = m['investidor'].get(info[0], 0.0) + v
                    m['com_fic'][info[0]] = m['com_fic'].get(info[0], 0.0) + v      # todos os fundos, inclusive de cotas
                    if info[1] != 'S':
                        m['classes'][info[0]] = m['classes'].get(info[0], 0.0) + v
                    if d > m['ate']:
                        m['ate'] = d
    for m in out.values():
        m['classes'] = {k: round(v, 2) for k, v in m['classes'].items()}
        m['com_fic'] = {k: round(v, 2) for k, v in m['com_fic'].items()}
        m['investidor'] = {k: round(v, 2) for k, v in m['investidor'].items()}
    return out


def main():
    hoje = dt.date.today()
    try:
        H = json.load(open(SAIDA, encoding='utf-8')).get('meses', {})
    except Exception:
        H = {}
    CAD = cadastro()
    recentes = set()
    a, m = hoje.year, hoje.month
    for _ in range(3):
        recentes.add(f'{a}{m:02d}')
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    for ano in range(INICIO, hoje.year + 1):
        meses = [f'{ano}{mm:02d}' for mm in range(1, 13) if f'{ano}{mm:02d}' <= f'{hoje:%Y%m}']
        falta = [x for x in meses if x not in H or x in recentes or 'investidor' not in H[x]]
        if not falta:
            continue
        z = baixa(CVM_HIST.format(ano)) if ano <= 2020 else None
        if z:
            got = soma_zip(z, CAD)
            H.update({k: v for k, v in got.items() if k in falta})
            print(ano, 'anual:', len(got), 'meses')
            del z
            continue
        for am in falta:
            z = baixa(CVM.format(am)) or baixa(CVM_HIST.format(am))
            if not z:
                print(am, 'não publicado'); continue
            got = soma_zip(z, CAD, so_mes=am)
            H.update(got)
            print(am, 'ok')
            del z
        json.dump({'gerado_em': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'meses': dict(sorted(H.items()))},
                  open(SAIDA, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump({'gerado_em': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'meses': dict(sorted(H.items()))},
              open(SAIDA, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('OK', len(H), 'meses')


if __name__ == '__main__':
    sys.exit(main())
