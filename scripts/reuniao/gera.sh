#!/usr/bin/env bash
# Gera a apresentação da Reunião de Portfólio (roda no robô, depois de 'privado.py abrir').
# Saídas em data/reuniao/ (pasta 100% cifrada pelo privado.py antes de publicar).
set -euo pipefail
R=data/reuniao; T=$(mktemp -d)
REF=$(python scripts/reuniao/gera_dados.py "$T/dados.json")
MES=${REF:0:7}
python scripts/reuniao/anbima_le.py data/anbima/boletins.json "$MES" "$T/anbima.json" >/dev/null 2>&1 || echo "ANBIMA do mês ainda não disponível ou texto diferente: segue sem ela"
# só refaz se os dados de entrada mudaram
H=$( (cat "$T/dados.json"; cat "$T/anbima.json" 2>/dev/null || true; python -c "import json;d=json.load(open('data/industria_longa.json'))['meses'];print(json.dumps({k:d[k]['classes'] for k in sorted(d)}))"; cat scripts/reuniao/*.py) | sha256sum | cut -c1-16)
if [ -f "$R/meta.json" ] && python -c "import json,sys;m=json.load(open('$R/meta.json'));sys.exit(0 if m.get('hash')=='$H' and m.get('ref')=='$REF' else 1)"; then
  echo "sem mudança"; echo "gerar=nao" >> "$GITHUB_OUTPUT"; exit 0
fi
python scripts/reuniao/monta.py "$R/modelo.pptx" "$R/Reuniao_padrao.pptx" "$T/dados.json" data/industria_longa.json >/dev/null
python scripts/reuniao/monta_alt.py "$R/modelo.pptx" "$R/Reuniao_alternativo.pptx" "$T/dados.json" data/industria_longa.json >/dev/null
python scripts/reuniao/base.py "$T/dados.json" data/industria_longa.json "$R/Conferencia.xlsx" >/dev/null
for f in Reuniao_padrao Reuniao_alternativo; do
  soffice --headless "-env:UserInstallation=file://$T/lo" --convert-to pdf --outdir "$R" "$R/$f.pptx" >/dev/null 2>&1 || echo "PDF de $f não gerado"
done
python - "$R/meta.json" "$REF" "$H" "$T/anbima.json" <<'PY'
import json, sys, os, datetime as dt
out, ref, h, anb = sys.argv[1:5]
arq = [f for f in ('Reuniao_padrao.pptx', 'Reuniao_alternativo.pptx', 'Reuniao_padrao.pdf', 'Reuniao_alternativo.pdf', 'Conferencia.xlsx')
       if os.path.exists(os.path.join(os.path.dirname(out), f))]
json.dump({'ref': ref, 'hash': h, 'gerado_em': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ'), 'arquivos': arq,
           'anbima': os.path.exists(anb)}, open(out, 'w'))
PY
rm -rf "$T"
echo "gerada para $REF"
echo "gerar=sim" >> "$GITHUB_OUTPUT"
