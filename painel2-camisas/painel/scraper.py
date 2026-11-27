"""Lê o preço de cada camisa nas lojas e acrescenta ao histórico em prices.json."""
import json, re, time, pathlib, datetime as dt
import requests

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36", "Accept-Language": "pt-BR,pt;q=0.9"}
NUM = r"([\d.]+,\d{2})"
# Padrão que captura o preço CHEIO (sem desconto do Pix) e qual grupo usar.
REGRAS = {
    "futfanatics": (r"Por:\s*R\$\s*\(BRL\)\s*" + NUM, 1),
    "nike":        (r"R\$\s*" + NUM + r"\s*no Pix\s*R\$\s*" + NUM, 2),
    "adidas":      (r"Preço\s*R\$\s*" + NUM, 1),
    "magalu":      (r"01x\s*de\s*R\$\s*" + NUM, 1),
    "centauro":    (r"R\$\s*" + NUM + r"\s*em até\s*\d+x de", 1),
}

def ler_preco(loja, url):
    r = requests.get(url, headers=UA, timeout=30)
    if r.status_code != 200:
        return None, f"HTTP {r.status_code}"
    texto = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text))
    padrao, grupo = REGRAS[loja]
    m = re.search(padrao, texto)
    if not m:
        return None, "preço não encontrado na página"
    p = float(m.group(grupo).replace(".", "").replace(",", "."))
    return (p, None) if 30 < p < 3000 else (None, f"valor suspeito: {p}")

def main():
    raiz = pathlib.Path(__file__).parent
    camisas = json.loads((raiz / "shirts.json").read_text(encoding="utf-8"))["camisas"]
    arq = raiz / "prices.json"
    dados = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
    hoje = dt.date.today().isoformat()
    for c in camisas:
        for loja, url in c.get("lojas", {}).items():
            e = dados.setdefault(c["id"], {}).setdefault(loja, {"historico": []})
            try:
                preco, erro = ler_preco(loja, url)
            except Exception as ex:
                preco, erro = None, str(ex)[:80]
            e["erro"] = erro
            if preco is not None:
                h = [x for x in e["historico"] if x[0] != hoje]
                e["historico"] = (h + [[hoje, preco]])[-120:]
            print(c["id"], loja, preco, erro or "ok")
            time.sleep(3)
    dados["_atualizado"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes")
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
