# Potențialul geotermal al comunei Berislăvești (jud. Vâlcea)

**Studiu preliminar de birou, decembrie 2026.** Lucrarea se bazează numai pe date publice. Nu s-au făcut măsurători în teren și nu s-a consultat nicio hartă geologică la scară mare. Rezultatul este un **indice calitativ de favorabilitate**, nu o evaluare de resurse sau rezerve.

![Harta potențialului geotermal](harta/harta_potential_geotermal_berislavesti.png)

## Concluzii pe scurt

1. **Comuna nu are niciun foraj geotermal sau izvor termal cunoscut** în sursele consultate. Cea mai apropiată resursă dovedită este zăcământul **Cozia–Căciulata–Călimănești** de pe Valea Oltului (forajele 1006, 1008 și 1009). Acesta produce apă de **92–95 °C** din foraje de **peste 3.000 m**, în siltite fisurate de vârstă senoniană, la debite de **8,5–22 l/s** pe sondă. Apa conține metan dizolvat și are o mineralizare totală de **13–16 g/l**.
2. Teritoriul comunei se află la **4,9–13,2 km** est de aceste foraje, în aceeași unitate geologică: depresiunea Călimănești–Jiblea–Berislăvești, cu depozite cretacice, paleogene și neogene care se înclină spre sud. De aceea este **plauzibil**, dar **nedemonstrat**, ca rezervorul senonian să continue sub comună.
3. **Potențial de adâncime:** zona de vest și centru a comunei (Brădișor, Stoenești, Berislăvești, Dângești, Rădăcinești) are favorabilitate **moderată** pe aproximativ 20 km². Scăueni, Robaia și sud-estul comunei au favorabilitate **scăzută**, iar rama montană din nord are favorabilitate **foarte scăzută**. Pe baza gradientului observat la Călimănești, temperatura estimată la 3.000 m este de **aproximativ 90–115 °C**. Existența unei ape termale exploatabile depinde însă de prezența și permeabilitatea rezervorului, care pot fi stabilite numai prin geofizică și foraj.
4. **Potențial de mică adâncime (pompe de căldură):** este **disponibil practic peste tot** în comună. Pe aproximativ 50 km², adică pe versanții moderați și în vetrele satelor, se pot folosi sonde verticale. Pe lunca Coiștei / a Sălătrucelului (circa 1 km²) se pot folosi și sisteme deschise pe apa freatică. Aceasta este **opțiunea realistă pe termen scurt** pentru clădiri publice și locuințe.

## Rezultate pe sate (panoul A)

| Sat | Distanța față de foraje (km) | Indice | Clasă |
|---|---|---|---|
| Brădișor | 6,5 | 0,34 | Moderată |
| Stoenești | 6,9 | 0,32 | Moderată |
| Dângești | 7,0 | 0,31 | Moderată |
| Berislăvești | 7,5 | 0,29 | Moderată |
| Rădăcinești | 8,2 | 0,25 | Moderată (la limită) |
| Scăueni | 8,8 | 0,23 | Scăzută |
| Robaia | 11,0 | 0,16 | Scăzută |

Suprafețele pe clase în interiorul comunei (66,6 km² după limita din OSM) sunt: moderată 19,6 km², scăzută 26,9 km², foarte scăzută 20,1 km². Nicio zonă din comună nu atinge clasa „moderat–ridicată”. Valorile complete se găsesc în [`harta/statistici.json`](harta/statistici.json).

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

**Panoul A, potențial de adâncime:** `indice = exp(−d / 6 km) × f_domeniu`
- `d` este distanța până la cel mai apropiat foraj de referință. Ea măsoară cât de sigură este extrapolarea unui rezervor dovedit, nu temperatura, care este probabil similară în toată zona.
- `f_domeniu` are valoarea 1,0 în depresiunea sedimentară, 0,6 pe rama nordică (sedimentar subțire peste fundament) și 0,3 în cristalinul Cozia.
- **Domeniile sunt schematice.** Ele au fost deduse din relief (altitudine netezită peste 700–900 m în nord), nu dintr-o hartă geologică. Limitele reale pot fi deplasate cu sute de metri sau chiar kilometri.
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
