"""Acuerdo entre anotadores (kappa de Cohen) para la anotación manual de fidelidad.

Uso:
    python calcular_kappa.py <carpeta con las 4 hojas completas> [resources.csv]

Lee anotacion_P1_*.xlsx y anotacion_P2_*.xlsx (dos por pareja), calcula por pareja
y en total el kappa de Cohen de la fidelidad (0, 1, 2) y del error de contenido (Sí/No),
y compara la media de las dos personas con la puntuación del juez automático.
Escribe results.md y results.csv en la carpeta de las hojas.
Solo necesita openpyxl.
"""
import csv
import glob
import os
import sys
from collections import Counter

from openpyxl import load_workbook

META = 0.41


def leer(path):
    ws = load_workbook(path, data_only=True)["Recursos"]
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        rid, fid, err, com = row[0], row[4], row[5], row[6]
        if not rid:
            continue
        fid = None if fid in (None, "") else int(str(fid).strip())
        err = None if err in (None, "") else str(err).strip().lower().startswith("s")
        out[rid] = (fid, err, com or "")
    return out


def kappa(a, b):
    n = len(a)
    if n == 0:
        return float("nan"), float("nan")
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    k = 1.0 if pe == 1 else (po - pe) / (1 - pe)
    return k, po


def rangos(v):
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for t in range(i, j + 1):
            r[order[t]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(x, y):
    rx, ry = rangos(x), rangos(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else float("nan")


def landis(k):
    for lim, txt in ((0.0, "pobre"), (0.20, "leve"), (0.40, "aceptable"), (0.60, "moderado"), (0.80, "sustancial")):
        if k <= lim:
            return txt
    return "casi perfecto"


def main():
    carpeta = sys.argv[1]
    maestro = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "resources.csv")
    with open(maestro, encoding="utf-8") as f:
        juez = {r["id"]: float(r["juez_fidelidad"]) for r in csv.DictReader(f)}
    filas, lineas, todos_a, todos_b, err_a, err_b = [], [], [], [], [], []
    for par in ("P1", "P2"):
        hojas = sorted(glob.glob(os.path.join(carpeta, f"anotacion_{par}_*.xlsx")))
        if len(hojas) != 2:
            sys.exit(f"La pareja {par} necesita 2 hojas y hay {len(hojas)}: {hojas}")
        na, nb = (os.path.basename(h)[len(f"anotacion_{par}_"):-5] for h in hojas)
        A, B = leer(hojas[0]), leer(hojas[1])
        ids = sorted(set(A) & set(B))
        faltan = [i for i in ids if A[i][0] is None or B[i][0] is None]
        if faltan:
            sys.exit(f"{par}: faltan etiquetas de fidelidad en {', '.join(faltan)}")
        fa, fb = [A[i][0] for i in ids], [B[i][0] for i in ids]
        k, po = kappa(fa, fb)
        ea = [A[i][1] for i in ids]; eb = [B[i][1] for i in ids]
        ke, poe = kappa(ea, eb)
        lineas.append(f"| {par} ({na} y {nb}) | {len(ids)} | {po:.1%} | {k:.3f} ({landis(k)}) | {poe:.1%} | {ke:.3f} |")
        todos_a += fa; todos_b += fb; err_a += ea; err_b += eb
        for i in ids:
            filas.append([i, par, na, A[i][0], "Sí" if A[i][1] else "No", nb, B[i][0], "Sí" if B[i][1] else "No",
                          "sí" if A[i][0] == B[i][0] else "no", (A[i][0] + B[i][0]) / 2, juez[i]])
    k, po = kappa(todos_a, todos_b)
    ke, poe = kappa(err_a, err_b)
    media = [f[9] for f in filas]; jz = [f[10] for f in filas]
    rho = spearman(media, jz)
    with open(os.path.join(carpeta, "results.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "pareja", "anotador_a", "fidelidad_a", "error_a", "anotador_b", "fidelidad_b", "error_b", "acuerdo", "media_humana", "juez"])
        w.writerows(filas)
    md = [
        "# Acuerdo entre anotadores · fidelidad de 46 recursos (GEN-P4 v5)", "",
        f"Meta del indicador I4: κ ≥ {META}. Resultado: **κ = {k:.3f} ({landis(k)}), {'cumple' if k >= META else 'no cumple'}**.", "",
        "| Pareja | Recursos | Acuerdo (fidelidad) | κ fidelidad | Acuerdo (error) | κ error |",
        "| :--- | ---: | ---: | ---: | ---: | ---: |", *lineas,
        f"| **Total** | {len(todos_a)} | {po:.1%} | **{k:.3f}** | {poe:.1%} | {ke:.3f} |", "",
        f"Correlación de Spearman entre la media de las dos personas y la puntuación del juez automático (Ragas Faithfulness, gemini-3.8-flash): ρ = {rho:.3f}.", "",
        "Escala de Landis y Koch: ≤0,20 leve; 0,21–0,40 aceptable; 0,41–0,60 moderado; 0,61–0,80 sustancial; >0,80 casi perfecto.",
        "El detalle por recurso está en `results.csv`.",
    ]
    with open(os.path.join(carpeta, "results.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
