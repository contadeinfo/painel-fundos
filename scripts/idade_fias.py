#!/usr/bin/env python3
"""Idade dos fundos de ações em funcionamento (dados abertos da CVM).

Saída: data/industria_idade.json -> {"gerado_em", "criterio", "grupos": {grupo: {"total": n, "inicio": {"AAAA-MM": n}}}}

- Universo: classes com Classificacao "Ações" e situação "Em Funcionamento Normal" no cadastro novo (Resolução 175).
- Data de início: a mais antiga entre as datas de constituição/registro/início da classe, do fundo a que ela pertence
  e do cadastro antigo (cad_fi.csv), porque na adaptação à Resolução 175 muitas classes ganharam datas novas.
- Grupos: todos; sem fundos de cotas; sem exclusivos; sem cotas e sem exclusivos.
"""
import csv, io, json, os, sys, zipfile, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from atualiza import baixa, so_digitos, RAIZ  # noqa: E402

CAD_175 = 'https://dados.cvm.gov.br/dados/FI/CAD/DADOS/registro_fundo_classe.zip'
CAD_ANT = 'https://dados.cvm.gov.br/dados/FI/CAD/DADOS/cad_fi.csv'
SAIDA = os.path.join(RAIZ, 'data', 'industria_idade.json')
csv.field_size_limit(10 ** 8)


def data(v):
    v = (v or '').strip()[:10]
    try:
        d = dt.date.fromisoformat(v)
        return d if dt.date(1950, 1, 1) <= d <= dt.date.today() else None
    except ValueError:
        return None


def menor(*ds):
    ds = [d for d in ds if d]
    return min(ds) if ds else None


def main():
    antigo = {}
    try:
        for r in csv.DictReader(io.StringIO(baixa(CAD_ANT).decode('latin-1')), delimiter=';'):
            c = so_digitos(r.get('CNPJ_FUNDO'))
            antigo[c] = menor(antigo.get(c), data(r.get('DT_CONST')), data(r.get('DT_REG')), data(r.get('DT_INI_ATIV')))
    except Exception as e:
        print('cadastro antigo falhou:', e)
    z = zipfile.ZipFile(io.BytesIO(baixa(CAD_175)))
    ler = lambda chave: csv.DictReader(io.TextIOWrapper(z.open(next(n for n in z.namelist() if chave in n.lower())), encoding='latin-1'), delimiter=';')
    fundos = {}
    for r in ler('registro_fundo'):
        fundos[(r.get('ID_Registro_Fundo') or '').strip()] = (so_digitos(r.get('CNPJ_Fundo')), menor(data(r.get('Data_Constituicao')), data(r.get('Data_Registro'))))
    grupos = {g: {'total': 0, 'inicio': {}} for g in ('todos', 'sem_cotas', 'sem_exclusivos', 'sem_cotas_sem_exclusivos')}
    sem_data = 0
    for r in ler('registro_classe'):
        if (r.get('Classificacao') or '').strip() != 'Ações' or 'normal' not in (r.get('Situacao') or '').lower():
            continue
        cc = so_digitos(r.get('CNPJ_Classe'))
        cf, df = fundos.get((r.get('ID_Registro_Fundo') or '').strip(), ('', None))
        ini = menor(data(r.get('Data_Constituicao')), data(r.get('Data_Registro')), data(r.get('Data_Inicio')), df, antigo.get(cc), antigo.get(cf))
        if not ini:
            sem_data += 1
            continue
        cotas = (r.get('Classe_Cotas') or '').strip().upper() == 'S'
        excl = (r.get('Exclusivo') or '').strip().upper() == 'S'
        k = ini.strftime('%Y-%m')
        for g, ok in (('todos', True), ('sem_cotas', not cotas), ('sem_exclusivos', not excl), ('sem_cotas_sem_exclusivos', not cotas and not excl)):
            if ok:
                grupos[g]['total'] += 1
                grupos[g]['inicio'][k] = grupos[g]['inicio'].get(k, 0) + 1
    for g in grupos.values():
        g['inicio'] = dict(sorted(g['inicio'].items()))
    out = {'gerado_em': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'fonte': 'CVM, cadastro de fundos (registro_fundo_classe e cad_fi)',
           'criterio': 'classes Ações em funcionamento normal; início = data mais antiga de constituição/registro/início da classe, do fundo ou do cadastro antigo',
           'sem_data': sem_data, 'grupos': grupos}
    json.dump(out, open(SAIDA, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    print('idade:', {g: v['total'] for g, v in grupos.items()}, 'sem data:', sem_data)


if __name__ == '__main__':
    main()
