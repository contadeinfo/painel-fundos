"""Atualiza a apresentação da Reunião de Portfólio com os números do mês.

Uso: python3 monta.py MODELO.pptx SAIDA.pptx dados.json industria_longa.json
"""
import sys, json, copy, datetime as dt
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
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


# =====================================================================
# VERSÃO ALTERNATIVA DE DESIGN — mesma máscara (logo, títulos, linha, rodapé), novo conteúdo visual
# =====================================================================
import re
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import XyChartData
from pptx.enum.chart import XL_MARKER_STYLE, XL_LEGEND_POSITION

INK, GRAFITE, MEIO, CLARO = RGBColor(0x1A, 0x1A, 0x1A), RGBColor(0x40, 0x40, 0x40), RGBColor(0x9A, 0x9A, 0x9A), RGBColor(0xF3, 0xF3, 0xF3)
OURO, OURO_CL = RGBColor(0xB8, 0x8A, 0x1E), RGBColor(0xF6, 0xEC, 0xD2)
POS, NEG = RGBColor(0x2E, 0x7D, 0x4F), RGBColor(0xC0, 0x39, 0x2B)
LINHA = RGBColor(0xDD, 0xDD, 0xDD)
CV = 'CVM, Informe Diário (dados.cvm.gov.br › Fundos de Investimento › Informe Diário, arquivos inf_diario_fi_AAAAMM.zip)'


def abrevia(n):
    if 'Western Asset' in n:
        return 'Western Asset Valuation'
    x = n
    for p in [r'\s*-?\s*Resp(\.|onsabilidade)?\s+Limitada', r'FIF em Cotas de FI em Ações', r'FIF em Cotas de FIA', r'FIF da CIC em Ações',
              r'FIF\s*-\s*CIC (em|de) Ações', r'FIF CIC em Ações', r'FIC de Ações', r'FIF\s*-\s*CIA', r'FICFIFA', r'FICFIF', r'FIFA', r'\bFIF\b', r'\bFIA\b']:
        x = re.sub(p, '', x)
    x = re.sub(r'\s*-\s*$', '', re.sub(r'\s+', ' ', x)).strip(' -')
    for a, b in (('Spx', 'SPX'), ('Jgp', 'JGP'), ('Gti', 'GTI'), ('Sfa', 'SFA'), ('Arx', 'ARX'), ('Ipg', 'IPG'), ('Fvl', 'FVL'), (' Gt', ' GT')):
        x = re.sub(r'\b' + a.strip() + r'\b', b.strip(), x)
    return x or n


def heat(v, vmax, base=BRANCO):
    """Cor de fundo proporcional ao valor: verde (positivo) ou vermelho (negativo), suave."""
    if vmax <= 0:
        return base
    t = max(-1.0, min(1.0, v / vmax))
    alvo = (0x6A, 0xB0, 0x86) if t >= 0 else (0xE0, 0x7B, 0x70)
    a = abs(t) ** 0.8 * 0.85
    return RGBColor(*(int(255 + (c - 255) * a) for c in alvo))


def caixa(slide, x, y, w, h, fundo=CLARO, borda=None, raio=0.08):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Emu(x), Emu(y), Emu(w), Emu(h))
    sh.adjustments[0] = raio
    sh.fill.solid()
    sh.fill.fore_color.rgb = fundo
    if borda:
        sh.line.color.rgb = borda
        sh.line.width = Pt(1.5)
    else:
        sh.line.fill.background()
    sh.shadow.inherit = False
    sh.text_frame.text = ''
    return sh


def escreve(slide, x, y, w, h, partes, al=PP_ALIGN.LEFT, anc=MSO_ANCHOR.TOP):
    """partes: lista de parágrafos; cada parágrafo é lista de (texto, tamanho, negrito, cor)."""
    tx = slide.shapes.add_textbox(Emu(x), Emu(y), Emu(w), Emu(h))
    tf = tx.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anc
    tf.margin_left = tf.margin_right = Emu(40000)
    tf.margin_top = tf.margin_bottom = Emu(0)
    for i, par in enumerate(partes):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = al
        for t, sz, b, cor in par:
            r = p.add_run()
            r.text = t
            r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(sz), b, 'Arial', cor
    return tx


def kpi(slide, x, y, w, h, rotulo, valor, sub='', cor=INK, destaque=False):
    caixa(slide, x, y, w, h, OURO_CL if destaque else CLARO, OURO if destaque else None)
    if destaque:
        fita = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(x + 120000), Emu(y + 110000), Emu(36000), Emu(h - 220000))
        fita.fill.solid(); fita.fill.fore_color.rgb = OURO; fita.line.fill.background()
    pp = [[(rotulo.upper(), 7.5, True, MEIO if not destaque else OURO)], [(valor, 17, True, cor)]]
    if sub:
        pp.append([(sub, 7.5, False, GRAFITE)])
    escreve(slide, x + 200000, y + 70000, w - 260000, h - 120000, pp, anc=MSO_ANCHOR.MIDDLE)


def eixo_limpo(c, fmt='#,##0', tam=8):
    c.font.size, c.font.name = Pt(tam), 'Arial'
    c.has_legend = False
    c.has_title = False
    cax = c._chartSpace.find('.//' + qn('c:catAx'))
    if cax is not None:                       # mostra todos os rótulos (sem pular nomes)
        for tg in ('c:tickLblSkip', 'c:tickMarkSkip'):
            for x in cax.findall(qn(tg)):
                cax.remove(x)
        nl = cax.find(qn('c:noMultiLvlLbl'))
        for tg in ('c:tickLblSkip', 'c:tickMarkSkip'):
            el = etree.Element(qn(tg)); el.set('val', '1')
            if nl is not None:
                nl.addprevious(el)
            else:
                cax.append(el)
    va = c.value_axis
    va.has_major_gridlines = True
    va.major_gridlines.format.line.color.rgb = RGBColor(0xEC, 0xEC, 0xEC)
    va.tick_labels.font.size = Pt(tam)
    va.tick_labels.font.color.rgb = MEIO
    va.tick_labels.number_format, va.tick_labels.number_format_is_linked = fmt, False
    va.format.line.fill.background()
    ca = c.category_axis
    ca.tick_labels.font.size = Pt(tam)
    ca.tick_labels.font.color.rgb = GRAFITE
    ca.format.line.color.rgb = RGBColor(0xBF, 0xBF, 0xBF)
    ca.has_major_gridlines = False
    return va, ca


def subtitulo(slide, x, y, w, txt, sz=10.5):
    escreve(slide, x, y, w, 260000, [[(txt.upper(), sz, True, INK)]])
    ln = slide.shapes.add_connector(1, Emu(x + 40000), Emu(y + 285000), Emu(x + w), Emu(y + 285000))
    ln.line.color.rgb = LINHA
    ln.line.width = Pt(0.75)


def bi(v, d=1):
    if abs(v) < 1e8:
        return ('+' if v > 0 else '') + br(v / 1e6, 0) + ' mi'
    return ('+' if v > 0 else '') + br(v / 1e9, d) + ' bi'


def pct(v, d=2, sinal_=True):
    return (('+' if v > 0 and sinal_ else '') + br(v, d) + '%')


# ---------- 4. indústria por classe ----------
s = S[3]
CL = [('Renda Fixa', 'Renda Fixa'), ('Multimercado', 'Multimercado'), ('Ações', 'Ações'), ('Cambial', 'Cambial')]
per = [('Mês', meses_ate(REF, 1)), ('6 meses', meses_ate(REF, 6)), ('12 meses', meses_ate(REF, 12)),
       (f'{REF.year}', [f'{REF.year}{m:02d}' for m in range(1, REF.month + 1)]), ('24 meses', meses_ate(REF, 24))]
falta = sorted({m for _, ms in per for m in ms if m not in IL})
if falta:
    raise SystemExit(f'faltam meses na série da indústria: {falta}')
for nm in ('Imagem 8', 'Gráfico 9', 'Retângulo: Cantos Arredondados 10', 'CaixaDeTexto 29', 'Conector reto 27', 'CaixaDeTexto 2'):
    remove(por_nome(s, nm))
V = {k: [soma(k, ms) for _, ms in per] for k, _ in CL}
# cartões: captação no ano por classe
x, w, g = 450000, 2700000, 140000
for i, (k, n) in enumerate(CL):
    v = V[k][3]
    kpi(s, x + i * (w + g), 1080000, w, 900000, f'{n} · {REF.year} até {MES_AB[REF.month - 1].lower()}', 'R$ ' + bi(v),
        f'no mês {bi(V[k][0])} · em 12 meses {bi(V[k][2])}' + ((f'\nANBIMA (oficial): {"+" if anb(k, "ano") > 0 else ""}{br(anb(k, "ano"), 1)} bi no ano' if anb(k, 'ano') is not None else '\nANBIMA: não divulgado') if ANB_NOS_GRAFICOS else ''),
        POS if v >= 0 else NEG, destaque=(k == 'Ações'))
# mapa de calor: classe x período, em R$ bilhões
subtitulo(s, 450000, 2140000, 5500000, 'Captação líquida por período (R$ bilhões)')
vmax = max(abs(v) for k in V for v in V[k])
L = [[dict(CAB, t='Classe CVM')] + [dict(CAB, t=p) for p, _ in per]]
for k, n in CL:
    row = [{'t': n, 'f': OURO_CL if k == 'Ações' else BRANCO, 'b': True, 'al': PP_ALIGN.LEFT}]
    row[0]['t'] = n + (' · CVM' if ANB_NOS_GRAFICOS else '')
    for v in V[k]:
        row.append({'t': bi(v).replace(' bi', ''), 'f': heat(v, vmax * 0.6), 'c': INK, 'b': k == 'Ações'})
    L.append(row)
    ra = [{'t': '   ANBIMA', 'f': BRANCO, 'c': MEIO, 'al': PP_ALIGN.LEFT, 's': 8}]
    for j in range(len(per)):
        x_ = anb(k, 'mes') if j == 0 else anb(k, 'ano') if j == 3 else None
        ra.append({'t': (('+' if x_ > 0 else '') + br(x_, 1)) if x_ is not None else ('n/d' if j in (0, 3) else '—'),
                   'f': BRANCO, 'c': (POS if x_ >= 0 else NEG) if x_ is not None else MEIO, 's': 8, 'b': x_ is not None})
    if ANB_NOS_GRAFICOS:
        L.append(ra)
tabela(s, 450000, 2480000, 5500000, 2050000 if ANB_NOS_GRAFICOS else 1750000, L, [1.45 if ANB_NOS_GRAFICOS else 1.3, 1, 1, 1, 1, 1], tam=8.5 if ANB_NOS_GRAFICOS else 10, bordas='FFFFFF')
# barras mês a mês: fundos de ações nos últimos 24 meses
subtitulo(s, 6250000, 2140000, 5500000, 'Fundos de ações · captação mês a mês (R$ bi)')
m24 = list(reversed(meses_ate(REF, 24)))
vals = [soma('Ações', [m]) / 1e9 for m in m24]
cd = CategoryChartData()
cd.categories = [f'{MES_AB[int(m[4:]) - 1]}/{m[2:4]}' for m in m24]
cd.add_series('Ações', vals)
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Emu(6200000), Emu(2480000), Emu(5600000), Emu(3550000), cd)
c = gf.chart
va, ca = eixo_limpo(c, '#,##0.0', 7.5)
ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
ca.tick_labels.font.size = Pt(6.5)
pl = c.plots[0]
pl.gap_width = 45
ser = pl.series[0]
ser.invert_if_negative = False
for i, v in enumerate(vals):
    pt = ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = POS if v >= 0 else NEG
for i, v in enumerate(vals):                 # valor em cada barra; o último mês em destaque
    ult_ = i == len(vals) - 1
    dl_ = ser.points[i].data_label
    dl_.has_text_frame = True
    dl_.text_frame.text = br(v, 1)
    dl_.position = XL_LABEL_POSITION.OUTSIDE_END
    rr = dl_.text_frame.paragraphs[0].runs[0]
    rr.font.size, rr.font.bold = Pt(7.5 if ult_ else 6), ult_
    rr.font.color.rgb = INK if ult_ else GRAFITE
neg_m = sum(1 for v in vals if v < 0)
quadro(s, 4, 450000, 4600000, 5500000, 1560000, acento=OURO, tam=7)
rodape(por_nome(s, 'CaixaDeTexto 3'), f'Fonte: CVM (cálculo próprio) e ANBIMA. Dados até {DATA_BR}.')
nota(s, f'Como conferir: {CV} e Cadastro de fundos (registro_fundo_classe.zip e cad_fi.csv). Captação = soma de aplicações − resgates do dia '
        '(CAPTC_DIA − RESG_DIA) dos fundos de cada classe CVM, sem fundos de cotas. ANBIMA: Boletim de Fundos de Investimento (data.anbima.com.br); n/d = não divulgado. Planilha de conferência: abas Industria e ANBIMA.')

# ---------- 5. fundos de ações por ano ----------
s = S[4]
anos = list(range(2008, REF.year + 1))
val = [soma('Ações', [f'{a}{m:02d}' for m in range(1, 13) if f'{a}{m:02d}' <= f'{REF:%Y%m}']) / 1e9 for a in anos]
for nm in ('Imagem 2', 'Retângulo: Cantos Arredondados 10', 'Conector reto 7', 'CaixaDeTexto 9', 'CaixaDeTexto 8'):
    remove(por_nome(s, nm))
neg = 0
for v in reversed(val):
    if v < 0:
        neg += 1
    else:
        break
CX, CY, CW, CH = 300000, 1450000, 8350000, 3700000
subtitulo(s, 450000, 1060000, 8200000, 'Fundos de ações · captação líquida por ano (R$ bilhões)')
# faixa sombreada atrás dos anos negativos
if neg:
    passo = (CW * 0.925) / len(anos)
    x0 = CX + CW * 0.06 + passo * (len(anos) - neg)
    fx = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Emu(int(x0)), Emu(CY + 60000), Emu(int(passo * neg)), Emu(CH - 300000))
    fx.fill.solid(); fx.fill.fore_color.rgb = RGBColor(0xFB, 0xEC, 0xEA); fx.line.fill.background()
    escreve(s, int(x0), CY + 80000, int(passo * neg), 250000, [[(f'{neg} anos seguidos de saída', 8, True, NEG)]], al=PP_ALIGN.CENTER)
cd = CategoryChartData()
cd.categories = [str(a) if a < REF.year else f'{a}*' for a in anos]
cd.add_series('Ações', val)
anb_ano = {}
if ANB:
    anb_ano[REF.year] = anb('Ações', 'ano')
    if ANB.get('anterior'):
        anb_ano[ANB['anterior']['ano']] = ANB['anterior']['Ações']
if anb_ano and ANB_NOS_GRAFICOS:
    cd.add_series('ANBIMA (oficial)', [anb_ano.get(a_) for a_ in anos])
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Emu(CX), Emu(CY), Emu(CW), Emu(CH), cd)
c = gf.chart
va, ca = eixo_limpo(c, '#,##0', 8)
ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
c.plots[0].gap_width = 35
c.plots[0].has_data_labels = True
dl = c.plots[0].data_labels
dl.number_format, dl.number_format_is_linked = '#,##0.0', False
dl.font.size, dl.font.bold, dl.font.color.rgb = Pt(7.5), True, GRAFITE
dl.position = XL_LABEL_POSITION.OUTSIDE_END
ser = c.plots[0].series[0]
ser.invert_if_negative = False
imax, imin = val.index(max(val)), val.index(min(val))
for i, v in enumerate(val):
    pt = ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = (INK if i == imax else RGBColor(0x6E, 0x6E, 0x6E)) if v >= 0 else (NEG if i == imin else RGBColor(0xE0, 0x8A, 0x80))
if anb_ano and ANB_NOS_GRAFICOS:
    c.plots[0].overlap = 0
    s2 = c.plots[0].series[1]
    s2.invert_if_negative = False
    s2.format.fill.solid()
    s2.format.fill.fore_color.rgb = OURO
    c.has_legend = True
    c.legend.position = XL_LEGEND_POSITION.TOP
    c.legend.include_in_layout = False
    c.legend.font.size = Pt(8)
# painel lateral
ac_neg = sum(val[-neg:]) if neg else 0
boom = [v for a, v in zip(anos, val) if v > 0 and a >= 2017]
X2, W2 = 8850000, 3050000
kpi(s, X2, 1150000, W2, 980000, f'{REF.year} até {MES_AB[REF.month - 1].lower()}', 'R$ ' + br(val[-1], 1) + ' bi', 'captação líquida no ano', NEG if val[-1] < 0 else POS, destaque=True)
if neg:
    kpi(s, X2, 2240000, W2, 980000, f'Acumulado desde {anos[-neg]}', 'R$ ' + br(ac_neg, 1) + ' bi', f'{neg} anos consecutivos de resgates', NEG)
kpi(s, X2, 3330000, W2, 980000, f'Pico · {anos[imax]}', 'R$ ' + br(max(val), 1) + ' bi', 'maior entrada da série', INK)
kpi(s, X2, 4420000, W2, 980000, f'Pior ano · {anos[imin]}', 'R$ ' + br(min(val), 1) + ' bi', 'maior saída da série', NEG)
escreve(s, X2, 5480000, W2, 600000, [[('* até ' + f'{MES_AB[REF.month - 1].lower()}/{REF.year}. Classe CVM "Ações", sem fundos de cotas.', 7.5, False, MEIO)]])
quadro(s, 5, 300000, 5220000, 8350000, 900000, acento=OURO, faixa=True, tam=7.5)
rodape(por_nome(s, 'CaixaDeTexto 3'), f'Fonte: CVM (cálculo próprio) e ANBIMA. Dados até {DATA_BR}.')
nota(s, f'Como conferir: {CV}. Soma, ano a ano, da captação líquida dos fundos de ações (classe CVM), sem fundos de cotas. '
        'ANBIMA: Boletim de Fundos de Investimento, classe Ações. Planilha de conferência: abas Industria e ANBIMA.')

# ---------- 6. ranking de captação dos peers ----------
s = S[5]
P = [r for r in D['peers'] if not r.get('idx')]
P.sort(key=lambda r: -r['pct'])
for i, r in enumerate(P):
    r['rk_capt'] = i + 1
for nm in ('Imagem 1', 'Imagem 2'):
    remove(por_nome(s, nm))
subtitulo(s, 300000, 1000000, 8150000, f'Captação líquida em {REF.year} em % do patrimônio de 31/12/{REF.year - 1}')
cd = CategoryChartData()
ordem = list(reversed(P))          # gráfico de barras horizontais desenha de baixo para cima
cd.categories = [('►  ' + NOME_UP if r.get('set') else abrevia(r['nome'])) + f'  ({r["rk_capt"]}º)' for r in ordem]
LIM = 60.0
cd.add_series('% do PL', [max(-LIM, min(LIM, r['pct'])) for r in ordem])
gf = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Emu(250000), Emu(1330000), Emu(8250000), Emu(4850000), cd)
c = gf.chart
va, ca = eixo_limpo(c, '0"%"', 6.5)
va.minimum_scale, va.maximum_scale = -LIM - 15, LIM + 15
va.major_unit = 20
ca.tick_label_position = XL_TICK_LABEL_POSITION.LOW
ca.tick_labels.font.size = Pt(6)
c.plots[0].gap_width = 25
ser = c.plots[0].series[0]
ser.invert_if_negative = False
for i, r in enumerate(ordem):
    pt = ser.points[i]
    pt.format.fill.solid()
    pt.format.fill.fore_color.rgb = OURO if r.get('set') else (RGBColor(0x5E, 0x9E, 0x78) if r['pct'] >= 0 else RGBColor(0xD9, 0x7A, 0x6E))
    dlb = pt.data_label
    dlb.has_text_frame = True
    t = br(r['pct'], 1) + '%' + (' ›' if abs(r['pct']) > LIM else '')
    dlb.text_frame.text = t
    dlb.position = XL_LABEL_POSITION.OUTSIDE_END
    run = dlb.text_frame.paragraphs[0].runs[0]
    run.font.size, run.font.bold = Pt(6), bool(r.get('set'))
    run.font.color.rgb = OURO if r.get('set') else GRAFITE
st = next(r for r in P if r.get('set'))
pos = sum(1 for r in P if r['capt'] > 0)
med = sorted(r['pct'] for r in P)[len(P) // 2]
tot = sum(r['capt'] for r in P)
X2, W2 = 8750000, 3150000
kpi(s, X2, 1080000, W2, 1000000, f'{NOME} · posição no ranking', f'{st["rk_capt"]}º de {len(P)}', f'{pct(st["pct"], 1)} do PL · R$ {br(st["capt"] / 1e6, 1)} mi no ano', INK, destaque=True)
kpi(s, X2, 2180000, W2, 900000, 'Mediana dos peers', pct(med, 1), f'{NOME} {br(st["pct"] - med, 1)} p.p. acima da mediana' if st['pct'] >= med else f'{NOME} {br(med - st["pct"], 1)} p.p. abaixo da mediana', INK)
kpi(s, X2, 3180000, W2, 900000, 'Peers com entrada líquida', f'{pos} de {len(P)}', 'fundos com mais aplicações que resgates no ano', POS if pos > len(P) / 2 else NEG)
quadro(s, 6, X2, 4130000, W2, 1980000, acento=OURO, tam=7.5)
rodape(por_nome(s, 'CaixaDeTexto 8'))
nota(s, f'Como conferir: {CV}; a cota e o patrimônio de cada fundo também aparecem na consulta por CNPJ em cvmweb.cvm.gov.br. '
        f'% do PL = captação líquida de 01/01 a {DATA_BR} ÷ patrimônio em 31/12/{REF.year - 1}. Planilha de conferência: aba Peers.')

# ---------- 7. resultados ----------
s = S[6]
M = {x['m']: x for x in D['mensal']}
texto(por_nome(s, 'Título 1'), f'Resultados - {MES_AB[REF.month - 1]}/{str(REF.year)[2:]}')
img = por_nome(s, 'Imagem 4')
remove(img)


def acum(chave, de, ate):
    p = 1.0
    for x in D['mensal']:
        if de < x['m'] <= ate:
            p *= 1 + x[chave] / 100
    return (p - 1) * 100


km = f'{REF:%Y-%m}'
sm, im_ = M[km]['ret'], M[km]['ibov']
sa, ia = acum('ret', f'{REF.year - 1}-12', km), acum('ibov', f'{REF.year - 1}-12', km)
sd, idd = acum('ret', '0000', km), acum('ibov', '0000', km)
x, w, g = 700000, 3500000, 150000
for i, (rot, a, b) in enumerate(((f'{MESES[REF.month - 1]} de {REF.year}', sm, im_), (f'{REF.year} até {MES_AB[REF.month - 1].lower()}', sa, ia), (f'Desde {INI_BR}', sd, idd))):
    xx = x + i * (w + g)
    caixa(s, xx, 1000000, w, 1000000, OURO_CL if i == 0 else CLARO, OURO if i == 0 else None)
    dif = a - b
    escreve(s, xx + 150000, 1060000, w - 300000, 900000, [
        [(rot.upper(), 7.5, True, OURO if i == 0 else MEIO)],
        [(NOME + '  ', 9, True, INK), (pct(a), 17, True, POS if a >= 0 else NEG)],
        [(f'Ibovespa {pct(b)}   ·   ', 8, False, GRAFITE), (('+' if dif >= 0 else '') + br(dif) + ' p.p.' if i < 2 else f'{br(a / b, 1)}x o Ibov' if b > 0 else '', 8, True, POS if dif >= 0 else NEG)],
    ], anc=MSO_ANCHOR.MIDDLE)
# mapa de calor mensal
anos7 = list(range(REF.year - 3, REF.year + 1))
cab7 = [dict(CAB, t=t) for t in ['', ''] + MES_AB + ['Ano', 'Desde 2008']]
L = [cab7]
for a in anos7:
    for chave, nome in (('ret', NOME), ('ibov', 'Ibovespa')):
        eh = chave == 'ret'
        row = [{'t': a if eh else '', 'f': CLARO, 'c': INK, 'b': True}, {'t': nome, 'f': OURO_CL if eh else BRANCO, 'b': eh, 'al': PP_ALIGN.LEFT}]
        ult = None
        for m in range(1, 13):
            k = f'{a}-{m:02d}'
            if k in M and k <= km:
                v = M[k][chave]
                ult = k
                row.append({'t': br(v, 1), 'f': heat(v, 12) if eh else BRANCO, 'c': INK if eh else (NEG if v < 0 else GRAFITE), 'b': eh, 's': 8})
            else:
                row.append({'t': '', 'f': BRANCO})
        va_ = acum(chave, f'{a - 1}-12', ult)
        di = acum(chave, '0000', ult)
        row.append({'t': br(va_, 1), 'f': CLARO, 'c': NEG if va_ < 0 else INK, 'b': True})
        row.append({'t': br(di, 1), 'f': CLARO, 'c': INK, 'b': eh})
        L.append(row)
subtitulo(s, 700000, 2180000, 10800000, f'Retorno mensal (%) · {NOME} x Ibovespa')
gf = tabela(s, 700000, 2550000, 10800000, 2450000, L, [0.5, 0.95] + [0.62] * 12 + [0.72, 0.9], tam=8, bordas='FFFFFF')
tb = gf.table
for i in range(1, len(L), 2):
    tb.cell(i, 0).merge(tb.cell(i + 1, 0))
# placar de meses
ganhou = sum(1 for k in M if f'{anos7[0]}-01' <= k <= km and M[k]['ret'] > M[k]['ibov'])
total = sum(1 for k in M if f'{anos7[0]}-01' <= k <= km)
quadro(s, 7, 700000, 5060000, 10800000, 860000, acento=OURO, faixa=True, tam=7.5)
nota(s, f'Como conferir: retorno do mês = cota do último dia útil do mês ÷ cota do último dia útil do mês anterior − 1 ({CV}; '
        f'cota líquida de taxas). Ibovespa: fechamento mensal (B3). Desde 2008 = acumulado desde {INI_BR}, início da série do fundo nos arquivos da CVM. '
        f'Planilha de conferência: aba Fundo_Mensal.', y=5980000)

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
quadro(s, 8, 150000, 960000, 11916000, 680000, acento=OURO, faixa=True, tam=7.5)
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
