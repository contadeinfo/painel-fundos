"""Planilha de conferência da Reunião de Portfólio: dados brutos + fórmulas que reproduzem cada número dos slides.

Uso: python3 base.py dados.json industria_longa.json SAIDA.xlsx
"""
import sys, json, datetime as dt
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L

DADOS, IND, OUT = sys.argv[1:4]
D = json.load(open(DADOS, encoding='utf-8'))
IL = json.load(open(IND, encoding='utf-8'))['meses']
REF = dt.date.fromisoformat(D['ref'])
NOME = D.get('nome_curto', 'Fundo')
INICIO = D.get('inicio')
INI_BR = dt.date.fromisoformat(INICIO).strftime('%d/%m/%Y')
A = 'Arial'
F_IN = Font(name=A, size=9, color='0000FF')
F_FX = Font(name=A, size=9, color='000000')
F_LK = Font(name=A, size=9, color='008000')
F_H = Font(name=A, size=9, bold=True, color='FFFFFF')
F_T = Font(name=A, size=13, bold=True)
F_N = Font(name=A, size=9, italic=True, color='595959')
FILL_H = PatternFill('solid', fgColor='262626')
FILL_S = PatternFill('solid', fgColor='FFF2CC')
FILL_K = PatternFill('solid', fgColor='F2F2F2')
lin = Side(style='thin', color='D9D9D9')
BOR = Border(bottom=lin)
PCT = '0.00%;-0.00%;-'
BRL = '#,##0;-#,##0;-'
COTA = '0.00000000'

wb = Workbook()


def cab(ws, r, nomes, larg=None):
    for j, n in enumerate(nomes, 1):
        c = ws.cell(r, j, n)
        c.font, c.fill = F_H, FILL_H
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    ws.row_dimensions[r].height = 30
    if larg:
        for j, w in enumerate(larg, 1):
            ws.column_dimensions[L(j)].width = w


def put(ws, r, c, v, font=F_FX, fmt=None, fill=None, al=None):
    x = ws.cell(r, c, v)
    x.font = font
    if fmt:
        x.number_format = fmt
    if fill:
        x.fill = fill
    if al:
        x.alignment = Alignment(horizontal=al)
    x.border = BOR
    return x


# ---------------- Leia-me ----------------
ws = wb.active
ws.title = 'Leia-me'
ws.column_dimensions['A'].width = 120
txt = [
    ('Conferência da Reunião de Portfólio', F_T),
    (f'Dados até {REF:%d/%m/%Y}. Cada aba traz os dados brutos (em azul) e as fórmulas (em preto) que reproduzem os números dos slides.', None),
    ('', None),
    ('Cores: azul = dado copiado da fonte (pode ser conferido na fonte indicada) · preto = fórmula · verde = referência a outra aba · fundo amarelo = ' + NOME + '.', None),
    ('', None),
    ('ABAS', Font(name=A, size=10, bold=True)),
    ("Industria — slides 4 e 5. Captação líquida mensal por classe CVM desde 2005 (colunas B a F) e, no quadro à direita, as somas de cada período.", None),
    ("Peers — slides 6 e 8. Cotas, patrimônio e movimentação de cada fundo; retornos, % de captação e rankings calculados por fórmula.", None),
    ("Fundo_Mensal — slide 7 e linhas IBOV/CDI do slide 8. Cota de fim de mês do " + NOME + ", retorno, Ibovespa e CDI de cada mês.", None),
    ('', None),
    ('FONTES', Font(name=A, size=10, bold=True)),
    ('1. CVM — Informe Diário dos fundos (cota, patrimônio, aplicações e resgates de cada dia):', None),
    ('   https://dados.cvm.gov.br/dataset/fi-doc-inf_diario   (arquivos mensais inf_diario_fi_AAAAMM.zip; anos até 2020 na pasta HIST)', None),
    ('2. CVM — Cadastro dos fundos (classe CVM e se o fundo é "de cotas"):', None),
    ('   https://dados.cvm.gov.br/dataset/fi-cad   (registro_fundo_classe.zip para a Resolução 175; cad_fi.csv para fundos antigos)', None),
    ('3. Consulta de um fundo específico (para conferir uma cota ou um patrimônio na tela da CVM):', None),
    ('   https://cvmweb.cvm.gov.br/swb/default.asp?sg_sistema=fundosreg  → busque pelo CNPJ → "Informe Diário"', None),
    ('4. Ibovespa — fechamento mensal do índice (B3; série ^BVSP do Yahoo Finance, com a série 7 do Banco Central de reserva).', None),
    ('5. CDI — Banco Central, SGS série 4391 (CDI acumulado no mês): https://api.bcb.gov.br/dados/serie/bcdata.sgs.4391/dados?formato=csv', None),
    ('6. ANBIMA — Boletim de Fundos de Investimento (mensal, 5º dia útil): https://data.anbima.com.br/publicacoes/boletim-de-fundos-de-investimento (aba ANBIMA)', None),
    ('', None),
    ('COMO FORAM CALCULADOS', Font(name=A, size=10, bold=True)),
    ('Captação líquida = soma, no período, de (aplicações do dia − resgates do dia) do Informe Diário (CAPTC_DIA − RESG_DIA).', None),
    ('Indústria por classe: soma de todos os fundos da classe, SEM os fundos de cotas (FIC), para não contar o mesmo dinheiro duas vezes; sem subclasses.', None),
    ('   Fundos que não aparecem em nenhum cadastro ficam na coluna "Sem cadastro" e não entram nos slides.', None),
    ('Retorno no mês = cota do último dia útil do mês ÷ cota do último dia útil do mês anterior − 1. Retorno no ano = cota final ÷ cota de 31/12 do ano anterior − 1.', None),
    ('% de captação no ano = captação líquida do ano ÷ patrimônio do fundo em 31/12 do ano anterior.', None),
    ('Rankings: 1 = maior valor. No slide 8 o ranking inclui IBOV e CDI.', None),
    ('Desde o início (slide 7) = acumulado desde ' + INI_BR + ', primeiro dia da série do fundo nos arquivos da CVM.', None),
    ('', None),
    ('Por que os números podem diferir de Com Dinheiro, BTG ou ANBIMA: cada fonte trata de forma diferente fundos de cotas, fundos exclusivos,', None),
    ('previdência e fundos sem cadastro, e algumas usam a classificação ANBIMA em vez da classe CVM.', None),
    ('', None),
    ('CONFIDENCIAL — contém dados do ' + NOME + '. Uso interno.', Font(name=A, size=9, bold=True, color='C00000')),
]
for i, (t, f) in enumerate(txt, 1):
    c = ws.cell(i, 1, t)
    c.font = f or Font(name=A, size=9)

# ---------------- Industria ----------------
ws = wb.create_sheet('Industria')
CL = ['Renda Fixa', 'Cambial', 'Ações', 'Multimercado', 'Sem cadastro']
cab(ws, 1, ['Mês', 'Último dia'] + [f'{c} (R$)' for c in CL], [10, 12, 18, 16, 18, 18, 16])
meses = sorted(m for m in IL if m <= f'{REF:%Y%m}')
for i, m in enumerate(meses, 2):
    put(ws, i, 1, f'{m[:4]}-{m[4:]}', F_IN, al='center')
    put(ws, i, 2, IL[m].get('ate', ''), F_IN, al='center')
    for j, c in enumerate(CL, 3):
        put(ws, i, j, round(IL[m]['classes'].get(c, 0.0), 2), F_IN, BRL)
n = len(meses) + 1
ws.freeze_panes = 'A2'
# quadro do slide 4
x0 = 9
put(ws, 1, x0, f'Slide 4 — períodos até {REF:%m/%Y}', Font(name=A, size=10, bold=True))
per = [('Mensal', 1), ('Semestral (6 m)', 6), ('12 meses', 12), (f'Anual {REF.year}', REF.month), ('24 meses', 24)]
put(ws, 2, x0, 'Primeiro mês →', F_N)
put(ws, 3, x0, 'Último mês →', F_N)
for k, (nome, q) in enumerate(per):
    a, mm = REF.year, REF.month - q + 1
    while mm <= 0:
        a, mm = a - 1, mm + 12
    col = x0 + 1 + k
    ws.column_dimensions[L(col)].width = 18
    put(ws, 2, col, f'{a}-{mm:02d}', F_IN, al='center')
    put(ws, 3, col, f'{REF:%Y-%m}', F_IN, al='center')
    c = put(ws, 4, col, nome)
    c.font, c.fill = F_H, FILL_H
for i, c in enumerate(CL[:4]):
    r = 5 + i
    put(ws, r, x0, c, Font(name=A, size=9, bold=True))
    for k in range(len(per)):
        col = L(x0 + 1 + k)
        put(ws, r, x0 + 1 + k, f'=SUMIFS({L(3 + i)}$2:{L(3 + i)}${n},$A$2:$A${n},">="&{col}$2,$A$2:$A${n},"<="&{col}$3)', fmt=BRL)
ws.column_dimensions[L(x0)].width = 16
# quadro do slide 5
r0 = 11
put(ws, r0, x0, 'Slide 5 — fundos de ações por ano', Font(name=A, size=10, bold=True))
for j, t in enumerate(['Ano', 'Captação (R$)', 'R$ bilhões']):
    c = put(ws, r0 + 1, x0 + j, t)
    c.font, c.fill = F_H, FILL_H
for k, a in enumerate(range(2008, REF.year + 1)):
    r = r0 + 2 + k
    put(ws, r, x0, str(a), F_IN, al='center')
    put(ws, r, x0 + 1, f'=SUMIFS($E$2:$E${n},$A$2:$A${n},">="&{L(x0)}{r}&"-01",$A$2:$A${n},"<="&{L(x0)}{r}&"-12")', fmt=BRL)
    put(ws, r, x0 + 2, f'={L(x0 + 1)}{r}/1000000000', fmt='0.0;-0.0')
put(ws, r0 + 3 + REF.year - 2008, x0, f'{REF.year}: até {REF:%m/%Y}.', F_N)

# ---------------- fundo de referência: mensal ----------------
ws = wb.create_sheet('Fundo_Mensal')
M = D['mensal']
cab(ws, 1, ['Mês', 'Último dia', 'Cota ' + NOME, 'Retorno ' + NOME, 'Ibovespa no mês', 'CDI no mês',
            f'Índice fundo ({INI_BR} = 1)', f'Índice Ibov ({INI_BR} = 1)'], [10, 12, 15, 14, 14, 12, 16, 16])
put(ws, 2, 1, 'Início', F_N, al='center')
put(ws, 2, 2, INICIO, F_IN, al='center')
put(ws, 2, 3, D['cota_inicial'], F_IN, COTA)
put(ws, 2, 7, 1, fmt='0.0000')
put(ws, 2, 8, 1, fmt='0.0000')
linha = {}
for i, x in enumerate(m for m in M if m['m'] <= f'{REF:%Y-%m}'):
    r = 3 + i
    linha[x['m']] = r
    put(ws, r, 1, x['m'], F_IN, al='center')
    put(ws, r, 2, x['ate'], F_IN, al='center')
    put(ws, r, 3, x['cota'], F_IN, COTA)
    put(ws, r, 4, f'=C{r}/C{r - 1}-1', fmt=PCT)
    put(ws, r, 5, x['ibov'] / 100, F_IN, PCT)
    put(ws, r, 6, x['cdi'] / 100, F_IN, PCT)
    put(ws, r, 7, f'=G{r - 1}*(1+D{r})', fmt='0.0000')
    put(ws, r, 8, f'=H{r - 1}*(1+E{r})', fmt='0.0000')
    if x['m'] == f'{REF:%Y-%m}':
        for j in range(1, 9):
            ws.cell(r, j).fill = FILL_S
nm = 2 + len(linha)
ws.freeze_panes = 'A2'
# quadro anual (slide 7)
x0 = 10
put(ws, 1, x0, 'Slide 7 — ano e desde o início', Font(name=A, size=10, bold=True))
for j, t in enumerate(['Ano', NOME + ' no ano', 'Ibov no ano', NOME + ' desde o início', 'Ibov desde o início']):
    c = put(ws, 2, x0 + j, t)
    c.font, c.fill = F_H, FILL_H
    ws.column_dimensions[L(x0 + j)].width = 16
for k, a in enumerate(range(REF.year - 3, REF.year + 1)):
    r = 3 + k
    fim = linha[f'{a}-12'] if f'{a}-12' in linha else linha[f'{REF:%Y-%m}']
    ini = linha[f'{a - 1}-12']
    put(ws, r, x0, str(a), F_IN, al='center')
    put(ws, r, x0 + 1, f'=G{fim}/G{ini}-1', fmt=PCT)
    put(ws, r, x0 + 2, f'=H{fim}/H{ini}-1', fmt=PCT)
    put(ws, r, x0 + 3, f'=G{fim}-1', fmt=PCT)
    put(ws, r, x0 + 4, f'=H{fim}-1', fmt=PCT)
r = 8
put(ws, r, x0, f'Slide 8 — índices em {REF:%m/%Y}', Font(name=A, size=10, bold=True))
for j, t in enumerate(['', 'No mês', f'No ano ({REF.year})']):
    c = put(ws, r + 1, x0 + j, t)
    c.font, c.fill = F_H, FILL_H
rm, rd = linha[f'{REF:%Y-%m}'], linha[f'{REF.year - 1}-12']
put(ws, r + 2, x0, 'IBOV')
put(ws, r + 2, x0 + 1, f'=E{rm}', fmt=PCT)
put(ws, r + 2, x0 + 2, f'=H{rm}/H{rd}-1', fmt=PCT)
put(ws, r + 3, x0, 'CDI')
put(ws, r + 3, x0 + 1, f'=F{rm}', fmt=PCT)
put(ws, r + 3, x0 + 2, f'=EXP(SUMPRODUCT(LN(1+F{rd + 1}:F{rm})))-1', fmt=PCT)
put(ws, r + 5, x0, 'Retorno no ano = produto de (1 + retorno de cada mês) − 1.', F_N)

# ---------------- ANBIMA ----------------
import os as _os
try:
    ANB = json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(DADOS)), 'anbima.json'), encoding='utf-8'))
except Exception:
    ANB = None
if ANB:
    ws = wb.create_sheet('ANBIMA')
    cab(ws, 1, ['Classe ANBIMA', f'Captação no mês ({ANB["ref"]}) R$ bi', f'Captação no ano até {ANB["ref"]} R$ bi'], [26, 24, 26])
    for i, (k, v) in enumerate(ANB['classes'].items(), 2):
        put(ws, i, 1, k, F_IN)
        put(ws, i, 2, v['mes'], F_IN, '0.0;-0.0')
        put(ws, i, 3, v['ano'], F_IN, '0.0;-0.0')
    r = len(ANB['classes']) + 3
    if ANB.get('anterior'):
        put(ws, r, 1, f'Ações no ano de {ANB["anterior"]["ano"]}', F_IN)
        put(ws, r, 3, ANB['anterior']['Ações'], F_IN, '0.0;-0.0')
        put(ws, r + 1, 1, f'Fonte: {ANB["anterior"]["titulo"]} ({ANB["anterior"]["data"]})', F_N)
        r += 3
    put(ws, r, 1, f'Fonte: ANBIMA, Boletim de Fundos de Investimento — "{ANB["fonte"]["titulo"]}" ({ANB["fonte"]["data"]})', F_N)
    put(ws, r + 1, 1, ANB['url'], F_N)
    put(ws, r + 2, 1, 'Valores copiados do texto do boletim (a ANBIMA não divulga 6, 12 e 24 meses nem a classe Cambial no texto).', F_N)

# ---------------- Peers ----------------
ws = wb.create_sheet('Peers')
P = [p for p in D['peers'] if 'cnpj' in p]
P.sort(key=lambda p: (not p.get('set'), p['nome']))
d = P[0]
cab(ws, 1, ['Fundo', 'CNPJ', f'Cota {d["d_dez"]}', f'Cota {d["d_mant"]}', f'Cota {d["d_ref"]}', f'Patrimônio {d["d_dez"]} (R$)',
            f'Aplicações {REF.year} (R$)', f'Resgates {REF.year} (R$)', 'Retorno no mês', f'Retorno {REF.year}',
            'Captação líquida (R$)', '% Captação', 'Rk captação (slide 6)', 'Rk mês (slide 8)', 'Rk ano (slide 8)'],
    [44, 17, 15, 15, 15, 18, 18, 18, 12, 12, 18, 11, 11, 11, 11])
n = len(P) + 1
ni = n + 2          # IBOV e CDI ficam logo abaixo, para entrar no ranking do slide 8
for i, p in enumerate(P, 2):
    fill = FILL_S if p.get('set') else None
    put(ws, i, 1, p['nome'], F_IN, fill=fill)
    put(ws, i, 2, f'{p["cnpj"][:2]}.{p["cnpj"][2:5]}.{p["cnpj"][5:8]}/{p["cnpj"][8:12]}-{p["cnpj"][12:]}', F_IN, fill=fill)
    put(ws, i, 3, p['q_dez'], F_IN, COTA, fill)
    put(ws, i, 4, p['q_mant'], F_IN, COTA, fill)
    put(ws, i, 5, p['q_ref'], F_IN, COTA, fill)
    put(ws, i, 6, round(p['pl0'], 2), F_IN, BRL, fill)
    put(ws, i, 7, round(p['aplic'], 2), F_IN, BRL, fill)
    put(ws, i, 8, round(p['resg'], 2), F_IN, BRL, fill)
    put(ws, i, 9, f'=E{i}/D{i}-1', fmt=PCT, fill=fill)
    put(ws, i, 10, f'=E{i}/C{i}-1', fmt=PCT, fill=fill)
    put(ws, i, 11, f'=G{i}-H{i}', fmt=BRL, fill=fill)
    put(ws, i, 12, f'=K{i}/F{i}', fmt=PCT, fill=fill)
    put(ws, i, 13, f'=RANK(L{i},$L$2:$L${n},0)', fill=fill, al='center')
    put(ws, i, 14, f'=RANK(I{i},$I$2:$I${ni},0)', fill=fill, al='center')
    put(ws, i, 15, f'=RANK(J{i},$J$2:$J${ni},0)', fill=fill, al='center')
for k, (nome, cm, ca) in enumerate((('IBOV', f"=Fundo_Mensal!K10", f"=Fundo_Mensal!L10"),
                                    ('CDI', f"=Fundo_Mensal!K11", f"=Fundo_Mensal!L11"))):
    i = n + 1 + k
    put(ws, i, 1, nome, Font(name=A, size=9, bold=True), fill=FILL_K)
    put(ws, i, 9, cm, F_LK, PCT, FILL_K)
    put(ws, i, 10, ca, F_LK, PCT, FILL_K)
    put(ws, i, 14, f'=RANK(I{i},$I$2:$I${ni},0)', fill=FILL_K, al='center')
    put(ws, i, 15, f'=RANK(J{i},$J$2:$J${ni},0)', fill=FILL_K, al='center')
put(ws, ni + 2, 1, 'Cotas e patrimônio: Informe Diário da CVM (último dia útil de cada data). Aplicações e resgates: soma de CAPTC_DIA e RESG_DIA '
                   f'de 01/01/{REF.year} a {REF:%d/%m/%Y}. Confira um fundo em cvmweb.cvm.gov.br pelo CNPJ.', F_N)
ws.freeze_panes = 'B2'

wb.save(OUT)
print('ok', OUT)
