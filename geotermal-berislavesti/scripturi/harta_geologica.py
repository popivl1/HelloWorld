"""Georeferențiază și clasifică foaia 126b Călimănești (L-35-97-B) a Hărții Geologice 1:50.000 (IGG, 1977).

Rulare: python3 scripturi/harta_geologica.py CALE/Calimanesti.jpg
(scanarea nu este inclusă în repository; vezi README)

Pași:
 1. Georeferențiere: cele 4 colțuri ale chenarului interior (măsurate pe scanare) = colțurile foii
    L-35-97-B în sistemul Pulkovo 1942 (lat 45°10'–45°20' N, lon 24°15'–24°30' E). Transformare proiectivă
    pixel -> (lon, lat) Pulkovo, apoi Pulkovo 1942 -> WGS84 cu pyproj.
 2. Clasificare a culorilor (k-means pe culori, 16 clase) grupate manual în domenii stratigrafice.
 3. Filtru de majoritate pentru a elimina textul, liniile și haşurile; depozitele cuaternare sunt
    înlocuite cu formațiunea vecină dominantă (substratul de sub aluviuni).
 4. Izvoarele minerale (albastru) și termale (roșu-brun) marcate pe hartă, detectate automat și verificate vizual.

Ieșiri: date/geologie_126b.tif (raster WGS84 cu codurile de domeniu), date/geologie_126b.geojson,
        date/izvoare_harta_geologica.geojson
"""
import json
import os
import sys

import numpy as np
import rasterio
from PIL import Image
from pyproj import Transformer
from rasterio.features import shapes
from rasterio.transform import from_origin
from scipy import ndimage
from shapely.geometry import mapping, shape
from skimage.transform import ProjectiveTransform
from sklearn.cluster import KMeans

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATE = os.path.join(ROOT, "date")

# colțurile chenarului interior pe scanarea de 8000 x 6054 px (x, y)
PX = np.array([[2678, 786], [6238.5, 779], [6253.5, 4114.5], [2683, 4122]])
GEO = np.array([[24.25, 45 + 20 / 60], [24.5, 45 + 20 / 60], [24.5, 45 + 10 / 60], [24.25, 45 + 10 / 60]])

DOMENII = {0: "neclasificat", 1: "Cristalin (Precambrian, gnaise de Cozia)", 2: "Senonian (Campanian–Maastrichtian)",
           3: "Eocen inferior–mediu (conglomerate de Călimănești)", 4: "Eocen sup. (marne de Olănești)",
           5: "Oligocen–Miocen", 6: "Cuaternar (aluviuni, terase, alunecări)"}
# clasele k-means (vezi README) -> domenii; stabilite vizual, comparând cu legenda
KMAP = {"crist": [6, 11], "sen": [2], "eoc_cn": [4, 7, 14], "eoc_on": [5], "mio": [0, 9, 10, 15],
        "q": [1, 3, 8, 12], "linii": [13]}

# izvoare (pixeli pe scanare), verificate vizual; tip după culoarea simbolului (legenda: 32 minerale, 33 termale)
IZVOARE = [((3318, 1625), "termal"), ((3675, 2268), "termal"), ((3651, 2277), "termal"),
           ((3726, 2250), "mineral"), ((3943, 2257), "mineral"), ((3791, 2276), "mineral"),
           ((4237, 2356), "mineral"), ((3944, 2479), "mineral"), ((3961, 2537), "mineral"),
           ((3047, 3092), "mineral")]


def main(scan):
    im = Image.open(scan).convert("RGB")
    pt = ProjectiveTransform()
    pt.estimate(GEO, PX)  # (lon, lat Pulkovo) -> pixel
    tw = Transformer.from_crs("EPSG:4326", "EPSG:4284", always_xy=True)
    tp = Transformer.from_crs("EPSG:4284", "EPSG:4326", always_xy=True)

    # grilă WGS84 de ~10 m
    res = 0.0001
    lon0, lat0, lon1, lat1 = 24.245, 45.162, 24.505, 45.338
    nx, ny = int((lon1 - lon0) / res), int((lat1 - lat0) / res)
    tr = from_origin(lon0, lat1, res, res)
    LON, LAT = np.meshgrid(lon0 + res * (np.arange(nx) + 0.5), lat1 - res * (np.arange(ny) + 0.5))
    plon, plat = tw.transform(LON, LAT)
    pix = pt(np.column_stack([plon.ravel(), plat.ravel()]))
    inside = ((plon >= 24.25) & (plon <= 24.5) & (plat >= 45 + 10 / 60) & (plat <= 45 + 20 / 60)).ravel()

    a = np.asarray(im)
    xi = np.clip(np.round(pix[:, 0]).astype(int), 0, a.shape[1] - 1)
    yi = np.clip(np.round(pix[:, 1]).astype(int), 0, a.shape[0] - 1)
    rgb = a[yi, xi].reshape(ny, nx, 3).astype(float)
    rgb = ndimage.median_filter(rgb, size=(5, 5, 1))

    # k-means pe aceeași schemă ca la calibrare (centrele salvate în date/ pentru reproductibilitate)
    cpath = os.path.join(DATE, "geologie_kmeans_centre.json")
    if os.path.exists(cpath):
        centers = np.array(json.load(open(cpath)))
    else:
        sub = np.asarray(im.crop((2690, 795, 6240, 4110)).resize((887, 828), Image.BILINEAR)).astype(float)
        sub = ndimage.median_filter(sub, size=(5, 5, 1)).reshape(-1, 3)
        centers = KMeans(16, n_init=4, random_state=0).fit(sub[::7]).cluster_centers_
        json.dump(centers.round(1).tolist(), open(cpath, "w"))
    d = ((rgb.reshape(-1, 1, 3) - centers[None]) ** 2).sum(2)
    k = d.argmin(1).reshape(ny, nx)

    dom = np.zeros((ny, nx), np.uint8)
    for code, key in [(1, "crist"), (2, "sen"), (3, "eoc_cn"), (4, "eoc_on"), (5, "mio"), (6, "q")]:
        dom[np.isin(k, KMAP[key])] = code
    dom[~inside.reshape(ny, nx)] = 0

    # majoritate pe fereastră ~150 m pentru formațiunile pre-cuaternare
    def majority(arr, codes, size):
        votes = np.stack([ndimage.uniform_filter((arr == c).astype(np.float32), size) for c in codes])
        return np.array(codes)[votes.argmax(0)], votes.max(0)

    pre, _ = majority(dom, [1, 2, 3, 4, 5], 15)
    q = ndimage.uniform_filter((dom == 6).astype(np.float32), 15) > 0.5
    # substratul de sub cuaternar: formațiunea dominantă pe o fereastră mai largă (~600 m)
    sub, _ = majority(np.where(dom == 6, 0, dom), [1, 2, 3, 4, 5], 61)
    bed = np.where(q, sub, pre).astype(np.uint8)
    bed[~inside.reshape(ny, nx)] = 0
    surf = np.where(q, 6, bed).astype(np.uint8)
    surf[~inside.reshape(ny, nx)] = 0

    prof = dict(driver="GTiff", height=ny, width=nx, count=2, dtype="uint8", crs="EPSG:4326", transform=tr,
                compress="deflate", nodata=0)
    with rasterio.open(os.path.join(DATE, "geologie_126b.tif"), "w", **prof) as dst:
        dst.write(surf, 1)
        dst.write(bed, 2)
        dst.set_band_description(1, "domeniu la suprafață (inclusiv Cuaternar)")
        dst.set_band_description(2, "substrat pre-cuaternar")
        dst.update_tags(legenda=json.dumps(DOMENII, ensure_ascii=False))

    feats = []
    sm = ndimage.median_filter(surf, size=9)
    for g, v in shapes(sm, mask=sm > 0, transform=tr):
        p = shape(g).simplify(0.0002)
        if p.area > 1e-6:
            feats.append({"type": "Feature", "properties": {"cod": int(v), "domeniu": DOMENII[int(v)]},
                          "geometry": mapping(p)})
    json.dump({"type": "FeatureCollection", "features": feats},
              open(os.path.join(DATE, "geologie_126b.geojson"), "w"), ensure_ascii=False)

    inv = ProjectiveTransform()
    inv.estimate(PX, GEO)
    sp = []
    for (x, y), t in IZVOARE:
        lo, la = inv(np.array([[x, y]]))[0]
        lo, la = tp.transform(lo, la)
        sp.append({"type": "Feature", "properties": {"tip": t, "sursa": "Harta geologică 1:50.000, foaia 126b Călimănești (IGG 1977)",
                                                     "precizie": "±100–150 m (georeferențiere + simbol)"},
                   "geometry": {"type": "Point", "coordinates": [round(lo, 5), round(la, 5)]}})
    json.dump({"type": "FeatureCollection", "features": sp},
              open(os.path.join(DATE, "izvoare_harta_geologica.geojson"), "w"), ensure_ascii=False, indent=0)
    for c, n in DOMENII.items():
        print(c, n, round(float((bed == c).mean() * 100), 1), "%")


if __name__ == "__main__":
    main(sys.argv[1])
