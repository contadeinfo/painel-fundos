import asyncio, json
from playwright.async_api import async_playwright
URLS = ['https://data.anbima.com.br/publicacoes/boletim-de-fundos-de-investimento',
        'https://data.anbima.com.br/publicacoes/boletim-de-fundos-de-investimento/fundos-de-investimento-registram-saida-liquida-de-394-bilhoes-em-outubro']
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for u in URLS:
            pg = await b.new_page()
            reqs = []
            pg.on('response', lambda r: reqs.append((r.status, r.request.resource_type, r.url)))
            await pg.goto(u, wait_until='networkidle', timeout=90000)
            await pg.wait_for_timeout(4000)
            print('=== PAGE', u)
            for st, t, url in reqs:
                if t in ('xhr', 'fetch', 'document') or url.endswith(('.xlsx', '.pdf', '.csv')):
                    print('REQ', st, t, url)
            links = await pg.eval_on_selector_all('a', 'els => els.map(e => [e.innerText.trim().slice(0,80), e.href])')
            for t, h in links:
                if h and ('xlsx' in h or 'pdf' in h or 'download' in h.lower() or 'boletim' in h or 'arquivo' in h.lower() or 'anexo' in h.lower()):
                    print('LINK', t, h)
            txt = await pg.inner_text('body')
            print('TEXT', txt[:3000].replace('\n', ' | '))
        await b.close()
asyncio.run(main())
