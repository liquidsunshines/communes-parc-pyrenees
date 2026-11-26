# Le portrait des communes du Parc national des Pyrénées

TP de l'UE902-1 Webmapping. `index.html` est la carte, `donnees/communes_parc.pmtiles` le fichier
qu'elle lit, `preparer_donnees.py` le script qui produit ce fichier.

Les données du TP sont dans `902-1-tp-communes/` (contenu du zip fourni).

```
python3 preparer_donnees.py
python3 902-1-tp-communes/serveur.py 5000
```

## Choix

### Quelles communes

La carte montre les 69 communes qui ont au moins 1 % de leur territoire dans le Parc (cœur ou aire
d'adhésion) : 51 dans les Hautes-Pyrénées, 18 dans les Pyrénées-Atlantiques.

J'ai fait la sélection sur la couche `communes_precis` (tracé à pleine précision) et non sur
`communes` (tracé généralisé). Les limites du Parc suivent les vraies limites communales, alors que
le tracé généralisé montre des défauts.

Les surfaces sont calculées en Lambert-93, donc le cœur et l'aire sont reprojetés avant le croisement.

### Comment chaque donnée est représentée

| Donnée | Nature | Représentation | Pourquoi |
|---|---|---|---|
| Part du territoire en cœur | un taux (%) | aplat de couleur sur la commune, 4 classes, vert de plus en plus foncé | un taux se compare d'une commune à l'autre sans dépendre de sa taille |
| Nombre d'habitants | un effectif | cercle proportionnel, posé dans la commune | un aplat le ferait lire comme une densité et donnerait plus de poids aux grandes communes |
| Cœur, aire d'adhésion | limites | trait plein vert foncé, tireté vert | pour situer les aplats |

Pour la part de cœur, j'ai posé les classes à la main sur la distribution : 0 % (aire d'adhésion seule), moins de 20 % (5 communes), 20 à 40 % (4), 40 % et
plus (5).

Les cercles "Habitants (population municipale 2022)" s'ajustent avec le zoom pour toujours afficher une valeur juste.

Le point de chaque cercle vient de `representative_point()`, qui tombe toujours à l'intérieur du
polygone. Le centroïde, lui, peut sortir de sa commune.

Le fond est le Plan IGN. Les communes sont dessinées avec le tracé généralisé mais leurs chiffres viennent du tracé précis.

Sur téléphone, toucher une commune ouvre sa fiche : nom, département, statut, habitants et date,
surface, part dans le Parc, part en cœur. Sous 600 px de large, la légende passe en haut et s'ouvre
repliée, et les mentions de crédit restent en bas.

Le PMTiles est un seul fichier de 365 Kio, avec quatre couches (`communes`, `points`, `coeur`,
`aire`) du zoom 6 au zoom 13.

## Contrôles

`preparer_donnees.py` affiche ces chiffres quand on le relance.

- Systèmes : communes en EPSG:2154, cœur et aire en EPSG:4326, reprojetés en 2154.
- La surface recalculée de chaque commune ne s'écarte pas de plus de 0,005 km² du champ
  `surface_km2`.
- 14 communes ont du cœur. Elles en contiennent 457,3 km², sur un cœur de 458,1 km².
- Les 69 communes comptent 31 164 habitants (population municipale au 1er janvier 2022).
- Les 69 points tombent dans leur commune.
- Les 69 communes sont présentes dans le PMTiles à chaque zoom de 6 à 13.
- Dans le navigateur, la console n'affiche ni erreur ni avertissement, et la fiche s'ouvre au
  toucher en vue téléphone.

## Limites

Les habitants comptés sont ceux de toute la commune, y compris ceux qui vivent hors du Parc. Le plus
gros cercle, Bagnères-de-Bigorre (7 060 habitants), n'a que 31 % de son territoire dans le Parc.
Additionner les cercles ne donne donc pas le nombre d'habitants du Parc.

Le seuil de 1 % est choisi volontairement car il écarte des communes qui touchent le Parc par un simple trait de
limite.

Les sources n'ont pas la même date : limites communales de 2026, population de 2022, Parc validé
en 2024.

## Journal de bord

1. Écrire plusieurs couches dans un PMTiles avec GeoPandas seul donnait `CreateLayer() not supported
   by this dataset`. Je suis revenu à la méthode du TD S4 : un GeoPackage à plusieurs couches, puis
   `ogr2ogr`.
2. La sélection sur le tracé généralisé donnait des communes à 0,001 % dans le Parc. Je l'ai refaite
   sur le tracé précis, puis j'ai posé le seuil à 1 %.
3. Saint-Lary-Soulan sortait « en cœur » avec 0,000007 %, d'où le seuil de 0,1 % pour la part de
   cœur.
4. Le centroïde tombait hors de certaines communes, donc je suis passé à `representative_point()`.
5. Les cercles ne s'affichaient pas : `"zoom" expression may only be used as input to a top-level
   "step" or "interpolate" expression`. J'ai réécrit l'expression avec l'`interpolate`.
6. La ligne de l'aire d'adhésion provoquait `Max vertices per segment is 65535` dans la console. J'ai
   simplifié le cœur et l'aire à 5 m avant de créer le PMTiles.
