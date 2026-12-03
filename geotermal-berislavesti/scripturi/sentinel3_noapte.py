"""Temperatura suprafeței pe timp de noapte, iarna – Sentinel-3 SLSTR L2 LST (1 km), zona Berislăvești.

Rulare: python3 scripturi/sentinel3_noapte.py   (folosește lista de treceri din date/scene_sentinel3.json)

De ce noaptea și iarna: fără încălzire solară, contrastele termale ale suprafeței depind mai mult de
proprietățile termice ale solului, de umiditate și (dacă există) de un flux de căldură din adâncime.
Rezoluția de 1 km face ca metoda să fie sensibilă doar la anomalii de ordinul kilometrilor.

Pași:
 1. Pentru fiecare trecere de noapte: LST, măști (nori, zăpadă, zi/crepuscul, excepții), coordonate.
 2. Medie pe o grilă de 0,01° (~0,8 × 1,1 km) în zona 24,05–24,80 E / 45,05–45,50 N.
 3. Regresie pe noapte: LST ~ altitudine + poziție relativă în relief (TPI, ~5 km: inversiunile termice
    răcesc văile noaptea). Reziduul standardizat (z) = abaterea neexplicată de relief.
 4. Compozit: z mediu și frecvența z>1,5 pe toate nopțile valide.

Ieșiri: harta/sentinel3_noapte_berislavesti.png, harta/statistici_sentinel3.json, date/s3_reziduu_noapte.tif
"""
import json
import os
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import netCDF4
import numpy as np
import rasterio
import requests
from matplotlib.colors import LightSource
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import reproject
from scipy import ndimage
from shapely.geometry import shape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE, OUT = os.path.join(ROOT, "date"), os.path.join(ROOT, "harta")
B = "https://meeo-s3.s3.eu-central-1.amazonaws.com/"
DEM_FILE = os.path.join(ROOT, ".cache", "copernicus_N45_E024.tif")
X0, X1, Y0, Y1, RES = 24.05, 24.80, 45.05, 45.50, 0.01


def load(name):
    return json.load(open(os.path.join(DATE, name), encoding="utf-8"))["features"]


def fetch(url, path):
    for _ in range(3):
        try:
            r = requests.get(url, timeout=180)
            r.raise_for_status()
            open(path, "wb").write(r.content)
            return
        except Exception:
            continue
    raise RuntimeError(url)


def download(g):
    """Descărcare (în paralel); citirea NetCDF se face separat, în firul principal (netCDF4 nu e thread-safe)."""
    out = {}
    for f in ("LST_in.nc", "geodetic_in.nc", "flags_in.nc"):
        for _ in range(3):
            try:
                r = requests.get(B + g + f, timeout=180)
                r.raise_for_status()
                out[f] = r.content
                break
            except Exception:
                continue
        else:
            return None
    return out


def granule(files):
    L = netCDF4.Dataset("lst", memory=files["LST_in.nc"])
    Gd = netCDF4.Dataset("geo", memory=files["geodetic_in.nc"])
    Fl = netCDF4.Dataset("flags", memory=files["flags_in.nc"])
    lat, lon = Gd["latitude_in"][:].filled(np.nan), Gd["longitude_in"][:].filled(np.nan)
    sel = (lon > X0) & (lon < X1) & (lat > Y0) & (lat < Y1)
    lst = L["LST"][:].filled(np.nan)
    exc = L["exception"][:].filled(0)
    conf = Fl["confidence_in"][:].filled(0)
    cloud = Fl["cloud_in"][:].filled(0)
    land, day, twil, snow, scl = 8, 1024, 2048, 8192, 16384
    ok = sel & ((conf & land) > 0) & ((conf & (day | twil | snow | scl)) == 0) & (exc == 0) & ((cloud & (128 | 512 | 1024)) == 0) & np.isfinite(lst)
    # testul de coerență spațială 11 µm (bit 64) marchează fals relieful accidentat ca nor, deci nu îl folosim
    for d in (L, Gd, Fl):
        d.close()
    ix = ((lon[ok] - X0) / RES).astype(int)
    iy = ((Y1 - lat[ok]) / RES).astype(int)
    nx, ny = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
    s = np.zeros((ny, nx)); n = np.zeros((ny, nx))
    np.add.at(s, (iy, ix), lst[ok] - 273.15)
    np.add.at(n, (iy, ix), 1)
    out = np.where(n > 0, s / np.maximum(n, 1), np.nan)
    return out, sel.sum()


def main(lista="scene_sentinel3.json", suf="", sezon="iarna"):
    scenes = json.load(open(os.path.join(DATE, lista)))
    nx, ny = int(round((X1 - X0) / RES)), int(round((Y1 - Y0) / RES))
    tr = from_origin(X0, Y1, RES, RES)
    ext = [X0, X1, Y0, Y1]
    dem = np.zeros((ny, nx), np.float32)
    with rasterio.open(DEM_FILE) as r:
        reproject(rasterio.band(r, 1), dem, dst_transform=tr, dst_crs="EPSG:4326", resampling=Resampling.average)
    tpi = dem - ndimage.uniform_filter(dem, 7)
    # fracția de apă (Olt, lacuri) în vecinătate: râurile mari sunt mai calde decât uscatul noaptea, iarna,
    # iar pixelii de 1 km le „amestecă”; o folosim ca regresor (date disponibile doar pe 24,2–24,6 E)
    from rasterio.features import rasterize
    fine = 10
    trf = from_origin(X0, Y1, RES / fine, RES / fine)
    wat = [shape(f["geometry"]) for f in load("hidrografie.geojson") if f["properties"]["tip"] == "river_area"]
    wf = rasterize([(g, 1) for g in wat], out_shape=(ny * fine, nx * fine), transform=trf).astype(np.float32)
    wf = wf.reshape(ny, fine, nx, fine).mean((1, 3))
    water = ndimage.uniform_filter(wf, 3)
    comuna = shape(load("limita_comuna_berislavesti.geojson")[0]["geometry"])
    in_c = ~geometry_mask([comuna], (ny, nx), tr, all_touched=True)

    import concurrent.futures as cf

    Z, used = [], []
    cache = os.path.join(ROOT, ".cache", "s3")
    os.makedirs(cache, exist_ok=True)
    todo = [g for g in scenes if not os.path.exists(os.path.join(cache, g.rstrip("/").split("/")[-1] + ".npy"))]

    def batches():
        with cf.ThreadPoolExecutor(6) as ex:
            for k in range(0, len(todo), 12):  # pe loturi, ca să nu ținem sute de fișiere în memorie
                chunk = todo[k:k + 12]
                yield from zip(chunk, ex.map(download, chunk))

    for g, files in batches():
        name = g.rstrip("/").split("/")[-1]
        try:
            arr = granule(files)[0] if files else np.full((ny, nx), np.nan)
        except Exception as e:
            print("eroare", name, e)
            arr = np.full((ny, nx), np.nan)
        np.save(os.path.join(cache, name + ".npy"), arr.astype(np.float32))

    if True:
        for g in scenes:
            lst = np.load(os.path.join(cache, g.rstrip("/").split("/")[-1] + ".npy"))
            cov_c = np.isfinite(lst[in_c]).mean()
            cov = np.isfinite(lst).mean()
            if cov_c < 0.7 or cov < 0.4:
                continue
            m = np.isfinite(lst) & (dem > 0)
            X = np.column_stack([np.ones(m.sum()), dem[m], tpi[m], water[m]])
            coef, *_ = np.linalg.lstsq(X, lst[m], rcond=None)
            res = lst - (coef[0] + coef[1] * dem + coef[2] * tpi + coef[3] * water)
            r2 = 1 - np.nanvar(res[m]) / np.nanvar(lst[m])
            z = res / np.nanstd(res[m])
            Z.append(z)
            name = g.rstrip("/").split("/")[-1]
            used.append(dict(granula=name, data=name[16:31], acoperire_comuna=round(float(cov_c), 2),
                             lst_mediana_comuna_C=round(float(np.nanmedian(lst[in_c])), 1),
                             gradient_alt_C_km=round(float(coef[1] * 1000), 2), coef_tpi=round(float(coef[2] * 100), 2),
                             coef_apa=round(float(coef[3]), 2), r2=round(float(r2), 2)))
            print(used[-1])
    Z = np.stack(Z)
    zm = np.nanmean(Z, 0)
    nval = np.isfinite(Z).sum(0)
    freq = np.where(nval > 0, (np.nan_to_num(Z) > 1.5).sum(0) / np.maximum(nval, 1), np.nan)
    se = np.nanstd(Z, 0) / np.sqrt(np.maximum(nval, 1))
    signif = zm / np.where(se > 0, se, np.nan)  # z mediu / eroarea standard: persistență între nopți

    with rasterio.open(os.path.join(DATE, f"s3_reziduu_noapte{suf}.tif"), "w", driver="GTiff", height=ny, width=nx, count=2,
                       dtype="float32", crs="EPSG:4326", transform=tr, nodata=np.nan) as dst:
        dst.write(zm.astype("float32"), 1); dst.write(freq.astype("float32"), 2)
        dst.set_band_description(1, "reziduu termal mediu de noapte (z)"); dst.set_band_description(2, "frecventa z>1.5")

    # figura
    hs = LightSource(azdeg=315, altdeg=40).hillshade(dem, vert_exag=8, dx=RES * 78000, dy=RES * 111000)
    wells = load("foraje_referinta.geojson")
    sp = load("izvoare_harta_geologica.geojson")
    fl = load("falii_harta_geologica.geojson") if os.path.exists(os.path.join(DATE, "falii_harta_geologica.geojson")) else []
    vil = [f for f in load("localitati.geojson") if f["properties"]["in_comuna"] or f["properties"]["nume"] in ("Călimănești", "Brezoi", "Băile Olănești")]
    mean_lst = None
    fig, axs = plt.subplots(1, 3, figsize=(21, 6.6), constrained_layout=True)
    panels = [(zm, "RdBu_r", -1.5, 1.5, "z mediu", f"Reziduu termal mediu de noapte, {sezon}\n(n={len(used)} nopți, corectat pentru altitudine, TPI și apă)"),
              (freq, "YlOrRd", 0, 0.5, "fracție din nopți", "Frecvența nopților cu anomalie caldă (z>1,5)"),
              (signif, "PuOr_r", -6, 6, "z / eroare standard", "Persistența anomaliei între nopți\n(|valoare| > 3 ⇒ consecventă)")]
    for ax, (arr, cm, lo, hi, lab, t) in zip(axs, panels):
        ax.imshow(hs, extent=ext, cmap="gray")
        im = ax.imshow(arr, extent=ext, cmap=cm, vmin=lo, vmax=hi, alpha=0.75)
        plt.colorbar(im, ax=ax, shrink=0.8, label=lab)
        ax.plot(*comuna.exterior.xy, color="black", lw=2)
        for f in fl:
            ax.plot(*zip(*f["geometry"]["coordinates"]), color="#222", lw=1.2, ls="--")
        for f in wells:
            ax.plot(*f["geometry"]["coordinates"], "*", ms=11, mfc="yellow", mec="k")
        for f in sp:
            ax.plot(*f["geometry"]["coordinates"], "o", ms=4, mfc="#8b0000" if f["properties"]["tip"] == "termal" else "#1f3f8f", mec="w", mew=0.5)
        for f in vil:
            x, y = f["geometry"]["coordinates"]
            ax.plot(x, y, "o", ms=3, mfc="w", mec="k")
            ax.annotate(f["properties"]["nume"], (x, y), xytext=(3, 2), textcoords="offset points", fontsize=6.5)
        ax.set_title(t, fontsize=10.5, fontweight="bold")
        ax.set_aspect(1 / np.cos(np.radians(45.27)))
    fig.suptitle(f"Berislăvești – temperatura suprafeței noaptea, {sezon} (Sentinel-3 SLSTR LST, 1 km)", fontsize=13, fontweight="bold")
    fig.text(0.01, 0.003, f"Date: Copernicus Sentinel-3 SLSTR L2 LST (ESA/EUMETSAT), arhiva publică MEEO pe AWS; {len(used)} nopți ({sezon}), fără nori/zăpadă în comună. "
             "Linii întrerupte = falii de pe harta geologică 126b; stea = foraje geotermale; puncte = izvoare.", fontsize=7.5, style="italic")
    fig.savefig(os.path.join(OUT, f"sentinel3_noapte{suf}_berislavesti.png"), dpi=130)

    def at(lo, la):
        i, j = int((Y1 - la) / RES), int((lo - X0) / RES)
        return round(float(zm[i, j]), 2), round(float(freq[i, j]), 2), round(float(signif[i, j]), 1)
    st = {"nopti": used, "numar_nopti": len(used),
          "z_mediu_comuna": round(float(np.nanmean(zm[in_c])), 2),
          "z_max_comuna": round(float(np.nanmax(zm[in_c])), 2),
          "persistenta_max_comuna": round(float(np.nanmax(signif[in_c])), 1),
          "celule_comuna_z_gt_0_5": int(((zm > 0.5) & in_c).sum()), "celule_comuna_total": int(in_c.sum()),
          "puncte": {f["properties"]["nume"]: at(*f["geometry"]["coordinates"]) for f in vil},
          "foraje": {f["properties"]["id"]: at(*f["geometry"]["coordinates"]) for f in wells}}
    i, j = np.unravel_index(np.nanargmax(np.where(in_c, zm, np.nan)), zm.shape)
    st["celula_max_comuna"] = {"lon": round(X0 + (j + 0.5) * RES, 3), "lat": round(Y1 - (i + 0.5) * RES, 3),
                               "z": round(float(zm[i, j]), 2), "freq": round(float(freq[i, j]), 2), "persist": round(float(signif[i, j]), 1)}
    json.dump(st, open(os.path.join(OUT, f"statistici_sentinel3{suf}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in st.items() if k != "nopti"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        main(sys.argv[1], sys.argv[2], sys.argv[3])
    else:
        main()
