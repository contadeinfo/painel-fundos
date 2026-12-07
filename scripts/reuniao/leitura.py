# Quadro "Leitura do slide": o que o slide mostra e as considerações, escritas a partir dos números.
# Executado dentro de monta.py e monta_alt.py (usa D, IL, REF, br, MES_AB, soma, meses_ate, Emu, Pt, RGBColor...).
from pptx.enum.shapes import MSO_SHAPE as _MS

_mes = MES_AB[REF.month - 1].lower()
import os as _os
try:
    ANB = json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(DADOS)), 'anbima.json'), encoding='utf-8'))
    if ANB.get('ref') != f'{REF:%Y-%m}':
        ANB = None
except Exception:
    ANB = None


def anb(cl, k):
    return ((ANB or {}).get('classes', {}).get(cl) or {}).get(k)
_ano = REF.year


def _b(v):
    return br(v / 1e9, 1)


def _soma_fic(cl, ms):
    return sum(IL.get(m, {}).get('com_fic', {}).get(cl, 0.0) for m in ms)


def _ytd():
    return [f'{_ano}{m:02d}' for m in range(1, REF.month + 1)]


def leitura_textos():
    T = {}
    # slide 4 — indústria por classe
    rf, mm, ac, ca = (soma(k, _ytd()) for k in ('Renda Fixa', 'Multimercado', 'Ações', 'Cambial'))
    rf_m = soma('Renda Fixa', meses_ate(REF, 1))
    m24 = meses_ate(REF, 24)
    neg24 = sum(1 for m in m24 if soma('Ações', [m]) < 0)
    ac_fic = _soma_fic('Ações', _ytd())
    T[4] = (f'Quanto dinheiro entrou (aplicações) menos saiu (resgates) dos fundos de cada classe CVM, em cinco janelas até {DATA_BR}.',
            [f'Renda fixa concentra a entrada do ano (R$ {_b(rf)} bi), apesar da saída de R$ {_b(rf_m)} bi em {_mes}.',
             f'Fundos de ações: R$ {_b(ac)} bi no ano e saída líquida em {neg24} dos últimos 24 meses.',
             f'Multimercado tem a maior saída do ano (R$ {_b(mm)} bi).',
             (f'Pela ANBIMA (dado oficial, com a classificação ANBIMA): ações {br(anb("Ações", "mes"), 1)} bi no mês e {br(anb("Ações", "ano"), 1)} bi no ano; '
              f'renda fixa {br(anb("Renda Fixa", "ano"), 1)} bi e multimercado {br(anb("Multimercado", "ano"), 1)} bi no ano. ' if ANB else '') +
             f'As fontes diferem no critério: a CVM aqui exclui fundos de cotas; a ANBIMA classifica e consolida do seu jeito.'])
    # slide 5 — ações por ano
    anos = list(range(2008, _ano + 1))
    val = {a: soma('Ações', [f'{a}{m:02d}' for m in range(1, 13) if f'{a}{m:02d}' <= f'{REF:%Y%m}']) for a in anos}
    neg = 0
    for a in reversed(anos):
        if val[a] < 0:
            neg += 1
        else:
            break
    boom = [a for a in anos if a >= 2017 and val[a] > 0 and a < _ano - neg + 1]
    soma_boom = sum(val[a] for a in boom)
    soma_neg = sum(val[a] for a in anos[-neg:]) if neg else 0
    T[5] = (f'A captação líquida de cada ano dos fundos de ações desde 2008 ({_ano} até {_mes}).',
            ([f'De {boom[0]} a {boom[-1]} entraram R$ {_b(soma_boom)} bi; o pico foi {max(val, key=val.get)} (R$ {_b(max(val.values()))} bi).'] if boom else []) +
            ([f'Desde {anos[-neg]} a classe só perde recursos: R$ {_b(soma_neg)} bi em {neg} anos, '
              f'devolvendo {br(-soma_neg / soma_boom * 100, 0)}% do que entrou no ciclo anterior.' if boom else
              f'Desde {anos[-neg]} a classe só perde recursos: R$ {_b(soma_neg)} bi em {neg} anos.'] if neg else []) +
            [f'{_ano} até {_mes}: R$ {_b(val[_ano])} bi, saída menor que a de {_ano - 1} (R$ {_b(val[_ano - 1])} bi).' if val[_ano] > val[_ano - 1] else
             f'{_ano} até {_mes}: R$ {_b(val[_ano])} bi, saída maior que a de {_ano - 1} (R$ {_b(val[_ano - 1])} bi).'] +
            ([f'Pela ANBIMA, a classe de ações perdeu R$ {br(-ANB["anterior"]["Ações"], 1)} bi em {ANB["anterior"]["ano"]} e R$ {br(-anb("Ações", "ano"), 1)} bi em {_ano} até {_mes}.']
             if ANB and ANB.get('anterior') else []))
    # slide 6 — captação dos peers
    P = sorted([r for r in D['peers'] if not r.get('idx')], key=lambda r: -r['pct'])
    st = next(r for r in P if r.get('set'))
    rk = P.index(st) + 1
    pos = sum(1 for r in P if r['capt'] > 0)
    med = sorted(r['pct'] for r in P)[len(P) // 2]
    piores = sum(1 for r in P if r['pct'] < st['pct'])
    T[6] = (f'Captação líquida de {_ano} de cada peer em % do patrimônio que o fundo tinha em 31/12/{_ano - 1}: mede quanto o fundo cresceu ou encolheu só por aplicações e resgates.',
            [f'{NOME} em {rk}º de {len(P)}: {br(st["pct"], 1)}% do PL (R$ {br(st["capt"] / 1e6, 1)} mi)' + (', praticamente estável no ano.' if abs(st['pct']) < 2 else '.'),
             f'{piores} dos {len(P)} peers perderam mais recursos, proporcionalmente; a mediana do grupo é {br(med, 1)}%.',
             f'Só {pos} peers tiveram mais aplicações que resgates — o mesmo movimento de saída que aparece na indústria.'])
    # slide 7 — resultados
    M = {x['m']: x for x in D['mensal']}
    km = f'{REF:%Y-%m}'

    def ac_(ch, de, ate):
        p = 1.0
        for x in D['mensal']:
            if de < x['m'] <= ate:
                p *= 1 + x[ch] / 100
        return (p - 1) * 100
    sm, im = M[km]['ret'], M[km]['ibov']
    sa, ia = ac_('ret', f'{_ano - 1}-12', km), ac_('ibov', f'{_ano - 1}-12', km)
    sd, idd = ac_('ret', '0000', km), ac_('ibov', '0000', km)
    maior = [k for k in sorted(M) if k < km and M[k]['ret'] >= sm]
    desde = f'o melhor mês desde {MES_AB[int(maior[-1][5:]) - 1].lower()}/{maior[-1][:4]}' if maior else 'o melhor mês da série'
    ga = sum(1 for k in M if f'{_ano - 3}-01' <= k <= km and M[k]['ret'] > M[k]['ibov'])
    tt = sum(1 for k in M if f'{_ano - 3}-01' <= k <= km)
    T[7] = (f'Retorno mês a mês do {NOME} e do Ibovespa de {_ano - 3} a {_ano}, com o acumulado de cada ano e desde 2008.',
            [f'{MESES[REF.month - 1]}: {br(sm)}% contra {br(im)}% do Ibovespa ({desde}).',
             f'No ano: {br(sa)}% contra {br(ia)}% ({"+" if sa >= ia else ""}{br(sa - ia)} p.p.).',
             f'Desde 2008: {br(sd, 1)}% contra {br(idd, 1)}% do Ibovespa. Desde jan/{_ano - 3}, o fundo superou o índice em {ga} de {tt} meses.'])
    # slide 8 — performance x peers
    TT = list(D['peers'])
    for k in ('mes', 'ano'):
        for i, r in enumerate(sorted(TT, key=lambda r: -r[k])):
            r['rk_' + k] = i + 1
    st = next(r for r in TT if r.get('set'))
    ib = next(r for r in TT if r['nome'] == 'IBOV')
    cdi = next(r for r in TT if r['nome'] == 'CDI')
    fundos = [r for r in TT if not r.get('idx')]
    bate_ib = sum(1 for r in fundos if r['ano'] > ib['ano'])
    bate_cdi = sum(1 for r in fundos if r['ano'] > cdi['ano'])
    T[8] = (f'Retorno de cada peer no mês e em {_ano} (cota de {DATA_BR}), com a posição no ranking. IBOV e CDI entram no ranking como referência.',
            [f'{NOME}: {st["rk_mes"]}º no mês ({br(st["mes"])}%) e {st["rk_ano"]}º no ano ({br(st["ano"])}%), entre {len(TT)} linhas.',
             f'No ano, só {bate_ib} dos {len(fundos)} fundos superam o Ibovespa ({br(ib["ano"])}%) e {bate_cdi} superam o CDI ({br(cdi["ano"])}%).',
             f'O mês foi forte para quase todo o grupo: o Ibovespa subiu {br(ib["mes"])}% e ficou em {ib["rk_mes"]}º.'])
    return T


LEIT = leitura_textos()


def quadro(slide, n, x, y, w, h, acento=RGBColor(0x26, 0x26, 0x26), fundo=RGBColor(0xF6, 0xF6, 0xF6), tam=8, faixa=False):
    mostra, itens = LEIT[n]
    bx = slide.shapes.add_shape(_MS.RECTANGLE, Emu(x), Emu(y), Emu(w), Emu(h))
    bx.fill.solid(); bx.fill.fore_color.rgb = fundo
    bx.line.fill.background(); bx.shadow.inherit = False
    ac = slide.shapes.add_shape(_MS.RECTANGLE, Emu(x), Emu(y), Emu(45000), Emu(h))
    ac.fill.solid(); ac.fill.fore_color.rgb = acento
    ac.line.fill.background(); ac.shadow.inherit = False
    tx = slide.shapes.add_textbox(Emu(x + 120000), Emu(y + 50000), Emu(w - 180000), Emu(h - 100000))
    tf = tx.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Emu(30000)
    tf.margin_top = tf.margin_bottom = Emu(0)
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    def run(p, t, b=False, cor=RGBColor(0x33, 0x33, 0x33), sz=tam):
        r = p.add_run(); r.text = t
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(sz), b, 'Arial', cor
    p = tf.paragraphs[0]
    run(p, 'LEITURA DO SLIDE', True, acento, tam - 0.5)
    p = tf.add_paragraph(); p.space_before = Pt(2)
    run(p, 'O que mostra: ', True); run(p, mostra)
    if faixa:
        p = tf.add_paragraph(); p.space_before = Pt(2)
        run(p, 'Considerações: ', True)
        run(p, '  ·  '.join(itens))
    else:
        for it in itens:
            p = tf.add_paragraph(); p.space_before = Pt(2)
            run(p, '•  ' + it)
    return bx
