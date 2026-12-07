"""Atualiza a apresentação da Reunião de Portfólio com os números do mês.

Uso: python3 monta.py MODELO.pptx SAIDA.pptx dados.json industria_longa.json
"""
import sys, json, copy, datetime as dt
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from lxml import etree

MOD, OUT, DADOS, IND = sys.argv[1:5]
D = json.load(open(DADOS, encoding='utf-8'))
IL = json.load(open(IND, encoding='utf-8'))['meses']
REF = dt.date.fromisoformat(D['ref'])
NOME = D.get('nome_curto', 'Fundo')          # nome do fundo de referência: vem dos dados cifrados, não do código
NOME_UP = NOME.upper()
INICIO = dt.date.fromisoformat(D.get('inicio', D['mensal'][0]['m'] + '-01'))
INI_BR = INICIO.strftime('%d/%m/%Y')
MESES = ['Janeiro', 'Fevereiro', 'Março', 'Abril', 'Maio', 'Junho', 'Julho', 'Agosto', 'Setembro', 'Outubro', 'Novembro', 'Dezembro']
MES_AB = ['Jan', 'Fev', 'Mar', 'Abr', 'Mai', 'Jun', 'Jul', 'Ago', 'Set', 'Out', 'Nov', 'Dez']
REUNIAO = sys.argv[5] if len(sys.argv) > 5 else f'{MESES[REF.month % 12].upper()}/{str(REF.year + (REF.month == 12))[2:]}'
DATA_BR = REF.strftime('%d/%m/%Y')
FONTE = f'Fonte: CVM, cálculo próprio. Dados até {DATA_BR}.'

# paleta: preto e cinzas da marca; verde e vermelho só no texto dos números; destaque do fundo de referência em âmbar claro
VERDE_T, VERM_T = RGBColor(0x1E, 0x7B, 0x34), RGBColor(0xC0, 0x00, 0x00)
BRANCO, PRETO = RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0x1A, 0x1A, 0x1A)
ZEBRA, INDICE = RGBColor(0xF5, 0xF5, 0xF5), RGBColor(0xE7, 0xE6, 0xE6)
AMARELO, ESCURO, CINZA_T = RGBColor(0xFF, 0xE6, 0x99), RGBColor(0x26, 0x26, 0x26), RGBColor(0x75, 0x75, 0x75)
CAB = {'f': ESCURO, 'c': BRANCO, 'b': True}


def br(v, d=2):
    s = f'{v:,.{d}f}'
    return s.replace(',', 'X').replace('.', ',').replace('X', '.')


def borda(cell, cor='E0E0E0', w=6350):
    tcPr = cell._tc.get_or_add_tcPr()
    for t in ('a:lnL', 'a:lnR', 'a:lnT', 'a:lnB'):
        for x in tcPr.findall(qn(t)):
            tcPr.remove(x)
        ln = etree.SubElement(tcPr, qn(t), w=str(w if t in ('a:lnT', 'a:lnB') else 0), cap='flat', cmpd='sng', algn='ctr')
        if t in ('a:lnT', 'a:lnB'):
            sf = etree.SubElement(ln, qn('a:solidFill'))
            etree.SubElement(sf, qn('a:srgbClr'), val=cor)
        else:
            etree.SubElement(ln, qn('a:noFill'))
    # a ordem exigida pelo PowerPoint: linhas antes do preenchimento
    fill = [x for x in tcPr if x.tag in (qn('a:solidFill'), qn('a:noFill'))]
    for x in fill:
        tcPr.remove(x)
        tcPr.append(x)


def tabela(slide, x, y, w, h, linhas, larg, tam=8, bordas='E0E0E0'):
    """linhas: lista de listas de células {'t', 'f'(fundo), 'c'(cor), 'b'(negrito), 'al'}."""
    nr, nc = len(linhas), len(linhas[0])
    gf = slide.shapes.add_table(nr, nc, Emu(x), Emu(y), Emu(w), Emu(h))
    tb = gf.table
    tblPr = tb._tbl.tblPr
    for a in ('firstRow', 'bandRow'):
        tblPr.set(a, '0')
    st = tblPr.find(qn('a:tableStyleId'))
    if st is not None:
        st.text = '{5940675A-B579-460E-94D1-54222C63F5DA}'   # sem estilo, com grade
    tot = sum(larg)
    for j, l in enumerate(larg):
        tb.columns[j].width = Emu(int(w * l / tot))
    for i in range(nr):
        tb.rows[i].height = Emu(int(h / nr))
        for j in range(nc):
            c = linhas[i][j] if isinstance(linhas[i][j], dict) else {'t': linhas[i][j]}
            cell = tb.cell(i, j)
            cell.margin_left = cell.margin_right = Emu(36000)
            cell.margin_top = cell.margin_bottom = Emu(0)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            cell.fill.fore_color.rgb = c.get('f', BRANCO)
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = c.get('al', PP_ALIGN.CENTER)
            r = p.add_run()
            r.text = str(c.get('t', ''))
            r.font.size = Pt(c.get('s', tam))
            r.font.bold = c.get('b', False)
            r.font.name = 'Arial'
            r.font.color.rgb = c.get('c', PRETO)
            borda(cell, bordas)
    return gf


def sinal(v, txt, f=BRANCO, b=False):
    return {'t': txt, 'f': f, 'c': VERDE_T if v >= 0 else VERM_T, 'b': b}


def nota(slide, txt, y=6215000):
    tx = slide.shapes.add_textbox(Emu(250000), Emu(y), Emu(11700000), Emu(250000))
    tf = tx.text_frame
    tf.word_wrap = True
    tf.margin_top = tf.margin_bottom = Emu(0)
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = txt
    r.font.size, r.font.name, r.font.color.rgb = Pt(7.5), 'Arial', CINZA_T
    return tx


def texto(sh, novo):
    """Troca o texto mantendo a formatação do primeiro trecho."""
    tf = sh.text_frame
    p0 = tf.paragraphs[0]
    runs = p0.runs
    for r in runs[1:]:
        r._r.getparent().remove(r._r)
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)
    if runs:
        runs[0].text = novo
    else:
        p0.text = novo


def rodape(sh, txt=None):
    texto(sh, txt or FONTE)
    sh.text_frame.word_wrap = False
    fim = sh.left + sh.width
    sh.width = Emu(4300000)
    sh.left = Emu(fim - 4300000)
    for p in sh.text_frame.paragraphs:
        p.alignment = PP_ALIGN.RIGHT


def curto(n):
    if 'Western Asset' in n:
        return 'Western Asset Valuation FIA'
    return n if len(n) <= 62 else n[:60] + '…'


def remove(sh):
    sh._element.getparent().remove(sh._element)


def por_nome(slide, nome):
    return next(s for s in slide.shapes if s.name == nome)


def soma(classe, meses):
    v = [IL.get(m, {}).get('classes', {}).get(classe, 0.0) for m in meses]
    return sum(x['capt'] if isinstance(x, dict) else x for x in v)


def meses_ate(fim, n):
    a, m, out = fim.year, fim.month, []
    for _ in range(n):
        out.append(f'{a}{m:02d}')
        m -= 1
        if m == 0:
            a, m = a - 1, 12
    return out


exec(open(__import__('os').path.join(__import__('os').path.dirname(__file__) or '.', 'leitura.py'), encoding='utf-8').read())
ANB_NOS_GRAFICOS = False     # ANBIMA só no quadro de leitura
prs = Presentation(MOD)
S = prs.slides

# ---------- 1. capa ----------
texto(por_nome(S[0], 'CaixaDeTexto 2'), f'REUNIÃO DE PORTFÓLIO - {REUNIAO}')

# ---------- 4. captação da indústria por classe ----------
s = S[3]
CL = [('Renda Fixa', 'Fundo de Renda Fixa'), ('Cambial', 'Fundo Cambial'), ('Ações', 'Fundo de Ações'), ('Multimercado', 'Fundo Multimercado')]
per = [('Captação Mensal', meses_ate(REF, 1)), ('Captação Semestral', meses_ate(REF, 6)), ('Captação 12m', meses_ate(REF, 12)),
       (f'Captação Anual ({REF.year})', [f'{REF.year}{m:02d}' for m in range(1, REF.month + 1)]), ('Captação 24m', meses_ate(REF, 24))]
falta = sorted({m for _, ms in per for m in ms if m not in IL})
if falta:
    raise SystemExit(f'faltam meses na série da indústria: {falta}')
cab = [dict(CAB, t='Classe CVM do fundo (R$)')] + [dict(CAB, t=p[0]) for p in per]
lin = [cab]
CINZA_ANB = RGBColor(0x8C, 0x8C, 0x8C)
for k, n in CL:
    fz = ZEBRA if len(lin) % 2 == 0 else BRANCO
    lin.append([{'t': n + (' · CVM' if ANB_NOS_GRAFICOS else ''), 'f': fz, 'b': True, 'al': PP_ALIGN.LEFT}] + [sinal(v, br(v, 0), fz) for v in (soma(k, ms) for _, ms in per)])
    am, aa = anb(k, 'mes'), anb(k, 'ano')
    linha_a = [{'t': '      ANBIMA (oficial)', 'f': fz, 'c': CINZA_ANB, 'al': PP_ALIGN.LEFT, 's': 8}]
    for j in range(len(per)):
        v = am if j == 0 else aa if j == 3 else None
        linha_a.append(dict(sinal(v, br(v, 1) + ' bi', fz), s=8) if v is not None else {'t': 'n/d' if j in (0, 3) else '—', 'f': fz, 'c': CINZA_ANB, 's': 8})
    if ANB_NOS_GRAFICOS:
        lin.append(linha_a)
img = por_nome(s, 'Imagem 8')
tabela(s, img.left, Emu(1080000), img.width, Emu(2050000 if ANB_NOS_GRAFICOS else 1500000), lin, [1.45, 1, 1, 1, 1, 1], tam=8.5 if ANB_NOS_GRAFICOS else 9.5)
remove(img)
ytd = [soma(k, per[3][1]) for k, _ in CL]
gr = por_nome(s, 'Gráfico 9')
ch = gr.chart
ext = ch._chartSpace.find(qn('c:externalData'))
if ext is not None:                      # o gráfico do modelo aponta para uma planilha externa: passa a ter os dados embutidos
    rid = ext.get(qn('r:id'))
    ch._chartSpace.remove(ext)
    gr.chart_part.drop_rel(rid) if hasattr(gr.chart_part, 'drop_rel') else None
cd = CategoryChartData()
ya = [anb(k, 'ano') for k, _ in CL]
cd.categories = [f'{n}\nR$ {br(v / 1e9, 1)} bi' + (f' | ANBIMA {br(a, 1)}' if a is not None and ANB_NOS_GRAFICOS else '') for (_, n), v, a in zip(CL, ytd, ya)]
cd.add_series('CVM (cálculo próprio)', [v / 1e9 for v in ytd])
if ANB_NOS_GRAFICOS:
    cd.add_series('ANBIMA (oficial)', ya)
else:
    ya = [None] * len(CL)
ch.replace_data(cd)
pl4 = ch.plots[0]
pl4.has_data_labels = False
ser = pl4.series[0]
pl4.gap_width = 60
pl4.overlap = -10
for i, v in enumerate(ya):
    if v is None:
        continue
    pt = pl4.series[1].points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = RGBColor(0xB5, 0xB5, 0xB5) if v >= 0 else RGBColor(0xE8, 0x9A, 0x94)
ch.has_legend = ANB_NOS_GRAFICOS
if ch.has_legend:
  ch.legend.position = XL_LEGEND_POSITION.TOP
  ch.legend.include_in_layout = False
  ch.legend.font.size = Pt(8)
ch.value_axis.visible = False
for i, v in enumerate(ytd):
    pt = ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = RGBColor(0x40, 0x40, 0x40) if v >= 0 else VERM_T
    try:
        pt.data_label._remove_tx_rich() if hasattr(pt.data_label, '_remove_tx_rich') else None
    except Exception:
        pass
for sr_ in pl4.series:
    dls = sr_._element.find(qn('c:dLbls'))
    if dls is not None:
        sr_._element.remove(dls)
ch.category_axis.tick_labels.font.size = Pt(8)
ch.category_axis.tick_labels.font.bold = True
gr.top, gr.height = Emu(3600000), Emu(2500000)
gr.left, gr.width = Emu(450000), Emu(6900000)
bx = por_nome(s, 'Retângulo: Cantos Arredondados 10')
bx.top, bx.height = Emu(gr.top + int(gr.height * 0.10)), Emu(int(gr.height * 0.90))
bx.left = Emu(int(gr.left + gr.width * (0.04 + 0.92 * 2.5 / 4) - bx.width / 2))
cn = por_nome(s, 'Conector reto 27')
cn.left, cn.width, cn.top = Emu(450000), Emu(6900000), Emu(3560000)
quadro(s, 4, 7600000, 3280000, 4300000, 2850000, tam=8.5)
sub = por_nome(s, 'CaixaDeTexto 29')
texto(sub, f'CAPTAÇÃO LÍQUIDA EM {REF.year} (ATÉ {MES_AB[REF.month - 1].upper()})')
sub.text_frame.word_wrap = False
sub.left, sub.width, sub.top = Emu(450000), Emu(6900000), Emu(3220000)
sub.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
ch.category_axis.tick_label_position = XL_TICK_LABEL_POSITION.LOW
rodape(por_nome(s, 'CaixaDeTexto 3'), f'Fonte: CVM (cálculo próprio) e ANBIMA. Dados até {DATA_BR}.')
nota(s, 'Como conferir: CVM, Informe Diário (dados.cvm.gov.br › Fundos de Investimento › Informe Diário, arquivos inf_diario_fi_AAAAMM.zip) e Cadastro de fundos (registro_fundo_classe.zip e cad_fi.csv). Captação = soma de aplicações − resgates do dia '
        '(CAPTC_DIA − RESG_DIA) dos fundos de cada classe CVM, sem fundos de cotas. ANBIMA: Boletim de Fundos de Investimento (data.anbima.com.br › Publicações); '
        'n/d = não divulgado no boletim. Planilha de conferência: abas Industria e ANBIMA.')

# ---------- 5. fundos de ações: captação anual ----------
s = S[4]
anos = list(range(2008, REF.year + 1))
val = [soma('Ações', [f'{a}{m:02d}' for m in range(1, 13) if f'{a}{m:02d}' <= f'{REF:%Y%m}']) / 1e9 for a in anos]
img = por_nome(s, 'Imagem 2')
img.left, img.width, img.top, img.height = Emu(200000), Emu(7900000), Emu(1700000), Emu(4250000)
cd = CategoryChartData()
cd.categories = [str(a) if a < REF.year else f'{a}*' for a in anos]
cd.add_series('Captação líquida (R$ bi)', val)
anb_ano = {}
if ANB:
    anb_ano[REF.year] = anb('Ações', 'ano')
    if ANB.get('anterior'):
        anb_ano[ANB['anterior']['ano']] = ANB['anterior']['Ações']
if anb_ano and ANB_NOS_GRAFICOS:
    cd.add_series('ANBIMA (oficial)', [anb_ano.get(a) for a in anos])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, img.left, img.top, img.width, img.height, cd)
c = gf.chart
c.has_legend = False
c.font.size, c.font.name = Pt(9), 'Arial'
va = c.value_axis
va.has_major_gridlines = True
va.major_gridlines.format.line.color.rgb = RGBColor(0xE5, 0xE5, 0xE5)
va.tick_labels.font.size = Pt(9)
va.tick_labels.number_format, va.tick_labels.number_format_is_linked = '#,##0', False
va.format.line.fill.background()
va.has_title = True
va.axis_title.text_frame.text = 'R$ bilhões'
va.axis_title.text_frame.paragraphs[0].runs[0].font.size = Pt(9)
ca = c.category_axis
ca.tick_labels.font.size = Pt(8.5)
ca.format.line.color.rgb = RGBColor(0x7F, 0x7F, 0x7F)
ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
pl = c.plots[0]
pl.gap_width = 60
pl.has_data_labels = True
pl.data_labels.number_format, pl.data_labels.number_format_is_linked = '#,##0.0', False
pl.data_labels.font.size, pl.data_labels.font.bold = Pt(8), True
pl.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
ser = pl.series[0]
ser.invert_if_negative = False
for i, v in enumerate(val):
    pt = ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = RGBColor(0x40, 0x40, 0x40) if v >= 0 else VERM_T
if anb_ano and ANB_NOS_GRAFICOS:
    pl.overlap = 0
    s2 = pl.series[1]
    s2.invert_if_negative = False
    s2.format.fill.solid()
    s2.format.fill.fore_color.rgb = RGBColor(0xE8, 0x9A, 0x94)
    c.has_legend = True
    c.legend.position = XL_LEGEND_POSITION.TOP
    c.legend.include_in_layout = False
    c.legend.font.size = Pt(8)
remove(img)
sub = por_nome(s, 'CaixaDeTexto 8')
texto(sub, 'FUNDOS DE AÇÕES - CAPTAÇÃO LÍQUIDA POR ANO')
sub.text_frame.word_wrap = False
sub.left, sub.width = Emu(200000), Emu(7900000)
cn = por_nome(s, 'Conector reto 7')
cn.left, cn.width = Emu(400000), Emu(7500000)
sub.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
c.has_title = False
# sequência negativa recente para a legenda e o destaque
neg = 0
for v in reversed(val):
    if v < 0:
        neg += 1
    else:
        break
ini_neg = anos[-neg] if neg else None
leg = (f'Legenda: Captação líquida anual dos fundos de ações (classe CVM, sem fundos de cotas), em R$ bilhões (* até {MES_AB[REF.month - 1].lower()}/{REF.year}). '
       + (f'A série está negativa desde {ini_neg}: '
          f'{br(sum(val[-neg:]), 1)} bi acumulados no período, sendo {br(val[-1], 1)} bi em {REF.year} até {MES_AB[REF.month - 1].lower()}.' if neg else
          f'Em {REF.year}, até {MES_AB[REF.month - 1].lower()}, a captação foi de {br(val[-1], 1)} bi.'))
remove(por_nome(s, 'CaixaDeTexto 9'))
quadro(s, 5, 8350000, 1150000, 3600000, 4900000, tam=9.5)
dest = por_nome(s, 'Retângulo: Cantos Arredondados 10')
if neg:
    # coloca o destaque sobre os anos negativos (área de plotagem aproximada: 4% a 99% da largura)
    x0 = img.left + int(img.width * 0.08)
    passo = (img.width * 0.91) / len(anos)
    dest.left = int(x0 + passo * (len(anos) - neg) - passo * 0.1)
    dest.width = int(passo * neg + passo * 0.2)
    dest.top, dest.height = img.top + int(img.height * 0.02), int(img.height * 0.96)
else:
    remove(dest)
rodape(por_nome(s, 'CaixaDeTexto 3'), f'Fonte: CVM (cálculo próprio) e ANBIMA. Dados até {DATA_BR}.')
nota(s, 'Como conferir: CVM, Informe Diário (dados.cvm.gov.br › Fundos de Investimento › Informe Diário, arquivos inf_diario_fi_AAAAMM.zip). Soma, ano a ano, da captação líquida dos fundos de ações (classe CVM), sem fundos de cotas. '
        'ANBIMA: Boletim de Fundos de Investimento (dez/{} e {}), classe Ações. Planilha de conferência: abas Industria e ANBIMA.'.format(REF.year - 1, MES_AB[REF.month - 1].lower() + '/' + str(REF.year)))

# ---------- 6. ranking de captação dos peers ----------
s = S[5]
P = [r for r in D['peers'] if not r.get('idx')]
P.sort(key=lambda r: -r['pct'])
for i, r in enumerate(P):
    r['rk_capt'] = i + 1
cabc = [dict(CAB, t=x) for x in ('Fundo', '% do PL', f'Captação líquida {REF.year} (R$)', 'Rk')]
def linha_capt(r):
    st_ = bool(r.get('set'))
    nf = AMARELO if st_ else ZEBRA if r['rk_capt'] % 2 == 0 else BRANCO
    return [{'t': curto(r['nome']), 'f': nf, 's': 7, 'b': st_, 'al': PP_ALIGN.LEFT}, sinal(r['pct'], br(r['pct'], 1) + '%', nf, st_),
            sinal(r['capt'], br(r['capt'], 0), nf, st_), {'t': r['rk_capt'], 'f': nf, 'c': PRETO if st_ else CINZA_T, 'b': st_}]
meio = (len(P) + 1) // 2
i1, i2 = por_nome(s, 'Imagem 1'), por_nome(s, 'Imagem 2')
alt = 4430000
for img, parte, x in ((i1, P[:meio], 100000), (i2, P[meio:], 12192000 - 100000 - 5900000)):
    L = [cabc] + [linha_capt(r) for r in parte]
    while len(L) < meio + 1:
        L.append([''] * 4)
    tabela(s, x, 1700000, 5900000, alt, L, [3.2, 0.9, 1.6, 0.45], tam=7.5)
    remove(img)
rodape(por_nome(s, 'CaixaDeTexto 8'))
nota(s, f'Como conferir: CVM, Informe Diário (dados.cvm.gov.br › Fundos de Investimento › Informe Diário, arquivos inf_diario_fi_AAAAMM.zip); a cota e o patrimônio de cada fundo também aparecem na consulta por CNPJ em cvmweb.cvm.gov.br. '
        f'% do PL = captação líquida de 01/01 a {DATA_BR} ÷ patrimônio em 31/12/{REF.year - 1}. Planilha de conferência: aba Peers.')
quadro(s, 6, 250000, 960000, 11690000, 680000, faixa=True, tam=7.5)

# ---------- 7. resultados: desempenho mensal ----------
s = S[6]
M = {x['m']: x for x in D['mensal']}
titulo = por_nome(s, 'Título 1')
texto(titulo, f'Resultados - {MES_AB[REF.month - 1]}/{str(REF.year)[2:]}')
anos7 = list(range(REF.year - 3, REF.year + 1))
cab7 = [dict(CAB, t=x) for x in ['', ''] + MES_AB + ['No ano', 'Desde 2008']]
L = [cab7]
ini = D['mensal'][0]['m']
def acum(chave, ate):
    p = 1.0
    for x in D['mensal']:
        if x['m'] <= ate and x.get(chave) is not None:
            p *= 1 + x[chave] / 100
    return (p - 1) * 100
for a in anos7:
    for chave, nome in (('ret', NOME), ('ibov', 'Ibovespa')):
        row = [{'t': a if chave == 'ret' else '', 'f': INDICE, 'c': PRETO, 'b': True}, {'t': nome, 'f': BRANCO if chave == 'ret' else ZEBRA, 'b': chave == 'ret', 'al': PP_ALIGN.LEFT}]
        p, ult = 1.0, None
        for m in range(1, 13):
            k = f'{a}-{m:02d}'
            if k in M and k <= f'{REF:%Y-%m}':
                v = M[k][chave]
                p *= 1 + v / 100
                ult = k
                row.append({'t': br(v), 'c': VERM_T if v < 0 else PRETO, 'f': BRANCO if chave == 'ret' else ZEBRA, 'b': chave == 'ret'})
            else:
                row.append({'t': '-', 'f': BRANCO if chave == 'ret' else ZEBRA})
        va_ = (p - 1) * 100
        row.append({'t': br(va_), 'b': True, 'c': VERM_T if va_ < 0 else PRETO, 'f': BRANCO if chave == 'ret' else ZEBRA})
        di = acum(chave, ult)
        row.append({'t': br(di), 'b': True, 'c': VERM_T if di < 0 else PRETO, 'f': BRANCO if chave == 'ret' else ZEBRA})
        L.append(row)
img = por_nome(s, 'Imagem 4')
img.top = Emu(1600000)
tx = s.shapes.add_textbox(img.left, img.top - 330000, img.width, 300000)
p = tx.text_frame.paragraphs[0]
r = p.add_run()
r.text = 'Desempenho Mensal (%)'
r.font.size, r.font.bold, r.font.name = Pt(12), True, 'Arial'
p.alignment = PP_ALIGN.CENTER
gf = tabela(s, img.left - 300000, img.top, img.width + 600000, int(img.height * 1.15), L, [0.55, 0.9] + [0.62] * 12 + [0.72, 0.9], tam=8.5)
remove(img)
# mescla o ano nas duas linhas
tb = gf.table
for i in range(1, len(L), 2):
    tb.cell(i, 0).merge(tb.cell(i + 1, 0))
nota(s, f'Como conferir: retorno do mês = cota do último dia útil do mês ÷ cota do último dia útil do mês anterior − 1 (CVM, Informe Diário (dados.cvm.gov.br › Fundos de Investimento › Informe Diário, arquivos inf_diario_fi_AAAAMM.zip); '
        f'cota líquida de taxas). Ibovespa: fechamento mensal (B3). "No ano" até {DATA_BR}; "Desde 2008" acumula desde {INI_BR}, '
        f'início da série do fundo nos arquivos da CVM. Planilha de conferência: aba Fundo_Mensal.', y=5950000)

quadro(s, 7, 1656810, 4250000, 8878380, 1450000, tam=9)

# ---------- 8. performance contra os peers ----------
s = S[7]
T = list(D['peers'])
for k in ('mes', 'ano'):
    for i, r in enumerate(sorted(T, key=lambda r: -r[k])):
        r['rk_' + k] = i + 1
T.sort(key=lambda r: r['rk_ano'])
cab8 = [dict(CAB, t=x) for x in ('Fundo', f'{MES_AB[REF.month - 1]}/{str(REF.year)[2:]} (%)', 'Rk', f'{REF.year} (%)', 'Rk')]
def linha8(r, i):
    st_, ix = bool(r.get('set')), bool(r.get('idx'))
    nf = AMARELO if st_ else INDICE if ix else ZEBRA if i % 2 else BRANCO
    b = st_ or ix
    return [{'t': curto(r['nome']), 'f': nf, 's': 7, 'b': b, 'al': PP_ALIGN.LEFT}, sinal(r['mes'], br(r['mes']), nf, b),
            {'t': r['rk_mes'], 'f': nf, 'c': PRETO if b else CINZA_T, 'b': b},
            sinal(r['ano'], br(r['ano']), nf, b), {'t': r['rk_ano'], 'f': nf, 'c': PRETO if b else CINZA_T, 'b': b}]
meio = (len(T) + 1) // 2
for img, parte, off in ((por_nome(s, 'Imagem 5'), T[:meio], 0), (por_nome(s, 'Imagem 7'), T[meio:], meio)):
    Lx = [cab8] + [linha8(r, off + i) for i, r in enumerate(parte)]
    while len(Lx) < meio + 1:
        Lx.append([''] * 5)
    tabela(s, img.left, 1690000, img.width, 4400000, Lx, [3.0, 1.0, 0.45, 1.0, 0.45], tam=7.5)
    remove(img)
st = next(r for r in T if r.get('set'))
ib = next(r for r in T if r['nome'] == 'IBOV')
remove(por_nome(s, 'CaixaDeTexto 8'))
quadro(s, 8, 150000, 960000, 11916000, 680000, faixa=True, tam=7.5)
(lambda *a: None)(
      f'Cotas até {DATA_BR}. {NOME}: {br(st["mes"])}% no mês ({st["rk_mes"]}º) e {br(st["ano"])}% em {REF.year} ({st["rk_ano"]}º de {len(T)}). '
      f'Ibovespa: {br(ib["mes"])}% e {br(ib["ano"])}%.')
rodape(por_nome(s, 'CaixaDeTexto 1'))
nota(s, f'Como conferir: CVM, Informe Diário (dados.cvm.gov.br › Fundos de Investimento › Informe Diário, arquivos inf_diario_fi_AAAAMM.zip). Mês = cota de {DATA_BR} ÷ cota do último dia útil do mês anterior − 1; ano = cota de {DATA_BR} ÷ cota de 31/12/{REF.year - 1} − 1. '
        f'Ibovespa: B3. CDI: Banco Central (SGS 4391). Rk 1 = maior retorno (inclui IBOV e CDI). Planilha de conferência: aba Peers.', y=6110000)

# ---------- apêndice: fontes e metodologia ----------
modelo = S[3]
ap = prs.slides.add_slide(modelo.slide_layout)
for nm in ('CaixaDeTexto 4', 'Conector reto 5'):
    ap.shapes._spTree.append(copy.deepcopy(por_nome(modelo, nm)._element))
texto(por_nome(ap, 'CaixaDeTexto 4'), 'FONTES E METODOLOGIA')
BLOCOS = [
    ('Onde estão os dados', [
        'CVM, Informe Diário: cota, patrimônio, aplicações e resgates de cada fundo, todo dia. dados.cvm.gov.br › Fundos de Investimento › Informe Diário (arquivos mensais inf_diario_fi_AAAAMM.zip; até 2020, arquivos anuais na pasta HIST).',
        'CVM, Cadastro de fundos: classe CVM e se o fundo é de cotas. registro_fundo_classe.zip (Resolução 175) e cad_fi.csv (fundos antigos).',
        'Consulta de um fundo: cvmweb.cvm.gov.br › Fundos registrados › busca pelo CNPJ › Informe Diário.',
        'Ibovespa: fechamento mensal do índice (B3). CDI: Banco Central, SGS série 4391.',
        'ANBIMA, Boletim de Fundos de Investimento (data.anbima.com.br › Publicações), publicado no 5º dia útil: captação por classe ANBIMA, usada nos slides 4 e 5 como referência oficial ao lado do cálculo da CVM.',
    ]),
    ('Como cada número foi calculado', [
        'Captação líquida = soma no período de (aplicações − resgates) do Informe Diário.',
        'Indústria por classe: todos os fundos da classe CVM, sem fundos de cotas, para não contar duas vezes o mesmo dinheiro. Fundos sem cadastro ficam de fora.',
        f'Retorno = cota final ÷ cota inicial − 1 (cotas líquidas de taxas). Mês: desde o último dia útil do mês anterior; ano: desde 31/12/{REF.year - 1}.',
        f'% do PL = captação líquida do ano ÷ patrimônio em 31/12/{REF.year - 1}. Rankings: 1 = maior valor.',
    ]),
    ('Como conferir', [
        'A planilha de conferência que acompanha esta apresentação traz os dados brutos e as fórmulas de cada slide (abas Industria, Peers e Fundo_Mensal).',
        'Para checar uma cota, abra o fundo na consulta da CVM pelo CNPJ (listado na aba Peers) e compare a cota e o patrimônio da data.',
        'Os números podem diferir de Com Dinheiro, BTG ou ANBIMA, que tratam de outro jeito fundos de cotas, exclusivos e previdência.',
    ]),
]
tx = ap.shapes.add_textbox(Emu(900000), Emu(1150000), Emu(10400000), Emu(5100000))
tf = tx.text_frame
tf.word_wrap = True
primeiro = True
for tit, itens in BLOCOS:
    p = tf.paragraphs[0] if primeiro else tf.add_paragraph()
    primeiro = False
    p.space_before = Pt(10)
    r = p.add_run()
    r.text = tit.upper()
    r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(12), True, 'Arial', PRETO
    for it in itens:
        p = tf.add_paragraph()
        p.space_before = Pt(4)
        r = p.add_run()
        r.text = '•  ' + it
        r.font.size, r.font.name, r.font.color.rgb = Pt(10.5), 'Arial', RGBColor(0x40, 0x40, 0x40)
# coloca o apêndice antes do último sumário
lst = prs.slides._sldIdLst
ids = list(lst)
lst.remove(ids[-1])
lst.insert(len(ids) - 2, ids[-1])

def sem_inverter(prs):
    """Barras negativas: o PowerPoint pinta de branco quando o ponto não diz invertIfNegative=0."""
    for sl in prs.slides:
        for sh in sl.shapes:
            if getattr(sh, 'has_chart', False) and sh.has_chart:
                for dpt in sh.chart._chartSpace.iter(qn('c:dPt')):
                    for x in dpt.findall(qn('c:invertIfNegative')):
                        dpt.remove(x)
                    el = etree.Element(qn('c:invertIfNegative')); el.set('val', '0')
                    dpt.find(qn('c:idx')).addnext(el)


sem_inverter(prs)
prs.save(OUT)
print('ok', OUT, REUNIAO)
