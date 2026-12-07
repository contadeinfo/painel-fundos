#!/usr/bin/env python3
"""Boletim mensal de fundos da ANBIMA (dados públicos, ANBIMA Data).

Guarda em data/anbima/: o texto de cada boletim (boletins.json) e as planilhas anexas, quando houver.
Fonte: https://data.anbima.com.br/publicacoes/boletim-de-fundos-de-investimento
"""
import json, os, re, urllib.request, html
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA = os.path.join(RAIZ, 'data', 'anbima')
API = 'https://data-strapi.prd.anbima.com.br/api/'
H = {'User-Agent': 'Mozilla/5.0 (painel-fundos; dados públicos)', 'Accept': 'application/json'}


def get(u, bin_=False):
    with urllib.request.urlopen(urllib.request.Request(u, headers=H), timeout=90) as r:
        return r.read() if bin_ else json.loads(r.read())


def urls(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'url' and isinstance(v, str):
                out.append(v)
            else:
                urls(v, out)
    elif isinstance(o, list):
        for v in o:
            urls(v, out)
    return out


def main():
    os.makedirs(PASTA, exist_ok=True)
    lst = get(API + 'boletim-de-fundos-de-investimentos?populate=template,template.publication_document.file&sort=template.display_date:DESC&pagination[pageSize]=100')
    home = get(API + 'api-home-boletim-de-fundos-de-investimento?populate=template,template.connected_documents.file,template.more_content,template.publication_document.file')
    out = []
    for it in lst['data']:
        t = (it.get('attributes') or it).get('template') or {}
        txt = re.sub(r'<[^>]+>', ' ', html.unescape(t.get('content') or ''))
        out.append({'titulo': t.get('title'), 'data': (t.get('display_date') or '')[:10], 'slug': t.get('slug'),
                    'texto': re.sub(r'\s+', ' ', txt).strip(), 'arquivos': [u for u in urls(it, []) if not u.lower().endswith(('.png', '.jpg', '.jpeg', '.svg', '.webp'))]})
    arqs = [u for u in urls(home, []) if not u.lower().endswith(('.png', '.jpg', '.jpeg', '.svg', '.webp'))]
    baixados = []
    for u in sorted(set(arqs + [a for b in out for a in b['arquivos']])):
        full = u if u.startswith('http') else 'https://data-strapi.prd.anbima.com.br' + u
        nome = os.path.basename(full.split('?')[0])
        if nome.lower().endswith(('.xlsx', '.xls', '.csv')):
            try:
                open(os.path.join(PASTA, nome), 'wb').write(get(full, True))
                baixados.append(nome)
            except Exception as e:
                print('falhou', full, e)
    json.dump({'fonte': 'ANBIMA Data — Boletim de fundos de investimento', 'boletins': out, 'anexos_home': arqs, 'baixados': baixados},
              open(os.path.join(PASTA, 'boletins.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('boletins', len(out), 'anexos', arqs, 'baixados', baixados)


if __name__ == '__main__':
    main()
