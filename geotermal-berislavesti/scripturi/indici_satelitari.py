"""Indici spectrali Sentinel-2 și lineamente pentru zona Berislăvești.

Rulare: python3 scripturi/indici_satelitari.py   (din folderul geotermal-berislavesti)
Dacă sunteți în spatele unui proxy cu CA propriu, setați CURL_CA_BUNDLE.

Ieșiri:
  harta/indici_satelitari_berislavesti.png  – planșă cu compoziții și indici
  harta/lineamente_berislavesti.png         – lineamente, densitate, diagramă rose
  date/lineamente.geojson                   – segmentele de lineament (WGS84)
  date/scene_sentinel2.json                 – scenele folosite
  harta/statistici_satelitare.json          – statistici pe comună
"""
import json
import os

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import LightSource
from rasterio.enums import Resampling
from rasterio.features import geometry_mask, rasterize
from rasterio.warp import reproject, transform_bounds, transform_geom
from rasterio.windows import from_bounds
from scipy import ndimage
from shapely.geometry import LineString, mapping, shape
from skimage.feature import canny
from skimage.transform import probabilistic_hough_line

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE, OUT = os.path.join(ROOT, "date"), os.path.join(ROOT, "harta")
BBOX = (24.28, 45.18, 24.56, 45.36)
BASE = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/34/T/GR/"
# Scene alese: acoperire completă a zonei, nori < 2% pe tot tile-ul 34TGR
SCENE_VARA = ["2025/8/S2B_34TGR_20250830_0_L2A", "2026/9/S2C_34TGR_20260909_0_L2A",
              "2025/7/S2C_34TGR_20250726_0_L2A"]
SCENE_FARA_FRUNZE = ["2025/10/S2B_34TGR_20251029_1_L2A", "2026/3/S2C_34TGR_20260313_0_L2A"]
BENZI = ["B02", "B03", "B04", "B08", "B11", "B12", "SCL"]
DEM_FILE = os.path.join(ROOT, ".cache", "copernicus_N45_E024.tif")


def read_scene(path, grid):
    crs, tr, shp = grid
    out = {}
    for b in BENZI:
        with rasterio.open(f"/vsicurl/{BASE}{path}/{b}.tif") as r:
            w = from_bounds(*transform_bounds("EPSG:4326", r.crs, *BBOX), r.transform)
            rs = Resampling.nearest if b == "SCL" else Resampling.bilinear
            out[b] = r.read(1, window=w, out_shape=shp, resampling=rs, boundless=False).astype(np.float32)
    scl = out.pop("SCL")
    ok = np.isin(scl, [4, 5, 6, 7])  # vegetație, sol, apă, neclasificat; exclude nori/umbre/zăpadă
    for b in out:
        # în acest bucket (sentinel-s2-l2a-cogs) reflectanța e DN/10000, fără offset de aplicat
        out[b] = np.where(ok & (out[b] > 0), out[b] / 10000.0, np.nan)
    return out


def median(scenes, grid):
    stacks = [read_scene(s, grid) for s in scenes]
    return {b: np.nanmedian(np.stack([s[b] for s in stacks]), axis=0) for b in stacks[0]}


def nd(a, b):
    return (a - b) / (a + b + 1e-6)


def stretch(x, p=(2, 98)):
    lo, hi = np.nanpercentile(x, p)
    return np.clip((x - lo) / (hi - lo + 1e-9), 0, 1)


def main():
    # grilă de lucru: 10 m în UTM 34N, din banda B04
    with rasterio.open(f"/vsicurl/{BASE}{SCENE_VARA[0]}/B04.tif") as r:
        w = from_bounds(*transform_bounds("EPSG:4326", r.crs, *BBOX), r.transform)
        w = w.round_offsets().round_lengths()
        grid = (r.crs, r.window_transform(w), (int(w.height), int(w.width)))
    crs, tr, shp = grid
    ext = [tr.c, tr.c + tr.a * shp[1], tr.f + tr.e * shp[0], tr.f]

    S = median(SCENE_VARA, grid)
    L = median(SCENE_FARA_FRUNZE, grid)

    comuna_ll = json.load(open(os.path.join(DATE, "limita_comuna_berislavesti.geojson"), encoding="utf-8"))["features"][0]["geometry"]
    comuna = shape(transform_geom("EPSG:4326", crs, comuna_ll))
    in_c = ~geometry_mask([comuna], shp, tr)
    wells = json.load(open(os.path.join(DATE, "foraje_referinta.geojson"), encoding="utf-8"))["features"]
    wxy = [shape(transform_geom("EPSG:4326", crs, f["geometry"])).coords[0] for f in wells]

    idx = {
        "NDVI (vegetație)": (nd(S["B08"], S["B04"]), "RdYlGn", "vara"),
        "NDMI (umiditate vegetație/sol)": (nd(S["B08"], S["B11"]), "BrBG", "vara"),
        "NDWI McFeeters (apă de suprafață)": (nd(S["B03"], S["B08"]), "Blues", "vara"),
        "BSI (sol nud / rocă)": (nd(L["B11"] + L["B04"], L["B08"] + L["B02"]), "YlOrBr", "fără frunze"),
        "Oxizi de fier (B4/B2)": (L["B04"] / (L["B02"] + 1e-6), "Reds", "fără frunze"),
        "Fier feros (B12/B8 + B3/B4)": (L["B12"] / (L["B08"] + 1e-6) + L["B03"] / (L["B04"] + 1e-6), "Purples", "fără frunze"),
        "Argile / hidroxil (B11/B12)": (L["B11"] / (L["B12"] + 1e-6), "PuOr_r", "fără frunze"),
    }
    ndvi_l = nd(L["B08"], L["B04"])
    # anomalie de alterare: doar unde vegetația e rară (NDVI fără frunze < 0,35)
    rar = ndvi_l < 0.35
    z = lambda a: (a - np.nanmean(a[rar])) / (np.nanstd(a[rar]) + 1e-9)
    alter = np.where(rar, 0.5 * z(idx["Argile / hidroxil (B11/B12)"][0]) + 0.5 * z(idx["Oxizi de fier (B4/B2)"][0]), np.nan)
    alter_anom = alter > 1.5

    # ---------- planșa cu indici ----------
    fig, axs = plt.subplots(3, 4, figsize=(20, 14.5), constrained_layout=True)
    axs = axs.ravel()
    panels = [("Culori naturale (B4-B3-B2), vară", np.dstack([stretch(S[b]) for b in ("B04", "B03", "B02")])),
              ("Fals color infraroșu (B8-B4-B3), vară", np.dstack([stretch(S[b]) for b in ("B08", "B04", "B03")])),
              ("SWIR geologic (B12-B11-B4), fără frunze", np.dstack([stretch(L[b]) for b in ("B12", "B11", "B04")]))]
    for k, (t, rgb) in enumerate(panels):
        axs[k].imshow(np.nan_to_num(rgb), extent=ext)
        axs[k].set_title(t, fontsize=10, fontweight="bold")
    k = 3
    stats = {}
    for name, (arr, cm, sez) in idx.items():
        lo, hi = np.nanpercentile(arr, (2, 98))
        im = axs[k].imshow(arr, extent=ext, cmap=cm, vmin=lo, vmax=hi)
        plt.colorbar(im, ax=axs[k], shrink=0.7)
        axs[k].set_title(f"{name}\n({sez})", fontsize=10, fontweight="bold")
        v = arr[in_c & np.isfinite(arr)]
        stats[name] = {"mediana": round(float(np.median(v)), 3), "p10": round(float(np.percentile(v, 10)), 3),
                       "p90": round(float(np.percentile(v, 90)), 3), "sezon": sez}
        k += 1
    axs[k].imshow(np.dstack([stretch(L[b]) for b in ("B12", "B11", "B04")]).mean(axis=2), extent=ext, cmap="gray")
    axs[k].imshow(np.where(alter_anom, 1, np.nan), extent=ext, cmap="autumn", vmin=0, vmax=1)
    axs[k].set_title("Anomalii de alterare posibile\n(argile + oxizi de fier, z>1,5, doar sol nud)", fontsize=10, fontweight="bold")
    k += 1
    axs[k].imshow(stretch(ndvi_l), extent=ext, cmap="Greens")
    axs[k].set_title("NDVI fără frunze (mască: NDVI<0,35 = sol\nnud/arabil, unde indicii minerali sunt valizi)", fontsize=10, fontweight="bold")
    axs[k].contour(np.flipud(rar.astype(float)), levels=[0.5], extent=ext, colors="orange", linewidths=0.3, origin="lower")
    for ax in axs:
        ax.plot(*comuna.exterior.xy, color="black", lw=1.6)
        ax.plot(*comuna.exterior.xy, color="white", lw=0.6, ls="--")
        for x, y in wxy:
            ax.plot(x, y, "*", ms=10, mfc="yellow", mec="black", mew=0.6)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle("Berislăvești – imagini Sentinel-2 L2A și indici spectrali (contur negru = comuna; stele = forajele geotermale Cozia–Călimănești)",
                 fontsize=14, fontweight="bold")
    fig.text(0.01, 0.002, "Date: Copernicus Sentinel-2 L2A (ESA), tile 34TGR, mediane pe scenele "
             + ", ".join(s.split("_")[2] for s in SCENE_VARA + SCENE_FARA_FRUNZE)
             + ". Indicii minerali sunt de încredere doar pe sol nud; ~88% din comună are NDVI de vară >0,6 (pădure, pajiști dense).", fontsize=8, style="italic")
    fig.savefig(os.path.join(OUT, "indici_satelitari_berislavesti.png"), dpi=110)
    plt.close(fig)

    # ---------- lineamente din DEM (umbriri multi-azimut) ----------
    with rasterio.open(DEM_FILE) as r:
        dem = np.zeros((shp[0] // 3, shp[1] // 3), np.float32)
        tr30 = tr * tr.scale(3, 3)
        reproject(rasterio.band(r, 1), dem, dst_transform=tr30, dst_crs=crs, resampling=Resampling.bilinear)
    segs = []
    for az in (0, 45, 90, 135):
        hs = LightSource(azdeg=az, altdeg=30).hillshade(dem, vert_exag=2, dx=30, dy=30)
        ed = canny(ndimage.gaussian_filter(hs, 1.5), sigma=2.0, low_threshold=0.06, high_threshold=0.15)
        for (c0, r0), (c1, r1) in probabilistic_hough_line(ed, threshold=10, line_length=20, line_gap=3, rng=0):
            x0, y0 = tr30 * (c0, r0); x1, y1 = tr30 * (c1, r1)
            segs.append(LineString([(x0, y0), (x1, y1)]))
    # elimină duplicatele aproape identice (același segment găsit pe mai multe azimuturi)
    uniq = []
    for s in segs:
        if not any(s.hausdorff_distance(u) < 90 for u in uniq if u.distance(s) < 90):
            uniq.append(s)
    lin_ll = [transform_geom(crs, "EPSG:4326", mapping(s)) for s in uniq]
    feats = []
    for s, g in zip(uniq, lin_ll):
        (x0, y0), (x1, y1) = s.coords
        azm = (np.degrees(np.arctan2(x1 - x0, y1 - y0)) + 180) % 180
        feats.append({"type": "Feature", "properties": {"lungime_m": round(s.length), "azimut_grd": round(float(azm))},
                      "geometry": g})
    json.dump({"type": "FeatureCollection", "features": feats}, open(os.path.join(DATE, "lineamente.geojson"), "w"))

    # densitate (km/km²) pe fereastră de ~1 km
    burn = rasterize([(s.buffer(0.1), 1) for s in uniq], out_shape=dem.shape, transform=tr30, all_touched=True).astype(float)
    dens = ndimage.uniform_filter(burn, size=33) / 0.03  # fracție pixeli × (1 / lățime pixel 0,03 km) ≈ km/km²
    in30 = ~geometry_mask([comuna], dem.shape, tr30)
    az = np.array([f["properties"]["azimut_grd"] for f in feats])
    ln = np.array([f["properties"]["lungime_m"] for f in feats])
    inside = np.array([comuna.intersects(s) for s in uniq])

    fig = plt.figure(figsize=(17, 7.2), constrained_layout=True)
    gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 0.55])
    ax1, ax2 = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])
    ax3 = fig.add_subplot(gs[2], projection="polar")
    hs = LightSource(azdeg=315, altdeg=40).hillshade(dem, vert_exag=2, dx=30, dy=30)
    ext30 = [tr30.c, tr30.c + tr30.a * dem.shape[1], tr30.f + tr30.e * dem.shape[0], tr30.f]
    ax1.imshow(hs, extent=ext30, cmap="gray")
    for s in uniq:
        ax1.plot(*s.xy, color="red", lw=0.9)
    ax1.set_title(f"Lineamente morfologice (n={len(uniq)}) din DEM\numbrire multi-azimut 0/45/90/135°, Canny + Hough", fontsize=10, fontweight="bold")
    im = ax2.imshow(np.where(dens > 0, dens, np.nan), extent=ext30, cmap="magma_r")
    plt.colorbar(im, ax=ax2, shrink=0.8, label="km lineament / km²")
    ax2.imshow(hs, extent=ext30, cmap="gray", alpha=0.35)
    ax2.set_title("Densitatea lineamentelor (fereastră ~1 km)\nzone fracturate = permeabilitate posibil mai mare", fontsize=10, fontweight="bold")
    for ax in (ax1, ax2):
        ax.plot(*comuna.exterior.xy, color="black", lw=1.8)
        for x, y in wxy:
            ax.plot(x, y, "*", ms=11, mfc="yellow", mec="black")
        ax.set_xticks([]); ax.set_yticks([])
    bins = np.radians(np.arange(0, 181, 10))
    h, _ = np.histogram(np.radians(az), bins=bins, weights=ln)
    th = np.concatenate([bins[:-1], bins[:-1] + np.pi]); hh = np.concatenate([h, h])
    ax3.bar(th, hh / 1000, width=np.radians(10), color="#b30000", edgecolor="k", align="edge")
    ax3.set_theta_zero_location("N"); ax3.set_theta_direction(-1); ax3.set_yticklabels([])
    ax3.set_title("Diagramă rose a lineamentelor\n(ponderată cu lungimea)", fontsize=10, fontweight="bold")
    fig.suptitle("Berislăvești – analiza lineamentelor (fracturi/falii posibile)", fontsize=13, fontweight="bold")
    fig.savefig(os.path.join(OUT, "lineamente_berislavesti.png"), dpi=130)
    plt.close(fig)

    dom = np.argmax(h)
    stats["lineamente"] = {"numar_total_zona": len(uniq), "numar_in_comuna": int(inside.sum()),
                           "lungime_totala_in_comuna_km": round(float(ln[inside].sum()) / 1000, 1),
                           "densitate_medie_comuna_km_km2": round(float(dens[in30].mean()), 2),
                           "directie_dominanta_grd": f"{dom * 10}–{dom * 10 + 10}"}
    stats["anomalii_alterare_comuna_ha"] = round(float((alter_anom & in_c).sum()) * 0.01, 1)
    stats["sol_nud_fara_frunze_comuna_pct"] = round(float((rar & in_c).sum() / in_c.sum() * 100), 1)
    stats["padure_vara_ndvi_gt_0_6_pct"] = round(float(((nd(S["B08"], S["B04"]) > 0.6) & in_c).sum() / in_c.sum() * 100), 1)
    json.dump({"scene_vara": SCENE_VARA, "scene_fara_frunze": SCENE_FARA_FRUNZE, "tile": "34TGR",
               "sursa": BASE}, open(os.path.join(DATE, "scene_sentinel2.json"), "w"), indent=1)
    json.dump(stats, open(os.path.join(OUT, "statistici_satelitare.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
