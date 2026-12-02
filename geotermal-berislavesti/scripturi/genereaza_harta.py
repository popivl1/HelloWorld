"""Generează harta potențialului geotermal al comunei Berislăvești (jud. Vâlcea).

Rulare:  python3 scripturi/genereaza_harta.py   (din folderul geotermal-berislavesti)
Dependențe: numpy, scipy, matplotlib, rasterio, shapely, requests

Modelul este un INDICE CALITATIV DE FAVORABILITATE, nu o evaluare de resurse.
Toți parametrii sunt definiți mai jos și explicați în README.md.
"""
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
import requests
from matplotlib.colors import BoundaryNorm, LightSource, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds
from scipy import ndimage
from shapely.geometry import shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE = os.path.join(ROOT, "date")
OUT = os.path.join(ROOT, "harta")
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N45_00_E024_00_DEM/"
           "Copernicus_DSM_COG_10_N45_00_E024_00_DEM.tif")
DEM_FILE = os.path.join(ROOT, ".cache", "copernicus_N45_E024.tif")
BBOX = (24.28, 45.18, 24.56, 45.36)  # lon_min, lat_min, lon_max, lat_max

# ---------------- parametrii modelului (vezi README) ----------------
L_KM = 6.0                 # lungimea de atenuare a încrederii față de forajele dovedite
F_DOMENIU = {"depresiune": 1.0, "rama": 0.6, "cristalin": 0.3}
T_SOL = 10.0               # temperatura medie anuală la suprafață, °C (aprox.)
GRAD_MIN, GRAD_MAX = 2.8, 3.5  # °C/100 m (2,8 = calibrat pe 92–95 °C la ~3 km; 3,5 = lit.)


def load(name):
    with open(os.path.join(DATE, name), encoding="utf-8") as f:
        return json.load(f)["features"]


def get_dem():
    if not os.path.exists(DEM_FILE):
        os.makedirs(os.path.dirname(DEM_FILE), exist_ok=True)
        r = requests.get(DEM_URL, timeout=300)
        r.raise_for_status()
        open(DEM_FILE, "wb").write(r.content)
    with rasterio.open(DEM_FILE) as src:
        w = from_bounds(*BBOX, src.transform)
        return src.read(1, window=w).astype(float), src.window_transform(w)


def main():
    dem, tr = get_dem()
    ny, nx = dem.shape
    lons = tr.c + tr.a * (np.arange(nx) + 0.5)
    lats = tr.f + tr.e * (np.arange(ny) + 0.5)
    LON, LAT = np.meshgrid(lons, lats)
    kx = 111.32 * np.cos(np.radians(45.27))  # km per grad longitudine
    ky = 111.0
    ext = [lons[0], lons[-1], lats[-1], lats[0]]

    comuna = shape(load("limita_comuna_berislavesti.geojson")[0]["geometry"])
    in_c = ~geometry_mask([comuna], dem.shape, tr)
    wells = load("foraje_referinta.geojson")
    W = np.array([f["geometry"]["coordinates"] for f in wells])

    # 1) distanța față de cel mai apropiat foraj de referință (km)
    d = np.min([np.hypot((LON - x) * kx, (LAT - y) * ky) for x, y in W], axis=0)
    p_dist = np.exp(-d / L_KM)

    # 2) domenii geologice SCHEMATICE (proxy morfologic, nu hartă geologică!)
    dem_s = ndimage.gaussian_filter(dem, 4)
    dom = np.full(dem.shape, "depresiune", dtype=object)
    dom[(dem_s > 700) & (LAT > 45.28)] = "rama"
    dom[(dem_s > 750) & (LAT > 45.295) & (LON < 24.43)] = "cristalin"
    dom[(dem_s > 900) & (LON < 24.37)] = "cristalin"
    f_dom = np.vectorize(F_DOMENIU.get)(dom).astype(float)

    # 3) modificator din lineamente (fracturare ⇒ permeabilitate posibil mai mare), ±15%
    lin_path = os.path.join(DATE, "lineamente.geojson")
    lin = [shape(f["geometry"]) for f in load("lineamente.geojson")] if os.path.exists(lin_path) else []
    if lin:
        from rasterio.features import rasterize
        burn = rasterize([(l, 1) for l in lin], out_shape=dem.shape, transform=tr, all_touched=True).astype(float)
        dens = ndimage.uniform_filter(burn, size=35)
        dn = np.clip(dens / np.percentile(dens[dens > 0], 95), 0, 1)
        f_lin = 0.85 + 0.30 * dn
    else:
        f_lin = 1.0
    idx = p_dist * f_dom * f_lin
    bounds = [0, 0.12, 0.25, 0.40, 1.0]
    labels = ["Foarte scăzută", "Scăzută", "Moderată", "Moderat–ridicată"]
    cmap = ListedColormap(["#d9d9d9", "#fdd49e", "#fc8d59", "#b30000"])
    norm = BoundaryNorm(bounds, cmap.N)

    # 3) geotermalism de mică adâncime (pompe de căldură) – din pantă și poziție în vale
    dy_m = abs(tr.e) * ky * 1000
    dx_m = tr.a * kx * 1000
    gy, gx = np.gradient(dem, dy_m, dx_m)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    rel = dem - ndimage.minimum_filter(dem, size=41)  # înălțime relativă ~1,2 km fereastră
    sh = np.full(dem.shape, 2)                       # 2 = sonde verticale (BHE) – bun
    sh[(slope < 6) & (rel < 25)] = 3                 # 3 = luncă/terasă: și sistem deschis (apă freatică)
    sh[slope > 20] = 1                               # 1 = pante abrupte: acces/foraj dificil
    sh_cmap = ListedColormap(["#c7c7c7", "#9ecae1", "#2171b5"])

    ls = LightSource(azdeg=315, altdeg=40)
    hill = ls.hillshade(dem, vert_exag=2, dx=dx_m, dy=dy_m)

    rivers = load("hidrografie.geojson")
    vil = load("localitati.geojson")
    springs = load("izvoare_osm.geojson")

    def base(ax, title):
        ax.imshow(hill, extent=ext, cmap="gray", alpha=1.0)
        for f in rivers:
            g = shape(f["geometry"])
            if f["properties"]["tip"] == "river_area":
                for p in getattr(g, "geoms", [g]):
                    ax.fill(*p.exterior.xy, color="#4a90d9", lw=0)
            else:
                lw = 1.6 if f["properties"]["tip"] == "river" else 0.35
                for l in getattr(g, "geoms", [g]):
                    ax.plot(*l.xy, color="#4a90d9", lw=lw, alpha=0.9)
        ax.plot(*comuna.exterior.xy, color="black", lw=2.2)
        ax.plot(*comuna.exterior.xy, color="white", lw=0.8, ls="--")
        for f in vil:
            x, y = f["geometry"]["coordinates"]
            if not (BBOX[0] < x < BBOX[2] and BBOX[1] < y < BBOX[3]):
                continue
            inside = f["properties"]["in_comuna"]
            ax.plot(x, y, "o", ms=4 if inside else 3, mfc="white", mec="black", mew=0.8)
            ax.annotate(f["properties"]["nume"], (x, y), xytext=(4, 3), textcoords="offset points",
                        fontsize=8 if inside else 7, fontweight="bold" if inside else "normal",
                        bbox=dict(boxstyle="round,pad=0.1", fc="white", ec="none", alpha=0.6))
        for f in springs:
            x, y = f["geometry"]["coordinates"]
            ax.plot(x, y, "v", ms=4, mfc="#00bcd4", mec="black", mew=0.4)
        for f in wells:
            x, y = f["geometry"]["coordinates"]
            ax.plot(x, y, "*", ms=15, mfc="yellow", mec="black", mew=0.8, zorder=5)
            ax.annotate(f["properties"]["id"], (x, y), xytext=(-24, -4), textcoords="offset points",
                        fontsize=7, fontweight="bold", color="black",
                        bbox=dict(boxstyle="round,pad=0.1", fc="yellow", ec="none", alpha=0.8))
        ax.text(24.312, 45.215, "Olt", color="#1f5fa8", fontsize=10, style="italic", rotation=70)
        ax.set_xlim(BBOX[0], BBOX[2]); ax.set_ylim(BBOX[1], BBOX[3])
        ax.set_aspect(1 / np.cos(np.radians(45.27)))
        ax.set_title(title, fontsize=11, fontweight="bold", loc="left")
        ax.tick_params(labelsize=7)
        # scară grafică 5 km
        x0, y0 = BBOX[0] + 0.012, BBOX[1] + 0.008
        ax.plot([x0, x0 + 5 / kx], [y0, y0], color="black", lw=3)
        ax.text(x0 + 2.5 / kx, y0 + 0.004, "5 km", ha="center", fontsize=8)
        ax.annotate("N", xy=(BBOX[2] - 0.012, BBOX[3] - 0.01), xytext=(BBOX[2] - 0.012, BBOX[3] - 0.035),
                    arrowprops=dict(arrowstyle="-|>", color="black"), ha="center", fontsize=10, fontweight="bold")

    fig, axs = plt.subplots(1, 2, figsize=(17, 7.6), constrained_layout=True)
    # Panou A
    ax = axs[0]
    base(ax, "A. Geotermal de adâncime (apă termală, ~2,5–3,5 km)\nFavorabilitate relativă – indice calitativ (distanță × domeniu × fracturare)")
    ax.imshow(np.ma.masked_where(False, idx), extent=ext, cmap=cmap, norm=norm, alpha=0.45, zorder=1)
    for l in lin:
        if l.length > 0.009:  # doar lineamentele mai lungi de ~0,9 km
            ax.plot(*l.xy, color="#5a0070", lw=0.5, alpha=0.7, zorder=2)
    an_path = os.path.join(DATE, "anomalii_termale.geojson")
    anom = load("anomalii_termale.geojson") if os.path.exists(an_path) else []
    for f in anom:
        x, y = f["geometry"]["coordinates"]
        ax.plot(x, y, "o", ms=9, mfc="none", mec="#ff00ff", mew=2, zorder=6)
    ax.contour(LON, LAT, d, levels=[3, 6, 9, 12], colors="#7a0000", linewidths=0.6, linestyles=":")
    for lv in [6, 9, 12]:
        j = np.argmin(np.abs(d[ny // 2 + 60, :] - lv))
        ax.text(lons[j], lats[ny // 2 + 60], f"{lv} km", fontsize=6.5, color="#7a0000")
    h = [Patch(fc=cmap(i), ec="k", alpha=0.6, label=labels[i]) for i in range(4)]
    h += [Line2D([], [], marker="*", ls="", ms=12, mfc="yellow", mec="k",
                 label="Foraje geotermale Cozia–Căciulata–Călimănești\n(92–95 °C, >3000 m; poziție aproximativă)"),
          Line2D([], [], marker="v", ls="", mfc="#00bcd4", mec="k", label="Izvoare cartate în OpenStreetMap"),
          Line2D([], [], color="#7a0000", ls=":", label="Distanța față de forajele dovedite"),
          Line2D([], [], color="#5a0070", lw=1, label="Lineamente >0,9 km (DEM; fracturi posibile)"),
          Line2D([], [], marker="o", ls="", ms=8, mfc="none", mec="#ff00ff", mew=2,
                 label="Anomalie termală candidată Landsat (iarnă, nu vară)"),
          Line2D([], [], color="black", lw=2, label="Limita comunei Berislăvești")]
    ax.legend(handles=h, loc="lower right", fontsize=7.5, framealpha=0.9)

    # Panou B
    ax = axs[1]
    base(ax, "B. Geotermal de mică adâncime (pompe de căldură, <200 m)\nAdecvare după relief")
    ax.imshow(sh, extent=ext, cmap=sh_cmap, vmin=0.5, vmax=3.5, alpha=0.45, zorder=1)
    h = [Patch(fc="#2171b5", alpha=0.6, ec="k", label="Lunci/terase: sonde verticale + posibil sistem\n"
                                                         "deschis pe apa freatică (de verificat debitul)"),
         Patch(fc="#9ecae1", alpha=0.6, ec="k", label="Versanți moderați: sonde verticale (BHE)\n"
                                                         "sau colectori orizontali"),
         Patch(fc="#c7c7c7", alpha=0.6, ec="k", label="Pante >20°: acces dificil; atenție la alunecări"),
         Line2D([], [], color="black", lw=2, label="Limita comunei Berislăvești")]
    ax.legend(handles=h, loc="lower right", fontsize=7.5, framealpha=0.9)

    fig.suptitle("Potențialul geotermal al comunei Berislăvești (jud. Vâlcea) – hartă preliminară, de birou",
                 fontsize=14, fontweight="bold")
    fig.text(0.01, 0.003,
             "Relief: Copernicus DEM GLO-30 (© DLR & Airbus, programul Copernicus). Limite, localități, ape: Overture Maps 2026-11-18 / © OpenStreetMap (ODbL). "
             "Lineamente: analiză proprie DEM. Date foraje: Rosca et al. (2010), Antics & Rosca (2003), Lipan & Dimitriu (2022).\n"
             "Domeniile geologice sunt SCHEMATICE (deduse din relief). Hartă orientativă – NU înlocuiește prospecțiunea geologică/geofizică.",
             fontsize=7, style="italic")
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, "harta_potential_geotermal_berislavesti.png"), dpi=170)

    # statistici pentru raport
    cell_km2 = (tr.a * kx) * (abs(tr.e) * ky)
    st = {"suprafata_comuna_km2": round(float(in_c.sum() * cell_km2), 1),
          "altitudine_m": [round(float(dem[in_c].min())), round(float(np.median(dem[in_c]))), round(float(dem[in_c].max()))],
          "distanta_foraje_km": [round(float(d[in_c].min()), 1), round(float(d[in_c].max()), 1)],
          "clase_adanc_km2": {labels[i]: round(float(((idx >= bounds[i]) & (idx < bounds[i + 1]) & in_c).sum() * cell_km2), 1)
                              for i in range(4)},
          "clase_mica_adanc_km2": {k: round(float(((sh == v) & in_c).sum() * cell_km2), 1)
                                   for k, v in [("lunca_terasa", 3), ("versant_moderat", 2), ("panta_abrupta", 1)]},
          "temperatura_estimata_C": {f"{z} m": [round(T_SOL + GRAD_MIN * z / 100), round(T_SOL + GRAD_MAX * z / 100)]
                                     for z in (1000, 2000, 3000, 3500)}}
    # puncte cheie: centrul fiecărui sat al comunei
    st["sate"] = {}
    for f in vil:
        if f["properties"]["in_comuna"]:
            x, y = f["geometry"]["coordinates"]
            i, j = int((y - tr.f) / tr.e), int((x - tr.c) / tr.a)
            k = int(np.searchsorted(bounds, idx[i, j], side="right") - 1)
            st["sate"][f["properties"]["nume"]] = {"dist_km": round(float(d[i, j]), 1),
                                                   "indice": round(float(idx[i, j]), 2),
                                                   "clasa": labels[min(k, 3)], "domeniu": dom[i, j],
                                                   "alt_m": round(float(dem[i, j]))}
    with open(os.path.join(OUT, "statistici.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
    print(json.dumps(st, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
