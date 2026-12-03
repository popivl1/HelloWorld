"""Analiză termală Landsat 8 (banda 10, TIRS) pentru zona Berislăvești.

Rulare: python3 scripturi/landsat_termal.py   (după indici_satelitari.py; setați CURL_CA_BUNDLE la nevoie)

Pași:
 1. Citește scenele Landsat 8 Collection 1 L1TP (arhiva publică Google Cloud) pe fereastra zonei.
 2. Temperatura de strălucire TOA (B10) -> LST cu emisivitate din NDVI (metoda pragurilor NDVI, Sobrino 2004).
    Fără corecție atmosferică (nu există date de vapori de apă la îndemână): valorile absolute au o eroare
    de câteva grade, dar contrastele locale din aceeași scenă sunt utilizabile.
 3. Pentru fiecare scenă: regresie LST ~ altitudine + iluminare (cos i) + NDVI; reziduul standardizat (z)
    elimină efectele de relief, expunere și vegetație.
 4. Anomalie persistentă = z > 2 în cel puțin 60% din scenele de iarnă valide.

Ieșiri: harta/landsat_termal_berislavesti.png, harta/statistici_landsat.json, date/scene_landsat.json,
        date/anomalii_termale.geojson
"""
import json
import os
import re

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
import requests
from matplotlib.colors import LightSource
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, shapes
from rasterio.transform import from_origin
from rasterio.vrt import WarpedVRT
from rasterio.warp import reproject, transform_bounds, transform_geom
from scipy import ndimage
from shapely.geometry import shape, mapping

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE, OUT = os.path.join(ROOT, "date"), os.path.join(ROOT, "harta")
G = "https://storage.googleapis.com/gcp-public-data-landsat/LC08/01/"
BBOX = (24.28, 45.18, 24.56, 45.36)
CRS = "EPSG:32634"
# Scene alese: nori < 3% pe scenă. Iarnă/toamnă târzie = soare jos, încălzire solară minimă.
IARNA = ["183/029/LC08_L1TP_183029_20180106_20180118_01_T1",
         "184/029/LC08_L1TP_184029_20151223_20170331_01_T1",
         "183/029/LC08_L1TP_183029_20140111_20170427_01_T1",
         "183/029/LC08_L1TP_183029_20150114_20170415_01_T1",
         "183/029/LC08_L1TP_183029_20131108_20170429_01_T1",
         "184/029/LC08_L1TP_184029_20151105_20170402_01_T1",
         "183/029/LC08_L1TP_183029_20151114_20170402_01_T1",
         "184/029/LC08_L1TP_184029_20211121_20211130_01_T1"]
VARA = ["184/029/LC08_L1TP_184029_20200830_20200906_01_T1",
        "184/029/LC08_L1TP_184029_20190812_20190820_01_T1",
        "184/029/LC08_L1TP_184029_20210801_20210811_01_T1"]
DEM_FILE = os.path.join(ROOT, ".cache", "copernicus_N45_E024.tif")


def grid():
    l, b, r, t = transform_bounds("EPSG:4326", CRS, *BBOX)
    l, t = np.floor(l / 30) * 30, np.ceil(t / 30) * 30
    w, h = int(np.ceil((r - l) / 30)), int(np.ceil((t - b) / 30))
    return from_origin(l, t, 30, 30), (h, w)


def resolve(sid):
    """Numele exact al produsului (data procesării diferă de la scenă la scenă)."""
    pr, name = sid.rsplit("/", 1)
    d = requests.get("https://storage.googleapis.com/storage/v1/b/gcp-public-data-landsat/o",
                     params={"prefix": f"LC08/01/{pr}/{name[:25]}", "delimiter": "/"}, timeout=60).json()
    t1 = [p for p in d.get("prefixes", []) if p.rstrip("/").endswith("_T1")]
    return (t1 or d.get("prefixes", []))[0].rstrip("/")


def band(prefix, n, b, tr, shp, rs=Resampling.bilinear):
    dst = np.full(shp, np.nan, np.float32)
    with rasterio.open(f"/vsicurl/https://storage.googleapis.com/gcp-public-data-landsat/{prefix}/{n}_{b}.TIF") as src:
        with WarpedVRT(src, crs=CRS, transform=tr, width=shp[1], height=shp[0], resampling=rs,
                       src_nodata=0, nodata=np.nan, dtype="float32") as v:
            dst = v.read(1)
    return dst


def scene(sid, tr, shp):
    prefix = resolve(sid)
    n = prefix.split("/")[-1]
    mtl = requests.get(f"https://storage.googleapis.com/gcp-public-data-landsat/{prefix}/{n}_MTL.txt", timeout=60).text
    g = lambda k: float(re.search(k + r" = (\S+)", mtl).group(1))
    sun_el, sun_az = g("SUN_ELEVATION"), g("SUN_AZIMUTH")
    sin_e = np.sin(np.radians(sun_el))
    b4 = band(prefix, n, "B4", tr, shp) * g("REFLECTANCE_MULT_BAND_4") + g("REFLECTANCE_ADD_BAND_4")
    b5 = band(prefix, n, "B5", tr, shp) * g("REFLECTANCE_MULT_BAND_5") + g("REFLECTANCE_ADD_BAND_5")
    b4, b5 = b4 / sin_e, b5 / sin_e
    L = band(prefix, n, "B10", tr, shp) * g("RADIANCE_MULT_BAND_10") + g("RADIANCE_ADD_BAND_10")
    bt = g("K2_CONSTANT_BAND_10") / np.log(g("K1_CONSTANT_BAND_10") / L + 1)
    qa = band(prefix, n, "BQA", tr, shp, Resampling.nearest)
    qa = np.nan_to_num(qa).astype(np.uint16)
    bad = ((qa & (1 << 4)) > 0) | (((qa >> 7) & 3) == 3) | (((qa >> 9) & 3) == 3) | (((qa >> 11) & 3) == 3) | (qa & 1 > 0)
    ndvi = (b5 - b4) / (b5 + b4 + 1e-6)
    pv = np.clip((ndvi - 0.2) / 0.3, 0, 1) ** 2
    eps = np.where(ndvi < 0, 0.991, np.where(ndvi < 0.2, 0.973, np.where(ndvi > 0.5, 0.99, 0.004 * pv + 0.986)))
    lst = bt / (1 + (10.895e-6 * bt / 1.4388e-2) * np.log(eps)) - 273.15
    lst[bad | ~np.isfinite(lst)] = np.nan
    return dict(id=n, date=n[17:25], sun_el=sun_el, sun_az=sun_az, lst=lst, ndvi=ndvi)


def residual(sc, dem, slope, aspect, valid):
    zen, az = np.radians(90 - sc["sun_el"]), np.radians(sc["sun_az"])
    cos_i = np.cos(zen) * np.cos(slope) + np.sin(zen) * np.sin(slope) * np.cos(az - aspect)
    m = valid & np.isfinite(sc["lst"]) & (sc["ndvi"] > 0.05)  # exclude apa
    X = np.column_stack([np.ones(m.sum()), dem[m], cos_i[m], sc["ndvi"][m]])
    coef, *_ = np.linalg.lstsq(X, sc["lst"][m], rcond=None)
    pred = coef[0] + coef[1] * dem + coef[2] * cos_i + coef[3] * sc["ndvi"]
    r = sc["lst"] - pred
    r[~m] = np.nan
    sd = np.nanstd(r)
    r2 = 1 - np.nanvar(r) / np.nanvar(sc["lst"][m])
    return r / sd, dict(lapse_C_per_km=round(coef[1] * 1000, 2), coef_cos_i=round(coef[2], 2),
                        coef_ndvi=round(coef[3], 2), r2=round(float(r2), 2), sd_C=round(float(sd), 2))


def main():
    tr, shp = grid()
    ext = [tr.c, tr.c + 30 * shp[1], tr.f - 30 * shp[0], tr.f]
    dem = np.zeros(shp, np.float32)
    with rasterio.open(DEM_FILE) as r:
        reproject(rasterio.band(r, 1), dem, dst_transform=tr, dst_crs=CRS, resampling=Resampling.bilinear)
    gy, gx = np.gradient(dem, -30, 30)
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, -gy) % (2 * np.pi)  # 0 = N, sensul acelor de ceasornic
    com_ll = json.load(open(os.path.join(DATE, "limita_comuna_berislavesti.geojson"), encoding="utf-8"))["features"][0]["geometry"]
    comuna = shape(transform_geom("EPSG:4326", CRS, com_ll))
    in_c = ~geometry_mask([comuna], shp, tr)
    wells = [shape(transform_geom("EPSG:4326", CRS, f["geometry"])).coords[0] for f in
             json.load(open(os.path.join(DATE, "foraje_referinta.geojson"), encoding="utf-8"))["features"]]
    valid = np.isfinite(dem)

    res = {"iarna": [], "vara": []}
    meta = []
    for key, lst_ids in (("iarna", IARNA), ("vara", VARA)):
        for sid in lst_ids:
            try:
                sc = scene(sid, tr, shp)
            except Exception as e:  # scenă indisponibilă
                print("sar peste", sid, e)
                continue
            cover = np.isfinite(sc["lst"][in_c]).mean()
            if cover < 0.7:
                print("acoperire insuficientă", sc["id"], round(cover, 2))
                continue
            z, st = residual(sc, dem, slope, aspect, valid)
            st.update(id=sc["id"], data=sc["date"], sezon=key, soare_elev=round(sc["sun_el"], 1),
                      acoperire_comuna=round(float(cover), 2),
                      lst_mediana_comuna_C=round(float(np.nanmedian(sc["lst"][in_c])), 1))
            meta.append(st)
            res[key].append((sc, z))
            print(st)

    zw = np.stack([z for _, z in res["iarna"]])
    nvalid = np.isfinite(zw).sum(0)
    hot = (np.nan_to_num(zw) > 2).sum(0)
    frac = np.where(nvalid >= 3, hot / np.maximum(nvalid, 1), np.nan)
    zmean = np.nanmean(zw, axis=0)
    zs = np.nanmean(np.stack([z for _, z in res["vara"]]), axis=0) if res["vara"] else None
    ndvi_med = np.nanmedian(np.stack([s["ndvi"] for s, _ in res["vara"] or res["iarna"]]), axis=0)
    # anomalie candidată: caldă iarna în majoritatea scenelor, dar NU caldă și vara
    # (petele calde în ambele anotimpuri sunt aproape sigur efecte de folosință a terenului: pajiști, arături)
    persist_all = (frac >= 0.6) & (zmean > 1.5)
    persist = persist_all & ((zs < 0.5) if zs is not None else True)
    lbl, n = ndimage.label(persist)
    feats = []
    for i in range(1, n + 1):
        m = lbl == i
        if m.sum() < 3:  # minim 3 pixeli (~0,27 ha)
            continue
        g = [shape(s) for s, v in shapes(m.astype(np.uint8), mask=m, transform=tr) if v == 1]
        poly = max(g, key=lambda p: p.area)
        c = poly.centroid
        tip = "urban/sol nud (probabil artificial)" if np.nanmean(ndvi_med[m]) < 0.35 else "vegetat (de verificat)"
        feats.append({"type": "Feature", "properties": {
            "suprafata_ha": round(m.sum() * 0.09, 2), "z_mediu_iarna": round(float(np.nanmean(zmean[m])), 2),
            "frecventa_iarna": round(float(np.nanmean(frac[m])), 2), "ndvi_vara": round(float(np.nanmean(ndvi_med[m])), 2),
            "in_comuna": bool(comuna.intersects(poly)), "tip_probabil": tip,
            "alt_m": round(float(np.mean(dem[m])))}, "geometry": transform_geom(CRS, "EPSG:4326", mapping(c))})
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(DATE, "anomalii_termale.geojson"), "w"),
              ensure_ascii=False, indent=0)
    json.dump(meta, open(os.path.join(DATE, "scene_landsat.json"), "w"), indent=1)

    # ---------- figura ----------
    hs = LightSource(azdeg=315, altdeg=40).hillshade(dem, vert_exag=2, dx=30, dy=30)
    first_w = res["iarna"][0][0]
    first_s = res["vara"][0][0] if res["vara"] else None
    fig, axs = plt.subplots(2, 3, figsize=(19, 12.5), constrained_layout=True)
    axs = axs.ravel()

    def show(ax, arr, cmap, title, lo=None, hi=None, label=""):
        ax.imshow(hs, extent=ext, cmap="gray")
        if lo is None:
            lo, hi = np.nanpercentile(arr, (2, 98))
        im = ax.imshow(arr, extent=ext, cmap=cmap, vmin=lo, vmax=hi, alpha=0.8)
        plt.colorbar(im, ax=ax, shrink=0.75, label=label)
        ax.set_title(title, fontsize=10.5, fontweight="bold")

    show(axs[0], first_w["lst"], "inferno", f"LST iarnă – {first_w['date'][:4]}-{first_w['date'][4:6]}-{first_w['date'][6:]}\n(soare la {first_w['sun_el']:.0f}°)", label="°C")
    if first_s is not None:
        show(axs[1], first_s["lst"], "inferno", f"LST vară – {first_s['date'][:4]}-{first_s['date'][4:6]}-{first_s['date'][6:]}\n(soare la {first_s['sun_el']:.0f}°)", label="°C")
    show(axs[2], zmean, "RdBu_r", f"Reziduu termal mediu, iarnă (n={len(res['iarna'])} scene)\ncorectat pentru altitudine, iluminare, NDVI", -2.5, 2.5, "z (abateri standard)")
    if zs is not None:
        show(axs[3], zs, "RdBu_r", f"Reziduu termal mediu, vară (n={len(res['vara'])} scene)", -2.5, 2.5, "z")
    show(axs[4], frac, "YlOrRd", "Frecvența anomaliilor calde (z>2)\nîn scenele de iarnă", 0, 1, "fracție din scene")
    ax = axs[5]
    ax.imshow(hs, extent=ext, cmap="gray")
    ax.imshow(np.where(persist_all & ~persist, 1, np.nan), extent=ext, cmap="Greys", vmin=0, vmax=1.5)
    ax.imshow(np.where(persist, 1, np.nan), extent=ext, cmap="autumn", vmin=0, vmax=1)
    for f in feats:
        x, y = shape(transform_geom("EPSG:4326", CRS, f["geometry"])).coords[0]
        urb = f["properties"]["tip_probabil"].startswith("urban")
        ax.plot(x, y, "o", ms=8, mfc="none", mec="#555" if urb else "red", mew=1.4)
    ax.set_title("Anomalii candidate: calde iarna (≥60% scene), dar nu vara\n(gri = calde în ambele anotimpuri ⇒ folosință teren)", fontsize=10.5, fontweight="bold")
    for a in axs:
        a.plot(*comuna.exterior.xy, color="black", lw=1.8)
        a.plot(*comuna.exterior.xy, color="white", lw=0.6, ls="--")
        for x, y in wells:
            a.plot(x, y, "*", ms=11, mfc="yellow", mec="black")
        a.set_xticks([]); a.set_yticks([])
    fig.suptitle("Berislăvești – analiză termală Landsat 8 TIRS (banda 10, 100 m nativ, livrată la 30 m)", fontsize=14, fontweight="bold")
    fig.text(0.01, 0.002, "Date: Landsat 8 Collection 1 L1TP, USGS/NASA, arhiva publică Google Cloud. Scene: "
             + ", ".join(m["data"] for m in meta) + ". LST fără corecție atmosferică; reziduuri din regresie pe scenă.",
             fontsize=8, style="italic")
    fig.savefig(os.path.join(OUT, "landsat_termal_berislavesti.png"), dpi=110)

    st = {"scene": meta,
          "pixeli_calzi_iarna_si_vara_ha": round(float((persist_all & ~persist).sum()) * 0.09, 1),
          "anomalii_persistente_total": len(feats),
          "anomalii_in_comuna": [f["properties"] for f in feats if f["properties"]["in_comuna"]],
          "z_iarna_comuna_p99": round(float(np.nanpercentile(zmean[in_c], 99)), 2),
          "z_iarna_langa_foraje_max": round(float(max(np.nanmax(zmean[max(0, int((tr.f - y) / 30) - 17):int((tr.f - y) / 30) + 17,
                                                                         max(0, int((x - tr.c) / 30) - 17):int((x - tr.c) / 30) + 17])
                                                       for x, y in wells)), 2)}
    json.dump(st, open(os.path.join(OUT, "statistici_landsat.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in st.items() if k != "scene"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
