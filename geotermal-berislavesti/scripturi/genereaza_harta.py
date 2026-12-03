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
T_SOL = 10.0          # temperatura medie anuală la suprafață, °C
GRAD = 3.0            # gradient geotermic, °C/100 m (valoare locală indicată de beneficiar; lit.: 3,0–3,5)
GROS_SENONIAN = 1300  # grosimea verticală a Senonianului (m), măsurată pe secțiunea geologică 1 a foii 126b
CALIB = (24.3882, 45.2488, -1500)  # Sălătrucel / V. Sălătrucel: acoperișul Senonianului la -1500 m (secțiunea 1)
ADANC_MAX = 3300      # limita economică de foraj (m), cf. Lipan & Dimitriu (2022)
L_KM = 6.0            # atenuarea încrederii față de zăcământul dovedit (pondere mică)
GEO_TIF = "geologie_126b.tif"
DOMENII = {1: "Cristalin", 2: "Senonian", 3: "Eocen (cgl. Călimănești)", 4: "Eocen sup. (marne Olănești)",
           5: "Oligocen–Miocen"}
GEO_COL = {1: "#f0a080", 2: "#f5ef6a", 3: "#8b5a1a", 4: "#d8a84a", 5: "#f39c12"}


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

    # 2) geologia: foaia 126b Călimănești 1:50.000 (IGG 1977), georeferențiată și clasificată
    from rasterio.warp import reproject, Resampling
    bed = np.zeros(dem.shape, np.uint8)
    with rasterio.open(os.path.join(DATE, GEO_TIF)) as g:
        reproject(rasterio.band(g, 2), bed, dst_transform=tr, dst_crs="EPSG:4326", resampling=Resampling.mode)
    pe_foaie = bed > 0
    # adâncimea acoperișului Senonianului sub formațiunile mai noi (structură monoclinală, cădere spre SSE)
    px_m = (tr.a * kx * 1000, abs(tr.e) * ky * 1000)
    sen = bed == 2
    dist, (ii, jj) = ndimage.distance_transform_edt(~sen, sampling=(px_m[1], px_m[0]), return_indices=True)
    z_contact = dem[ii, jj]
    ci, cj = int((CALIB[1] - tr.f) / tr.e), int((CALIB[0] - tr.c) / tr.a)
    tan_d = (z_contact[ci, cj] - CALIB[2]) / dist[ci, cj]
    dip = np.degrees(np.arctan(tan_d))
    top_asl = z_contact - dist * tan_d                  # cota acoperișului Senonianului (m)
    D_top = np.where(np.isin(bed, [3, 4, 5]), dem - top_asl, 0.0)
    D_top[bed == 1] = np.nan                            # cristalin: Senonianul lipsește
    D_top[~pe_foaie] = np.nan
    D_mid = D_top + GROS_SENONIAN / 2
    T_top = T_SOL + GRAD * D_top / 100
    T_mid = T_SOL + GRAD * D_mid / 100
    # scor: temperatura la mijlocul rezervorului, dacă e accesibil (< 3,3 km); penalizare peste limită
    sc = np.clip((T_mid - 30) / (100 - 30), 0, 1)
    sc = np.where(D_mid > ADANC_MAX, np.clip(1 - (D_mid - ADANC_MAX) / 1500, 0, 1) * 0.9, sc)
    sc = np.where(bed == 2, 0.15, sc)                  # Senonian la zi: zonă de alimentare, rece
    sc = np.where(bed == 1, 0.05, sc)
    sc = np.where(pe_foaie, sc, np.nan)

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
    idx = sc * f_lin * (0.85 + 0.15 * p_dist)
    bounds = [0, 0.2, 0.4, 0.6, 2.0]
    labels = ["Foarte scăzută", "Scăzută", "Moderată", "Ridicată"]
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

    geo_springs = load("izvoare_harta_geologica.geojson")

    def springs_geo(ax):
        for f in geo_springs:
            x, y = f["geometry"]["coordinates"]
            t = f["properties"]["tip"] == "termal"
            ax.plot(x, y, "o", ms=6, mfc="#8b0000" if t else "#1f3f8f", mec="white", mew=0.8, zorder=7)

    def outside(ax):
        ax.contourf(LON, LAT, (~pe_foaie).astype(float), levels=[0.5, 1.5], colors="none", hatches=["////"], zorder=1)

    fig, axs = plt.subplots(1, 3, figsize=(25, 7.0), constrained_layout=True)
    # Panou A: geologie
    ax = axs[0]
    base(ax, "A. Geologie – Harta geologică 1:50.000, foaia 126b Călimănești\n(IGG 1977), georeferențiată și clasificată")
    gcm = ListedColormap([GEO_COL[i] for i in range(1, 6)])
    ax.imshow(np.where(pe_foaie, bed, np.nan), extent=ext, cmap=gcm, vmin=0.5, vmax=5.5, alpha=0.6, zorder=1,
              interpolation="nearest")
    outside(ax)
    springs_geo(ax)
    h = [Patch(fc=GEO_COL[i], ec="k", alpha=0.7, label=DOMENII[i]) for i in range(1, 6)]
    h += [Line2D([], [], marker="o", ls="", mfc="#8b0000", mec="w", ms=7, label="Izvor termal (harta geologică)"),
          Line2D([], [], marker="o", ls="", mfc="#1f3f8f", mec="w", ms=7, label="Izvor mineral (harta geologică)"),
          Line2D([], [], marker="*", ls="", ms=12, mfc="yellow", mec="k", label="Foraje geotermale 1006/1008/1009"),
          Patch(fc="none", ec="k", hatch="////", label="În afara foii 126b (fără date)")]
    ax.legend(handles=h, loc="lower right", fontsize=7.2, framealpha=0.92)

    # Panou B: potențial de adâncime
    ax = axs[1]
    base(ax, f"B. Geotermal de adâncime: rezervorul senonian\nfavorabilitate + adâncimea acoperișului (căd. {dip:.0f}° SSE, gradient {GRAD:.0f} °C/100 m)")
    ax.imshow(np.where(pe_foaie, idx, np.nan), extent=ext, cmap=cmap, norm=norm, alpha=0.5, zorder=1)
    outside(ax)
    cs = ax.contour(LON, LAT, np.where(np.isfinite(D_top) & (D_top > 0), D_top, np.nan) / 1000,
                    levels=[1, 2, 3, 4], colors="#3b0060", linewidths=0.9, zorder=3)
    ax.clabel(cs, fmt=lambda v: f"{v:.0f} km", fontsize=7)
    for l in lin:
        if l.length > 0.009:
            ax.plot(*l.xy, color="#5a0070", lw=0.35, alpha=0.45, zorder=2)
    an_path = os.path.join(DATE, "anomalii_termale.geojson")
    for f in (load("anomalii_termale.geojson") if os.path.exists(an_path) else []):
        x, y = f["geometry"]["coordinates"]
        ax.plot(x, y, "o", ms=9, mfc="none", mec="#ff00ff", mew=2, zorder=6)
    springs_geo(ax)
    for f in (load("falii_harta_geologica.geojson") if os.path.exists(os.path.join(DATE, "falii_harta_geologica.geojson")) else []):
        ax.plot(*zip(*f["geometry"]["coordinates"]), color="black", lw=1.8, ls=(0, (5, 2)), zorder=5)
    for f in (load("izvoare_sulfuroase_raportate.geojson") if os.path.exists(os.path.join(DATE, "izvoare_sulfuroase_raportate.geojson")) else []):
        ax.fill(*shape(f["geometry"]).exterior.xy, fc="none", ec="#0b6e4f", hatch="xxx", lw=1.5, zorder=5)
    s3p = os.path.join(DATE, "s3_reziduu_noapte.tif")
    if os.path.exists(s3p):
        with rasterio.open(s3p) as r3:
            z3 = r3.read(1); b3 = r3.bounds
        xs = np.linspace(b3.left, b3.right, z3.shape[1] + 1)[:-1] + 0.005
        ys = np.linspace(b3.top, b3.bottom, z3.shape[0] + 1)[:-1] - 0.005
        ax.contour(xs, ys, ndimage.gaussian_filter(np.nan_to_num(z3), 0.7), levels=[0.75], colors="#ff7f00",
                   linewidths=1.6, zorder=5)
    h = [Patch(fc=cmap(i), ec="k", alpha=0.6, label=labels[i]) for i in range(4)]
    h += [Line2D([], [], color="#3b0060", label="Adâncimea acoperișului Senonianului (km sub teren)"),
          Line2D([], [], color="#5a0070", lw=0.8, label="Lineamente >0,9 km (DEM)"),
          Line2D([], [], marker="o", ls="", ms=8, mfc="none", mec="#ff00ff", mew=2, label="Anomalie termală candidată Landsat"),
          Line2D([], [], marker="o", ls="", mfc="#8b0000", mec="w", ms=7, label="Izvoare termale / minerale (harta 1977)"),
          Patch(fc="none", ec="#0b6e4f", hatch="xxx", label="Izvoare sulfuroase raportate local (aprox.)"),
          Line2D([], [], color="black", lw=1.8, ls=(0, (5, 2)), label="Falii (harta geologică 126b)"),
          Line2D([], [], color="#ff7f00", lw=1.6, label="Anomalie caldă de noapte, Sentinel-3 (z>0,75)"),
          Line2D([], [], marker="*", ls="", ms=12, mfc="yellow", mec="k", label="Foraje 92–95 °C, >3000 m")]
    ax.legend(handles=h, loc="lower right", fontsize=7.2, framealpha=0.92)

    # Panou C
    ax = axs[2]
    base(ax, "C. Geotermal de mică adâncime (pompe de căldură, <200 m)\nAdecvare după relief")
    ax.imshow(sh, extent=ext, cmap=sh_cmap, vmin=0.5, vmax=3.5, alpha=0.45, zorder=1)
    h = [Patch(fc="#2171b5", alpha=0.6, ec="k", label="Lunci/terase: sonde verticale + posibil sistem\n"
                                                         "deschis pe apa freatică (de verificat debitul)"),
         Patch(fc="#9ecae1", alpha=0.6, ec="k", label="Versanți moderați: sonde verticale (BHE)\n"
                                                         "sau colectori orizontali"),
         Patch(fc="#c7c7c7", alpha=0.6, ec="k", label="Pante >20°: acces dificil; atenție la alunecări"),
         Line2D([], [], color="black", lw=2, label="Limita comunei Berislăvești")]
    ax.legend(handles=h, loc="lower right", fontsize=7.2, framealpha=0.92)

    fig.suptitle("Potențialul geotermal al comunei Berislăvești (jud. Vâlcea) – hartă preliminară, de birou",
                 fontsize=15, fontweight="bold")
    fig.text(0.01, 0.003,
             "Geologie: Harta geologică a României 1:50.000, foaia 126b Călimănești (L-35-97-B), Institutul de Geologie și Geofizică, 1977 – georeferențiere pe colțurile foii (Pulkovo 1942→WGS84), clasificare automată a culorilor. "
             "Relief: Copernicus DEM GLO-30 (© DLR & Airbus). Limite, localități, ape: Overture Maps / © OpenStreetMap (ODbL).\n"
             "Date foraje: Rosca et al. (2010), Antics & Rosca (2003), Lipan & Dimitriu (2022). Adâncimea Senonianului extrapolată din secțiunea geologică 1 (monoclin). "
             "Hartă orientativă – NU înlocuiește prospecțiunea geofizică și forajul de explorare.",
             fontsize=7, style="italic")
    os.makedirs(OUT, exist_ok=True)
    fig.savefig(os.path.join(OUT, "harta_potential_geotermal_berislavesti.png"), dpi=150, bbox_inches="tight", pad_inches=0.15)

    # statistici pentru raport
    cell_km2 = (tr.a * kx) * (abs(tr.e) * ky)
    ok = in_c & pe_foaie
    st = {"suprafata_comuna_km2": round(float(in_c.sum() * cell_km2), 1),
          "acoperire_foaie_126b_pct": round(float(ok.sum() / in_c.sum() * 100), 1),
          "altitudine_m": [round(float(dem[in_c].min())), round(float(np.median(dem[in_c]))), round(float(dem[in_c].max()))],
          "cadere_calibrata_grd": round(float(dip), 1),
          "geologie_comuna_km2": {DOMENII[c]: round(float(((bed == c) & in_c).sum() * cell_km2), 1) for c in DOMENII},
          "adancime_acoperis_senonian_comuna_m": {p: round(float(np.nanpercentile(D_top[ok & (D_top > 0)], q)))
                                                  for p, q in [("p10", 10), ("mediana", 50), ("p90", 90)]},
          "clase_adanc_km2": {labels[i]: round(float(((idx >= bounds[i]) & (idx < bounds[i + 1]) & ok).sum() * cell_km2), 1)
                              for i in range(4)},
          "clase_mica_adanc_km2": {k: round(float(((sh == v) & in_c).sum() * cell_km2), 1)
                                   for k, v in [("lunca_terasa", 3), ("versant_moderat", 2), ("panta_abrupta", 1)]},
          "temperatura_estimata_C": {f"{z} m": round(T_SOL + GRAD * z / 100) for z in (1000, 2000, 3000, 3300)},
          "izvoare_harta_geologica_in_comuna": sum(comuna.contains(shape(f["geometry"])) for f in geo_springs)}
    st["sate"] = {}
    for f in vil:
        if f["properties"]["in_comuna"]:
            x, y = f["geometry"]["coordinates"]
            i, j = int((y - tr.f) / tr.e), int((x - tr.c) / tr.a)
            k = int(np.searchsorted(bounds, idx[i, j], side="right") - 1)
            st["sate"][f["properties"]["nume"]] = {
                "geologie": DOMENII.get(int(bed[i, j]), "—"), "alt_m": round(float(dem[i, j])),
                "adancime_senonian_m": None if not np.isfinite(D_top[i, j]) else round(float(D_top[i, j]), -1),
                "T_acoperis_C": None if not np.isfinite(T_top[i, j]) else round(float(T_top[i, j])),
                "T_mijloc_rezervor_C": None if not np.isfinite(T_mid[i, j]) else round(float(T_mid[i, j])),
                "indice": round(float(idx[i, j]), 2), "clasa": labels[min(k, 3)], "dist_foraje_km": round(float(d[i, j]), 1)}
    with open(os.path.join(OUT, "statistici.json"), "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=2)
    print(json.dumps(st, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
