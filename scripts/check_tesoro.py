"""The AI check of the Tesoro's list of the State's debt: read the page again, separately, and compare every security.

    .venv/Scripts/python scripts/check_tesoro.py

Reads the Tesoro's page with its own parser, not econpulse/sources/tesoro.py's (a check that shared the parser would
share its mistakes), and compares each Letra (maturity, amount) and each Bono and Obligación (type, coupon, maturity,
amount, inflation-linked and green flags) with the list saved in data/catalog.json; an inflation-linked bond's amount
must also be its face value times its coefficient. Then lists what changed since the edition last checked, for the
note. Records nothing: when all agree, run `python -m econpulse confirm statedebt` (see CLAUDE.md). Exits 1 if
anything differs, or if the page and the saved list are of different dates (fetch first).
"""

import html
import json
import re
import subprocess
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from econpulse.config import USER_AGENT  # noqa: E402
from econpulse.store import Store  # noqa: E402

PAGE = "https://www.tesoro.es/deuda-publica/valores-del-tesoro/valores-en-circulacion"
FIELDS = ("type", "coupon", "maturity", "amount", "linked", "green")


def number(text: str) -> float:
    return float(text.replace(".", "").replace(",", "."))


def read_page(source: str) -> tuple[list[str], dict, dict]:
    """The page's two dates (Letras, bonds), its Letras and its bonds, each by ISIN."""
    text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", source)))
    dates = [f"{y}-{m}-{d}" for d, m, y in re.findall(r"\(\*\) Datos a (\d\d)/(\d\d)/(\d{4})", text)]
    start, end = text.find("Letras del Tesoro en circulaci"), text.find("(*) Datos a")
    letras = {isin: (f"{y}-{m}-{d}", number(amount)) for isin, d, m, y, amount in
              re.findall(r"(ES0L0\w{7}) (\d\d)/(\d\d)/(\d{4}) ([\d.]+,\d)", text[start:end])}
    start = text.find("Bonos y Obligaciones segregables en circulaci")
    end = text.find("(*) Datos a", start)
    bonds = {}
    for row in re.split(r"(?=\bES0\w{9}\b)", text[start:end])[1:]:
        isin, rest = row[:12], row[12:]
        linked = "€i" in rest                      # "(1)" marks the green bonds
        plain = rest.replace("€i", "")
        d, m, y = re.search(r"(\d\d)/(\d\d)/(\d{4})", rest).groups()
        after = rest[rest.find(f"{d}/{m}/{y}") + 10:].split()
        bonds[isin] = {"type": re.search(r"\b([BO])\b", plain).group(1),
                       "coupon": number(re.search(r"(\d+,\d+)", plain).group(1)), "maturity": f"{y}-{m}-{d}",
                       "amount": number(after[0]), "linked": linked, "green": "(1)" in rest,
                       "indexed": number(after[1]) * number(after[2]) if linked else None}
    return dates, letras, bonds


def last_checked() -> dict | None:
    """The list as it was when a check was last recorded (the commit that last touched the checks file)."""
    def git(*args):
        return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True, encoding="utf-8").stdout
    commit = git("log", "-1", "--format=%H", "--", "data/statedebt_checks.json").strip()
    saved = git("show", f"{commit}:data/catalog.json") if commit else ""
    return json.loads(saved)["state_debt_outstanding"]["securities"] if saved else None


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    reply = requests.get(PAGE, headers={"User-Agent": USER_AGENT}, timeout=60)
    reply.raise_for_status()
    reply.encoding = "utf-8"
    dates, letras, bonds = read_page(reply.text)
    saved = Store().load_catalog()["state_debt_outstanding"]["securities"]
    as_of = [saved["as_of"]["letras"], saved["as_of"]["bonds"]]
    saved_letras = {x["isin"]: (x["maturity"], x["amount"]) for x in saved["letras"]}
    saved_bonds = {x["isin"]: x for x in saved["bonds"]}

    problems = []
    if dates != as_of:
        problems.append(f"the page is of {dates}, the saved list of {as_of}: pull, or fetch, first")
    for isin in sorted(set(letras) | set(saved_letras)):
        if letras.get(isin) != saved_letras.get(isin):
            problems.append(f"Letra {isin}: page {letras.get(isin)}, saved {saved_letras.get(isin)}")
    for isin in sorted(set(bonds) | set(saved_bonds)):
        page, ours = bonds.get(isin), saved_bonds.get(isin)
        if not page or not ours:
            problems.append(f"bond {isin}: only {'on the page' if page else 'in the saved list'}")
            continue
        problems += [f"bond {isin}, {f}: page {page[f]}, saved {ours.get(f)}" for f in FIELDS if page[f] != ours.get(f)]
        if page["linked"] and abs(page["indexed"] - page["amount"]) > 0.15:
            problems.append(f"bond {isin}: {page['amount']} is not its face value times its coefficient ({page['indexed']:.1f})")
    if not letras or not bonds:
        problems.append("the page could not be read: its layout may have changed")

    print(f"Page of {dates}: {len(letras)} Letras, {sum(v[1] for v in letras.values()):,.1f} million euros; "
          f"{len(bonds)} Bonos and Obligaciones, {sum(b['amount'] for b in bonds.values()):,.1f} million "
          f"({sum(b['linked'] for b in bonds.values())} inflation-linked, {sum(b['green'] for b in bonds.values())} green)")
    print("\n".join(["DIFFERENCES:", *problems]) if problems else "Every security agrees with the saved list.")

    before = last_checked()
    if before:
        print(f"\nSince the edition last checked ({before['as_of']['letras']}, {before['as_of']['bonds']}):")
        for part in ("letras", "bonds"):
            old, new = ({x["isin"]: x for x in s[part]} for s in (before, saved))
            for isin in sorted(set(old) | set(new)):
                if old.get(isin) != new.get(isin):
                    a, b = old.get(isin, {}), new.get(isin, {})
                    x = b or a
                    print(f"  {part} {isin}, due {x['maturity']}{', ' + str(x['coupon']) + '%' if 'coupon' in x else ''}"
                          f"{', inflation-linked' if x.get('linked') else ''}: {a.get('amount', 'new')} -> {b.get('amount', 'gone')}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
