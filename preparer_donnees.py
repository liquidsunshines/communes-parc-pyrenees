import subprocess
from pathlib import Path

import geopandas as gpd

SOURCE = Path("902-1-tp-communes/donnees")
GPKG = Path("donnees/communes_parc.gpkg")
PMTILES = Path("donnees/communes_parc.pmtiles")

SEUIL_PART = 1.0
SEUIL_COEUR = 0.1

Path("donnees").mkdir(exist_ok=True)
for sortie in (GPKG, PMTILES):
    sortie.unlink(missing_ok=True)

communes = gpd.read_file(SOURCE / "communes_64_65.gpkg", layer="communes")
precis = gpd.read_file(SOURCE / "communes_64_65.gpkg", layer="communes_precis")
coeur = gpd.read_file(SOURCE / "pnp_coeur.geojson")
aire = gpd.read_file(SOURCE / "pnp_aire_adhesion.geojson")
print("Systèmes :", communes.crs, precis.crs, coeur.crs, aire.crs)

coeur = coeur.to_crs(2154)
aire = aire.to_crs(2154)

geom_coeur = coeur.union_all()
geom_aire = aire.union_all()
precis["surf_m2"] = precis.area
precis["coeur_m2"] = precis.intersection(geom_coeur).area
precis["aire_m2"] = precis.intersection(geom_aire).area
precis["part_parc"] = (precis["coeur_m2"] + precis["aire_m2"]) / precis["surf_m2"] * 100
precis["part_coeur"] = precis["coeur_m2"] / precis["surf_m2"] * 100

touchent = precis[precis["part_parc"] > 0]
retenues = touchent[touchent["part_parc"] >= SEUIL_PART]
ecartees = touchent[touchent["part_parc"] < SEUIL_PART]
print(f"Écartées : {len(ecartees)}, part maximale {ecartees['part_parc'].max():.4f} %")
print(f"Retenues : {len(retenues)}, part minimale {retenues['part_parc'].min():.1f} %")

champs = retenues[["code_insee", "part_parc", "part_coeur", "coeur_m2", "surf_m2"]].copy()
champs.loc[champs["part_coeur"] < SEUIL_COEUR, ["part_coeur", "coeur_m2"]] = 0
couche = communes.merge(champs, on="code_insee", how="inner")

ecart = (couche["surf_m2"] / 1e6 - couche["surface_km2"]).abs()
print(f"Écart maximal surface calculée / surface_km2 : {ecart.max():.3f} km²")

couche["coeur_km2"] = (couche["coeur_m2"] / 1e6).round(1)
couche["part_parc"] = couche["part_parc"].round(1).clip(upper=100)
couche["part_coeur"] = couche["part_coeur"].round(1)
couche["surface_km2"] = couche["surface_km2"].round(1)
couche["statut"] = couche["part_coeur"].gt(0).map({True: "cœur et aire d'adhésion", False: "aire d'adhésion"})
couche["departement"] = couche["code_insee"].str[:2].map({"64": "Pyrénées-Atlantiques", "65": "Hautes-Pyrénées"})
couche = couche[["code_insee", "nom", "departement", "population", "date_population",
                 "surface_km2", "part_parc", "part_coeur", "coeur_km2", "statut", "geometry"]]

points = couche.copy()
points["geometry"] = couche.representative_point()
print(f"Points dans leur commune : {points.within(couche.geometry).sum()} / {len(couche)}")
points = points.sort_values("population", ascending=False)

print(f"Communes avec du cœur : {(couche['part_coeur'] > 0).sum()}")
print("Par département :", couche["departement"].value_counts().to_dict())
print(f"Population totale : {couche['population'].sum()} habitants")
print(f"Cœur dans les communes : {champs['coeur_m2'].sum() / 1e6:.1f} km² "
      f"sur {coeur.area.sum() / 1e6:.1f} km²")

couche.to_file(GPKG, layer="communes")
points.to_file(GPKG, layer="points")
coeur.assign(geometry=coeur.simplify(5)).to_file(GPKG, layer="coeur")
aire.assign(geometry=aire.simplify(5)).to_file(GPKG, layer="aire")

subprocess.run([
    "ogr2ogr", "-f", "PMTiles",
    str(PMTILES), str(GPKG),
    "-dsco", "MINZOOM=6", "-dsco", "MAXZOOM=13",
    "-preserve_fid",
], check=True)
GPKG.unlink()

for zoom in range(6, 14):
    n = gpd.read_file(PMTILES, layer="communes", ZOOM_LEVEL=zoom)["code_insee"].nunique()
    print(f"Zoom {zoom} : {n} / {len(couche)} communes")
