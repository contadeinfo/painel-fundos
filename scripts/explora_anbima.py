import json, urllib.request
U = 'https://data-strapi.prd.anbima.com.br/api/boletim-de-fundos-de-investimentos?populate=template,template.connected_documents.file,template.publication_document.file,template.more_content&sort=template.display_date:DESC&pagination[pageSize]=40'
H = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
j = json.load(urllib.request.urlopen(urllib.request.Request(U, headers=H), timeout=60))
print('META', j.get('meta'))
it = j['data'][0]
print('PRIMEIRO', json.dumps(it, ensure_ascii=False)[:6000])
def urls(o, out):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'url' and isinstance(v, str): out.append(v)
            else: urls(v, out)
    elif isinstance(o, list):
        for v in o: urls(v, out)
    return out
for it in j['data']:
    t = it.get('template') or it.get('attributes', {}).get('template') or {}
    print('ITEM', json.dumps(t, ensure_ascii=False)[:160] if not isinstance(t, dict) else (t.get('title'), t.get('display_date')), urls(it, []))
