# Potențialul geotermal al comunei Berislăvești (jud. Vâlcea)

**Studiu preliminar de birou, decembrie 2026.** Lucrarea se bazează numai pe date publice. Nu s-au făcut măsurători în teren și nu s-a consultat nicio hartă geologică la scară mare. Rezultatul este un **indice calitativ de favorabilitate**, nu o evaluare de resurse sau rezerve.

![Harta potențialului geotermal](harta/harta_potential_geotermal_berislavesti.png)

## Concluzii pe scurt

1. **Comuna nu are niciun foraj geotermal sau izvor termal cunoscut** în sursele consultate. Cea mai apropiată resursă dovedită este zăcământul **Cozia–Căciulata–Călimănești** de pe Valea Oltului (forajele 1006, 1008 și 1009). Acesta produce apă de **92–95 °C** din foraje de **peste 3.000 m**, în siltite fisurate de vârstă senoniană, la debite de **8,5–22 l/s** pe sondă. Apa conține metan dizolvat și are o mineralizare totală de **13–16 g/l**.
2. Teritoriul comunei se află la **4,9–13,2 km** est de aceste foraje, în aceeași unitate geologică: depresiunea Călimănești–Jiblea–Berislăvești, cu depozite cretacice, paleogene și neogene care se înclină spre sud. De aceea este **plauzibil**, dar **nedemonstrat**, ca rezervorul senonian să continue sub comună.
3. **Potențial de adâncime:** zona de vest și centru a comunei (Berislăvești, Dângești, Brădișor, Stoenești) are favorabilitate **moderată** pe aproximativ 18 km². Rădăcinești, Scăueni, Robaia și sud-estul comunei au favorabilitate **scăzută**, iar rama montană din nord are favorabilitate **foarte scăzută**. Pe baza gradientului observat la Călimănești, temperatura estimată la 3.000 m este de **aproximativ 90–115 °C**. Existența unei ape termale exploatabile depinde însă de prezența și permeabilitatea rezervorului, care pot fi stabilite numai prin geofizică și foraj.
4. **Potențial de mică adâncime (pompe de căldură):** este **disponibil practic peste tot** în comună. Pe aproximativ 50 km², adică pe versanții moderați și în vetrele satelor, se pot folosi sonde verticale. Pe lunca Coiștei / a Sălătrucelului (circa 1 km²) se pot folosi și sisteme deschise pe apa freatică. Aceasta este **opțiunea realistă pe termen scurt** pentru clădiri publice și locuințe.
5. **Imaginile satelitare** (Sentinel-2, 7 indici spectrali, plus lineamente extrase din DEM) **nu arată nicio anomalie de suprafață clară** legată de ape termale. Comuna este acoperită aproape în totalitate de vegetație: 88% din suprafață are NDVI de vară peste 0,6. Lineamentele au două direcții dominante, **NV–SE (130–140°)** și NE–SV, aceleași cu direcțiile structurale carpatice. Densitatea lor este mai mare în centrul și estul comunei.
6. **Analiza termală Landsat 8:** am folosit 4 scene de iarnă și 3 de vară. Nu am găsit o anomalie termală de suprafață regională. Apare un singur punct candidat în comună, de **0,5 ha, la nord de Dângești** (45,306° N, 24,433° E, 639 m), care trebuie verificat în teren. Nici zăcământul dovedit de la Călimănești nu are semnătură termală la suprafață, deci metoda are sensibilitate redusă pentru rezervoare de adâncime.

## Rezultate pe sate (panoul A)

| Sat | Distanța față de foraje (km) | Indice | Clasă |
|---|---|---|---|
| Berislăvești | 7,5 | 0,33 | Moderată |
| Dângești | 7,0 | 0,31 | Moderată |
| Brădișor | 6,5 | 0,29 | Moderată |
| Stoenești | 6,9 | 0,27 | Moderată |
| Rădăcinești | 8,2 | 0,23 | Scăzută (la limită) |
| Scăueni | 8,8 | 0,21 | Scăzută |
| Robaia | 11,0 | 0,16 | Scăzută |

Suprafețele pe clase în interiorul comunei (66,6 km² după limita din OSM) sunt: moderată 18,4 km², scăzută 30,1 km², foarte scăzută 18,2 km². Nicio zonă din comună nu atinge clasa „moderat–ridicată”. Valorile complete se găsesc în [`harta/statistici.json`](harta/statistici.json).

## Analiza imaginilor satelitare

![Indici Sentinel-2](harta/indici_satelitari_berislavesti.png)

**Date:** Copernicus Sentinel-2 L2A, tile 34TGR, 10–20 m. Am folosit mediane pe 3 scene de vară fără nori (26.07.2025, 30.08.2025, 09.09.2026), pentru vegetație și umiditate, și pe 2 scene din sezonul fără frunze (29.10.2025, 13.03.2026), pentru indicii minerali. Norii, umbrele și zăpada au fost mascați cu stratul SCL. Lista scenelor este în `date/scene_sentinel2.json`.

| Indice | Formula (benzi S2) | Ce caută | Mediana în comună (p10–p90) |
|---|---|---|---|
| NDVI | (B8−B4)/(B8+B4) | vegetație; stres al vegetației în jurul emergențelor calde/gazoase | 0,87 (0,58–0,91) |
| NDMI | (B8−B11)/(B8+B11) | umiditate a solului și vegetației (izvoare, zone mlăștinoase) | 0,27 (0,02–0,38) |
| NDWI | (B3−B8)/(B3+B8) | apă de suprafață | −0,78 |
| BSI | ((B11+B4)−(B8+B2))/((B11+B4)+(B8+B2)) | sol nud / rocă la zi | 0,10 (−0,04–0,20) |
| Oxizi de fier | B4/B2 | limonit, hematit (alterare, precipitate) | 3,0 (2,0–6,0) |
| Fier feros | B12/B8 + B3/B4 | minerale cu Fe²⁺ | 1,38 (1,02–1,63) |
| Argile / hidroxil | B11/B12 | minerale argiloase (alterare hidrotermală, marne) | 1,64 (1,52–1,82) |
| Anomalie de alterare | z(argile) + z(oxizi Fe) > 1,5 pe sol nud | zone candidate de alterare | 0,7 ha în comună |

Compozițiile color incluse sunt: culori naturale (B4-B3-B2), fals color infraroșu (B8-B4-B3) și compoziția SWIR geologică (B12-B11-B4).

**Interpretare:**
- **Nu există anomalii semnificative.** Cele aproximativ 0,7 ha marcate drept „alterare” sunt parcele mici, arate sau erodate, și nu se grupează de-a lungul vreunei falii. Valorile ridicate ale raportului de argile din nordul comunei se suprapun pe versanți împăduriți și umbriți, deci sunt mai degrabă un efect de vegetație și iluminare decât un semnal mineral.
- **Limita principală:** indicii minerali sunt de încredere numai pe sol nud. În comună, doar aproximativ 2% din suprafață are NDVI sub 0,35 chiar și în sezonul fără frunze. Restul este pădure și pajiște, care maschează semnalul rocii.
- Zonele cu NDMI scăzut sunt pajiștile și terenurile agricole din jurul satelor (efect de folosință a terenului). Nu am găsit pete umede izolate care să sugereze izvoare necartate.
- Apele termale de la Călimănești nu au nici ele o semnătură spectrală vizibilă. Sunt captate prin foraje de 3 km, iar rezervorul nu iese la suprafață. Prin urmare, absența unei anomalii spectrale la Berislăvești **nu exclude** existența unui rezervor la adâncime.

### Lineamente (fracturi posibile)

![Lineamente](harta/lineamente_berislavesti.png)

Lineamentele au fost extrase automat din DEM-ul Copernicus de 30 m: umbriri sub 4 azimuturi (0/45/90/135°), detector de margini Canny, transformata Hough, segmente de cel puțin 600 m și eliminarea duplicatelor. Rezultatul este de **1.136 lineamente** în zona analizată, dintre care **231** în comună, cu o lungime totală de 200 km și o densitate medie de aproximativ 3,4 km/km². Direcția dominantă este **NV–SE (130–140°)**, cu o a doua familie NE–SV.

- Fracturile pot crește permeabilitatea rezervorului. De aceea, densitatea lineamentelor intră în indicele din panoul A ca un **modificator de ±15%**.
- **Atenție:** o parte importantă a lineamentelor automate sunt de fapt văi, creste sau margini de versant, nu falii. Fără verificare în teren sau pe harta geologică, ele sunt doar **candidate**.

### Analiză termală Landsat 8 (TIRS, banda 10)

![Landsat termal](harta/landsat_termal_berislavesti.png)

**Date:** Landsat 8 Collection 1 L1TP (USGS/NASA), arhiva publică Google Cloud, path/row 183/029 și 184/029, cu nori sub 3%. Din 8 scene de iarnă/toamnă târzie selectate, 4 au acoperit cel puțin 70% din comună fără nori sau zăpadă: 05.11.2015, 23.12.2015, 11.01.2014 și 21.11.2021. Pentru comparație am folosit 3 scene de vară: 12.08.2019, 30.08.2020 și 01.08.2021. Detaliile sunt în `date/scene_landsat.json`.

**Metodă** (`scripturi/landsat_termal.py`):
1. Temperatura de strălucire din banda 10, transformată în **temperatura suprafeței (LST)** cu emisivitate estimată din NDVI (metoda pragurilor NDVI, Sobrino et al. 2004).
2. Pentru fiecare scenă, regresie LST ~ altitudine + iluminare solară (cos i, calculat din DEM și poziția soarelui) + NDVI. **Reziduul standardizat (z)** elimină efectele de relief, expunere și vegetație. R² a fost 0,27–0,55 iarna și 0,72–0,80 vara. Gradientul altitudinal a ieșit între −2 și −6 °C/km.
3. **Anomalie candidată** = z > 2 în cel puțin 60% din scenele de iarnă, z mediu peste 1,5 și **fără** anomalie caldă vara (z de vară sub 0,5). Am ales scenele de iarnă pentru că încălzirea solară este minimă (soare la 20–28°), iar un flux geotermal s-ar vedea relativ mai bine. Petele calde în ambele anotimpuri (≈169 ha în zonă) sunt pajiști, arături sau versanți însoriți, adică efecte de folosință a terenului.

**Rezultate:**
- **8 anomalii candidate** în toată zona analizată, fiecare de 0,3–0,6 ha. **Una singură este în comună:** 0,54 ha, la 45,3062° N / 24,4328° E, 639 m altitudine, la nord de Dângești, în zonă vegetată (NDVI de vară 0,69). Celelalte sunt pe versanții Coziei și la est de comună.
- **Lângă forajele dovedite de la Căciulata–Cozia nu apare nicio anomalie** (z maxim 1,9). Este un rezultat de control important: un rezervor la 3 km, fără emergențe naturale, **nu produce semnal termal la suprafață** detectabil de Landsat. Prin urmare, **absența anomaliilor în comună nu este un argument contra potențialului de adâncime**, iar candidata de la Dângești nu este o dovadă pentru el.
- Candidata de la Dângești poate fi un izvor necartat, un mic drenaj de ape subterane mai calde, un efect de folosință a terenului sau, cel mai probabil, zgomot. Rezoluția nativă TIRS este de 100 m, iar suprafața candidatei e sub un pixel nativ. Recomandăm o **verificare simplă în teren**: termometru în izvoare sau pâraie, eventual o observație iarna, când zăpada se topește mai repede deasupra surselor calde.

**Limitări:** LST fără corecție atmosferică (eroare absolută de ±2–3 °C; contrastele din aceeași scenă rămân utilizabile); scene de zi (Landsat nu achiziționează sistematic noaptea aici); numai 4 scene de iarnă valide; arhiva Collection 1 se oprește la sfârșitul lui 2021.

### Ce nu am putut folosi

- **Landsat 9 / Collection 2 și scene de noapte, ASTER, ECOSTRESS:** nu au fost accesibile din mediul de lucru folosit. Scenele de noapte din iarnă ar fi cele mai sensibile la anomalii geotermale. Merită comandate de la USGS pentru zona Dângești și lineamentele NV–SE.
- **InSAR Sentinel-1:** ar fi util pentru cartarea alunecărilor active, înainte de amplasarea oricărui foraj.

## Date de referință din literatură (Valea Oltului)

| Parametru | Valoare | Sursa |
|---|---|---|
| Temperatura la capul de sondă | 90–95 °C; 92–96 °C; 70–95 °C; 92–95 °C | [1] text; [1] tab. 1; [2]; [3] |
| Adâncime | 1.900–2.200 m [1]; 2.700–3.250 m [2]; >3.000 m [3] | |
| Debit | 10–20 l/s [1]; 8,5–22 l/s [2]; 18 l/s la sonda 1009, 50,4 l/s cumulat pentru 3 sonde [3] | |
| Mineralizare (TDS) | 13–15,7 g/l | [1], [2] |
| Gaze | 1–2,8 Nm³/m³, peste 90% metan | [1], [2], [3] |
| Rezervor | siltite fisurate / gresii, Senonian (Cretacic superior) | [1], [2] |
| Gradient geotermic | 3,0–3,5 °C/100 m [2]; 4,6–4,8 °C/100 m [1] | |
| Putere instalată | 12,5–18 MWt, din care se folosesc aproximativ 7–8 MWt | [1], [2] |
| Utilizări | termoficare Călimănești (aproximativ 2.250 de apartamente echivalente), balneologie și ștranduri | [2], [3] |

Sursele nu concordă pe deplin, în special la adâncime și gradient. Diferențele țin probabil de forajele și perioadele la care se referă fiecare sursă. Pentru estimarea temperaturii am folosit un interval de **2,8–3,5 °C/100 m**. Valoarea de 2,8 rezultă din 92–95 °C măsurați la aproximativ 3 km, cu 10 °C la suprafață. Valoarea de 4,6–4,8 °C/100 m din [1] ar duce la peste 140 °C la 3 km, ceea ce nu se potrivește cu temperaturile măsurate, așa că am exclus-o.

**Fluxul termic** nu apare explicit în niciuna dintre sursele citite. Pentru o valoare regională se poate consulta harta fluxului termic al României din Demetrescu & Andreescu (1994) [6] sau Atlasul Geotermal al Europei [7]. Nu am verificat aceste valori la sursă în acest studiu.

## Contextul geologic

Monografia depresiunii Jiblea–Berislăvești [4] și descrierea masivului Cozia [5] arată următoarele:
- **Nordul** (masivul Cozia, Culmea Narățu) este format din roci metamorfice: gnaisul ocular de Cozia, gnais rubanat și micașisturi. În aceste roci nu există un rezervor poros. Pot exista cel mult fisuri locale, de aceea zona are favorabilitate foarte scăzută.
- **Depresiunea** Călimănești–Jiblea–Berislăvești a fost un bazin de sedimentare din Paleogen până în Pliocen. Conține depozite cretacice, paleogene (conglomerate eocene, marne și argile din Eocenul superior) și neogene, așezate monoclinal spre sud. Spre sud este limitată de **falia pericarpatică**.
- Sursele menționează **alunecări de teren active** la Berislăvești (pe dreapta Coiștei), Sălătrucel și Rădăcinești. Acest lucru contează la amplasarea oricărui foraj.
- Rezervorul de la Călimănești se află în Senonian, adică sub depozitele paleogene. Senonianul este pomenit în [4] numai ca „depozite cretacice”, iar adâncimea lui sub Berislăvești este **necunoscută**.

## Metodă

**Panoul A, potențial de adâncime:** `indice = exp(−d / 6 km) × f_domeniu × f_fracturare`
- `d` este distanța până la cel mai apropiat foraj de referință. Ea măsoară cât de sigură este extrapolarea unui rezervor dovedit, nu temperatura, care este probabil similară în toată zona.
- `f_domeniu` are valoarea 1,0 în depresiunea sedimentară, 0,6 pe rama nordică (sedimentar subțire peste fundament) și 0,3 în cristalinul Cozia.
- **Domeniile sunt schematice.** Ele au fost deduse din relief (altitudine netezită peste 700–900 m în nord), nu dintr-o hartă geologică. Limitele reale pot fi deplasate cu sute de metri sau chiar kilometri.
- `f_fracturare` = 0,85–1,15, crescător cu densitatea lineamentelor (normalizată la percentila 95).
- Pragurile claselor sunt 0,12 / 0,25 / 0,40.

**Panoul B, potențial de mică adâncime:** clasificare după panta și înălțimea relativă calculate din DEM. Clasele sunt: luncă/terasă (pantă sub 6° și sub 25 m deasupra minimului local), versant moderat și pantă peste 20°.

Toți parametrii sunt definiți la începutul scriptului [`scripturi/genereaza_harta.py`](scripturi/genereaza_harta.py) și pot fi modificați.

## Incertitudini și limitări (de citit înainte de orice decizie)

- **Pozițiile forajelor 1006, 1008 și 1009 sunt aproximative (±1–1,5 km).** Sursele dau doar descrieri („pe dreapta Oltului”, „la 1,2 km de oraș”), nu coordonate.
- **Nu s-a folosit nicio hartă geologică digitizată.** Harta geologică a României 1:200.000 și 1:50.000 (IGR), precum și profilele seismice și forajele de petrol din Depresiunea Getică (Petrom/ANRM), ar schimba esențial rezultatul.
- Indicele este **relativ**: arată unde este *mai probabil* să existe o resursă, nu *dacă* există. O clasă „moderată” nu înseamnă că un foraj va avea succes.
- Gradientul și temperatura sunt extrapolate pe baza a 3–4 foraje de pe Olt.
- Unele detalii despre izvoare și foraje (de exemplu forajele 1004 și 1007) apar numai în partea din [4] pe care nu am putut-o citi integral, așa că nu le-am folosit.
- Izvoarele de pe hartă sunt cele cartate în OpenStreetMap și pot fi incomplete. Niciunul nu se află în comună.
- Un foraj de aproximativ 3 km costă de ordinul milioanelor de euro și are risc geologic ridicat. Apa ar fi mineralizată și ar conține metan, la fel ca la Călimănești.

## Pași recomandați

1. Obținerea de la **ANRM / IGR** a datelor despre forajele 1004–1009 și despre eventualele foraje de petrol și gaze din zonă: coordonate, carotaj, temperaturi.
2. Digitizarea hărții geologice 1:50.000 pentru zonă și refacerea panoului A cu limite reale.
3. Studiu **geofizic** (magnetotelurică și/sau gravimetrie) între Sălătrucel și Berislăvești, pentru adâncimea fundamentului cristalin.
4. Pe termen scurt: **studii de fezabilitate pentru pompe de căldură** cu sonde verticale (cu test de răspuns termic, TRT) pentru clădirile publice din Berislăvești, Brădișor și Stoenești.

## Fișiere

| Fișier | Conținut |
|---|---|
| `harta/harta_potential_geotermal_berislavesti.png` | harta (2 panouri) |
| `harta/statistici.json` | suprafețe pe clase, valori pe sate, temperaturi estimate |
| `harta/indici_satelitari_berislavesti.png` | 3 compoziții color + 7 indici spectrali + anomalii de alterare |
| `harta/lineamente_berislavesti.png` | lineamente, densitate, diagramă rose |
| `harta/statistici_satelitare.json` | statistici pe comună pentru indici și lineamente |
| `date/lineamente.geojson` | segmentele de lineament (lungime, azimut) |
| `date/scene_sentinel2.json` | scenele Sentinel-2 folosite |
| `harta/landsat_termal_berislavesti.png` | LST iarnă/vară, reziduuri termale, frecvență și anomalii candidate |
| `harta/statistici_landsat.json`, `date/scene_landsat.json`, `date/anomalii_termale.geojson` | statistici, scene și anomalii termale |
| `scripturi/landsat_termal.py` | analiza termală Landsat (rulați după `indici_satelitari.py`) |
| `scripturi/indici_satelitari.py` | descarcă scenele Sentinel-2 și calculează indicii și lineamentele (rulați-l înaintea `genereaza_harta.py`) |
| `date/foraje_referinta.geojson` | forajele de referință (poziții aproximative) și parametrii lor |
| `date/limita_comuna_berislavesti.geojson` | limita comunei |
| `date/localitati.geojson`, `date/hidrografie.geojson`, `date/izvoare_osm.geojson` | date de context |
| `scripturi/genereaza_harta.py` | scriptul care reproduce harta; descarcă automat DEM-ul |

## Surse

1. Antics, M., Rosca, M. (≈2003). *Geothermal Development in Romania.* European Geothermal Conference, Szeged. https://pangea.stanford.edu/ERE/pdf/IGAstandard/EGC/szeged/I-4-03.pdf
2. Rosca, M., Antal, C., Bendea, C. (2010). *Geothermal Energy in Romania: Country Update 2005–2009.* Proceedings World Geothermal Congress 2010, Bali. https://worldgeothermal.org/pdf/IGAstandard/WGC/2010/0129.pdf
3. Lipan, L.C., Dimitriu, S. (2022). *Heat Pump to Increase the Efficiency of a Geothermal Heating System in the City of Călimănești – Case Study.* IntechOpen, DOI 10.5772/intechopen.107252. https://intechopen.com/online-first/83730
4. *Monografia geografică a depresiunii Jiblea–Berislăvești cu posibilități de valorificare a potențialului agro-turistic* (autor și an nespecificate; citează V.V. Dragoș, 1953). https://www.scrigroup.com/afaceri/turism/Monografia-geografica-a-depres12474.php
5. România-natura83, *Munții Cozia – descrierea masivului.* https://sites.google.com/site/romanianatura83/home/carpatii-meridionali/cozia/muntii-cozia-descrierea-masivului-si-a-traseelor-turistice
6. Demetrescu, C., Andreescu, M. (1994). *On the thermal regime of some tectonic units in a continental collision environment in Romania.* Tectonophysics 230. (recomandat pentru fluxul termic; nu a fost consultat direct)
7. Hurtig, E., Čermák, V., Haenel, R., Zui, V. (eds.) (1992). *Geothermal Atlas of Europe.* (recomandat; nu a fost consultat direct)
8. Copernicus DEM GLO-30, © DLR e.V. 2010–2014 și © Airbus Defence and Space GmbH 2014–2018, furnizat în cadrul programului Copernicus. https://copernicus-dem-30m.s3.amazonaws.com/
9. Overture Maps Foundation, release 2026-11-18.0 (divisions, base/water), date derivate din © OpenStreetMap contributors, ODbL. https://overturemaps.org
10. Copernicus Sentinel-2 L2A (ESA), prin AWS Open Data Registry (Element 84). https://registry.opendata.aws/sentinel-2-l2a-cogs/
11. Landsat 8 OLI/TIRS Collection 1 Level-1, USGS/NASA, prin Google Cloud Public Datasets. https://cloud.google.com/storage/docs/public-datasets/landsat
12. Sobrino, J.A., Jiménez-Muñoz, J.C., Paolini, L. (2004). *Land surface temperature retrieval from LANDSAT TM 5.* Remote Sensing of Environment 90, 434–440.
