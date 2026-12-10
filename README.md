# L'eau à Nantes Métropole : chemins de la pluie, crues et affiches

**▶ Application en ligne : https://rezeau.web.app** (la crue se calcule dans votre navigateur, sans installation)

[![L'application sur toute Nantes Métropole : fond en couleurs naturelles, cours d'eau et axes de ruissellement en bleu](docs/img/app_metropole.jpg)](https://rezeau.web.app)

*L'application à l'ouverture : les 24 communes, la Loire, l'Erdre, la Sèvre et le lac de Grand-Lieu, avec les axes de ruissellement en bleu.*

Où va l'eau quand il pleut sur Nantes, Rezé, Vertou ou Carquefou ? Jusqu'où montent la Loire, la Sèvre Nantaise et l'Erdre si tout arrive en même temps, et que change une mer plus haute d'un mètre en 2100 ?

Ce dépôt rassemble le code d'une étude menée entièrement sur des **données ouvertes** (LiDAR HD de l'IGN, BD TOPO, Hub'Eau, Météo-France) : cartes du réseau d'écoulement, modèle d'inondation 2D, modèle de la Loire à Nantes, modèle 1D de l'estuaire, films, application web et affiches.

> **Tous les rendus en pleine définition** (affiches PDF 300 dpi, films MP4) sont dans ce dossier partagé :
> **https://drive.google.com/drive/folders/1D5PZKtNiZ_JbezI_DDx2r7nr4BJjUWSc?usp=sharing**

> **Avertissement.** Ce travail est une exploration personnelle, pas une étude réglementaire. Les scénarios sont illustratifs et ne remplacent ni les plans de prévention des risques d'inondation (PPRI), ni Vigicrues. Les limites sont détaillées plus bas.

## Le périmètre

Le travail a commencé sur Rezé, s'est étendu à Nantes Sud-Loire, et couvre depuis décembre 2026 **toute Nantes Métropole**.

| | Nantes Métropole (aujourd'hui) | Nantes Sud-Loire (première étude) |
|---|---|---|
| Emprise (Lambert-93) | X 328 000 à 371 200, Y 6 676 200 à 6 705 000 | de la Loire au lac de Grand-Lieu |
| Dimensions | 43,2 × 28,8 km, les 24 communes | 26 × 21 km (16 × 14 km pour le modèle 2D) |
| Chemins de la pluie | LiDAR moyenné à 4 m, 78 millions de cellules | LiDAR à 2 m, et 1 m pour un quartier |
| Calcul d'inondation | dans le navigateur : cases de 30 m (calcul précis) ou 60 m (calcul rapide) | en Python : cases de 20 m |
| Cours d'eau à niveau imposé ou injecté | Loire, Sèvre Nantaise, Erdre | Loire, Sèvre Nantaise |
| Ce qui existe à cette échelle | application, affiches claires (métropole, Loire, Sèvre, Erdre), dates réelles depuis 1975 | affiches à une encre, films des quatre scénarios, vérification Vigicrues, modèle 1D de l'estuaire |

Les films et le modèle Python décrits plus bas portent donc toujours sur Nantes Sud-Loire ; l'application et les affiches récentes portent sur la métropole entière.

**🎬 Vidéo des quatre scénarios, Nantes Sud-Loire (2 min 26) : [la regarder ou la télécharger](https://github.com/alanent/eau-nantes-sud/releases/download/films-v1/film_4_scenarios_nantes_sud.mp4)** — 40 jours de pluie, crue type 1910, mousson record, puis la même mousson avec la mer de 2100.

| Pour la métropole | Script |
|---|---|
| Télécharger relief, occupation du sol, bâtiments, cours d'eau, photo aérienne | `scripts/download_metropole.py` |
| Axes de ruissellement (LiDAR moyenné à 4 m, avec ou sans bâtiments) | `scripts/nm_talwegs.py` |
| Grille de simulation, fond de carte, couches de l'application | `scripts/nm_app.py`, `scripts/download_osm_drainage.py` |
| Historique quotidien 1975-2026 (Hub'Eau, Météo-France) | `scripts/download_historique.py`, `scripts/app_historique.py` |
| Modèle de la Loire à Nantes (débit et marée astronomique) | `scripts/loire_modele.py` |
| Affiches claires, à plat et en relief | `scripts/affiche_nm.py`, `scripts/vue_3d.py` |
| Enregistrement de l'historique dans Firestore (facultatif) | `scripts/firestore_historique.py`, `firestore.rules` |

## En images

### À l'échelle de Nantes Métropole

Fond : la photo aérienne de l'IGN projetée sur le papier, ombrée par le relief. Toute l'eau est du même bleu, du fleuve au simple axe de ruissellement : seule l'épaisseur du trait dit combien d'eau passe.

| Nantes Métropole, les chemins de l'eau | La métropole en relief (exagéré 14 fois), version papier crème |
|---|---|
| ![Affiche de Nantes Métropole à plat](docs/img/nm_metropole_2d.jpg) | ![Affiche de Nantes Métropole en relief](docs/img/nm_metropole_3d.jpg) |

| La Loire | La Sèvre Nantaise | L'Erdre |
|---|---|---|
| ![Affiche de la Loire](docs/img/nm_loire_2d.jpg) | ![Affiche de la Sèvre Nantaise](docs/img/nm_sevre_2d.jpg) | ![Affiche de l'Erdre](docs/img/nm_erdre_2d.jpg) |
| ![La Loire en relief](docs/img/nm_loire_3d.jpg) | ![La Sèvre Nantaise en relief](docs/img/nm_sevre_3d.jpg) | ![L'Erdre en relief](docs/img/nm_erdre_3d.jpg) |

### Nantes Sud-Loire, la première étude

![La circulation de l'eau, de la Loire au lac de Grand-Lieu, vue en relief](docs/img/circulation_3d.jpg)

[![L'application en vue 3D : un scénario extrême](docs/img/app_mousson_3d.jpg)](https://rezeau.web.app)

*L'application en vue 3D, sur un réglage volontairement extrême : mousson record, Loire poussée à 10 m et forte tempête.*

| La circulation de l'eau, Nantes Sud-Loire | Le quartier de la Blordière (Rezé) | La Blordière en relief |
|---|---|---|
| ![Affiche 2D Nantes Sud-Loire](docs/img/circulation_2d.jpg) | ![Affiche 2D de la Blordière](docs/img/blordiere_2d.jpg) | ![Affiche 3D de la Blordière](docs/img/blordiere_3d.jpg) |

| Tout le périmètre étudié, jusqu'à Grand-Lieu | Modèle d'inondation : crue type 1910 |
|---|---|
| ![Affiche grand périmètre](docs/img/circulation_grand.jpg) | ![Carte des hauteurs d'eau maximales, scénario s3](docs/img/inondation_s3.jpg) |

| Film « mousson record » : 5 405 mm en 40 jours | Estuaire : ce qu'une mer à +1 m donne à Nantes |
|---|---|
| ![Image de fin du film mousson](docs/img/film_mousson.jpg) | ![Modèle 1D de l'estuaire](docs/img/estuaire_mer_plus_1m.jpg) |

## La démarche

Le travail avance en cinq étages. Chacun s'appuie sur le précédent et peut être relancé seul.

### 1. Le relief et les chemins de la pluie
- **Donnée** : le modèle numérique de terrain LiDAR HD de l'IGN, du pas de 4 m (toute la métropole, 43 × 29 km) au pas de 1 m (un quartier).
- **Méthode** : direction d'écoulement D8 (`pysheds`) après comblement des cuvettes. Les cours d'eau de la BD TOPO sont creusés de 2 m dans le relief pour que l'eau les rejoigne. À l'échelle du quartier, les bâtiments sont des obstacles de 4 m.
- **Résultat** : pour chaque point, la surface de terrain dont la pluie passe par là. Un chemin est tracé dès 1 000 m² drainés à Nantes Sud-Loire (100 m² à l'échelle du quartier, 1 ha sur la métropole entière), et son trait s'épaissit avec cette surface.
- **Ruissellement réel** : la surface peut être pondérée par l'occupation du sol (CoSIA de l'IGN) : un toit compte pour 95 %, une route pour 90 %, une pelouse pour 15 %, un bois pour 10 %. Le trait dit alors combien d'eau passe vraiment, et les bassins très construits ressortent.
- **Contrôle** : les talwegs calculés sont confrontés aux cours d'eau nommés de la BD TOPO, de la BD TOPAGE et d'OpenStreetMap (58 cours d'eau nommés recoupés).

### 2. Le modèle d'inondation 2D
- **Méthode** : schéma inertiel local (Bates et al., 2010 ; de Almeida et al., 2012), écrit en `numba`, sur une grille de 20 m. Imperméabilisation et bâti viennent de l'occupation du sol CoSIA de l'IGN.
- **Conditions aux limites** : niveau de la Loire imposé (marée mesurée à Nantes par Hub'Eau, plus crue et surcote), débit de la Sèvre Nantaise injecté à l'amont, pluie sur tout le domaine avec infiltration et réseau pluvial forfaitaire.
- **À l'échelle de la métropole**, le même schéma tourne dans le navigateur (WebGL2) sur une grille de 1 440 × 960 cases de 30 m. L'Erdre s'ajoute à la Loire et à la Sèvre.
- **Sept scénarios** (modèle Python), du plus courant au plus extrême : grande marée et tempête, crue type 1910, quarante jours d'hiver extrême, mousson record (pluies de Cherrapunji et Mawsynram en juin 2022), et cette même mousson avec la mer de 2100.

### 3. Le modèle 1D de l'estuaire (mer +1 m)
- **Question** : quelle part d'une hausse de 1 m à Saint-Nazaire arrive à Nantes ?
- **Méthode** : équations de Saint-Venant 1D sans advection, de Saint-Nazaire à Ancenis, marée reconstituée par sept composantes harmoniques.
- **Calage** : sur les hauteurs mesurées à Nantes et à Mauves (Hub'Eau) et le débit à Montjean. Marnage de vives-eaux à Nantes : 5,36 m simulé pour 5,44 m mesuré.
- **Résultat** : à faible débit, la hausse arrive presque entière à Nantes (environ +0,9 m à pleine mer). En grosse crue, c'est le fleuve qui fixe le niveau, et il n'en reste qu'environ +0,5 m.

### 4. L'application
- **Deux entrées** : quatre scénarios réglables (hiver classique, hiver très pluvieux, crue de 1910, mousson record), ou une **date réelle depuis 1975**, rejouée à partir des mesures quotidiennes de pluie (Météo-France), de la Loire à Montjean et à Nantes, de la Sèvre et de l'Erdre (Hub'Eau). Treize épisodes marquants sont proposés d'un clic.
- **L'épisode entier** : une date réelle est simulée sur 5 à 12 jours, tant que la Loire, la Sèvre ou la pluie restent hautes.
- **Deux vitesses** : calcul rapide (cases de 60 m, par défaut) ou calcul précis (cases de 30 m, environ huit fois plus long).
- **La Loire est prévue par un modèle** (débit à Montjean et marée astronomique), **l'Erdre par un bilan** d'eau derrière l'écluse Saint-Félix. Les formules sont plus bas.
- **Sur la carte** : photo aérienne en couleurs naturelles, cours d'eau, axes de ruissellement, fossés et buses d'OpenStreetMap, occupation du sol, bâtiments ; recherche d'adresse (Géoplateforme de l'IGN) ; hauteur d'eau au clic ; vue 3D avec les mêmes couches ; sur téléphone, la carte d'abord.
- La méthode est expliquée dans l'application elle-même (`app/methode.html`).

### 5. Les rendus
- **Affiches** : `matplotlib`, 300 dpi. Première série à une seule encre (bleu outremer sur papier crème) ; série métropole sur photo aérienne éclaircie et ombrée par le relief, avec un trait bleu uni. Les versions en relief sont rendues par Blender sans interface.
- **Films** : 1920 × 1080, 24 images par seconde, montés par `ffmpeg`.

La méthode complète du modèle d'inondation (équations, paramètres, calage, table de transfert de la mer, limites) est dans **[docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md)**.

## Les formules, et pourquoi celles-là

Cette partie donne les formules réellement codées, avec la raison de chaque choix et ce qui relève de la mesure, de la littérature ou d'une hypothèse. Les valeurs sont celles des scripts (`scripts/talwegs_fins.py`, `scripts/nm_talwegs.py`, `scripts/inondation.py`, `scripts/estuaire_1d.py`, `scripts/loire_modele.py`) et de l'application (`app/index.html`).

### 1. Trajectoires de ruissellement

**Direction.** Chaque cellule du relief envoie son eau vers celui de ses 8 voisins qui offre la plus forte pente (méthode D8, O'Callaghan et Mark, 1984) :

```math
\mathrm{dir}(i) = \arg\max_{k \in V_8(i)} \frac{z_i - z_k}{d_{ik}}
```

avec $d_{ik}$ = le pas de la grille, ou ce pas × √2 en diagonale. Avant ce calcul, les cuvettes du relief sont comblées, sinon l'eau s'y arrêterait.

**Surface drainée.** On cumule ensuite, de l'amont vers l'aval, la surface dont la pluie passe par chaque cellule :

```math
A_i = a + \sum_{j \rightarrow i} A_j
```

où $a$ est la surface d'une cellule (4 m² au pas de 2 m, 16 m² au pas de 4 m). Un chemin est tracé là où $A_i$ dépasse un seuil : 1 ha sur la métropole (application), 30 ha sur l'affiche d'ensemble, 100 m² à l'échelle du quartier.

**Pourquoi D8.** C'est la méthode la plus simple qui donne des lignes d'écoulement nettes, et le LiDAR à 1 ou 2 m est assez fin pour que le relief guide réellement l'eau. Sa limite : l'eau ne se divise jamais, alors qu'elle s'étale sur un versant régulier.

**Deux corrections du relief.** Les cours d'eau de la BD TOPO sont creusés de 2 m, pour que l'eau les rejoigne malgré les ponts et les buses que le LiDAR voit comme des barrages. En option, les bâtiments sont relevés de 4 m, pour que l'eau les contourne.

### 2. Imperméabilité des sols

**Dans les chemins de la pluie.** En mode « ruissellement réel », chaque cellule ne compte plus pour sa surface, mais pour la part de pluie qu'elle laisse ruisseler :

```math
A^{\mathrm{eff}}_i = c_i \, a + \sum_{j \rightarrow i} A^{\mathrm{eff}}_j
```

| Occupation du sol (CoSIA, IGN) | Coefficient $c$ |
|---|---|
| Eau | 1,00 |
| Bâti | 0,95 |
| Routes, parkings | 0,90 |
| Sol nu | 0,30 |
| Cultures | 0,25 |
| Herbe, broussailles | 0,15 |
| Arbres | 0,10 |

Ce sont des coefficients de ruissellement forfaitaires, dans l'ordre de grandeur de ceux de la méthode rationnelle utilisée en assainissement pluvial. Ils ne sont pas calés sur des mesures locales : ils servent à comparer les bassins entre eux, pas à calculer un débit.

**Dans le modèle d'inondation.** Chaque cellule de 20 m porte sa part imperméable $I$ (bâti, routes et parkings de CoSIA). La pluie qui tombe sur la part perméable s'infiltre tant que le sol a de la place :

```math
f = (1 - I)\,\Big[f_{\min} + (f_{\max} - f_{\min}) \, \max\!\big(0,\; 1 - F / F_{\mathrm{cap}}\big)\Big]
```

- $f_{\max}$ = 12 mm/h sur sol sec, $f_{\min}$ = 1 mm/h une fois le sol plein ;
- $F$ = eau déjà infiltrée, $F_{\mathrm{cap}}$ = 60 mm de réserve ;
- la case « sols gorgés » de l'application fait partir de $F$ = 45 mm.

Sur la part imperméable, le réseau pluvial évacue un forfait, qui se coupe quand la Loire monte et noie les exutoires :

```math
d = 10\ \mathrm{mm/h} \times I \times \mathrm{clip}\!\left(1 - \frac{\eta_{\mathrm{Loire}} - 3{,}5}{2},\; 0,\; 1\right)
```

Il ne s'applique que sous 30 cm d'eau : au-delà, les avaloirs sont considérés comme saturés.

**Pourquoi ce choix.** C'est un réservoir à deux vitesses, proche d'une loi de Horton simplifiée. Il reproduit l'essentiel (un sol sec absorbe, un sol plein ruisselle, la ville ruisselle tout de suite) sans exiger de carte des sols ni de plan du réseau, que nous n'avons pas. Les valeurs de 12 mm/h, 1 mm/h, 60 mm et 10 mm/h sont des ordres de grandeur, pas des mesures.

### 3. Propagation de l'eau (modèle 2D)

Le débit par mètre de largeur $q$ entre deux cellules voisines suit le schéma « inertiel local » de Bates et al. (2010), celui de LISFLOOD-FP :

```math
q^{t+\Delta t} = \frac{q^{t} - g\, h_f\, \Delta t\, \dfrac{\eta_2 - \eta_1}{\Delta x}}{1 + g\, \Delta t\, n^2\, \dfrac{|q^{t}|}{h_f^{7/3}}}
```

- $\eta = z + h$ : altitude de la surface de l'eau ;
- $h_f = \max(\eta_1, \eta_2) - \max(z_1, z_2)$ : hauteur d'eau qui peut réellement passer d'une cellule à l'autre ;
- $n$ : rugosité de Manning, $n = 0{,}035 + 0{,}10 \times$ part bâtie (de la prairie à la ville dense) ;
- le débit est plafonné au régime critique, $|q| \le h_f \sqrt{g\, h_f}$.

La hauteur d'eau est ensuite mise à jour par le bilan de masse, avec la pluie $P$, l'infiltration $f$ et le réseau pluvial $d$ :

```math
h^{t+\Delta t} = h^{t} + \Delta t \left( \frac{q_{x}^{\mathrm{entrant}} - q_{x}^{\mathrm{sortant}} + q_{y}^{\mathrm{entrant}} - q_{y}^{\mathrm{sortant}}}{\Delta x} + P - f - d \right)
```

Le pas de temps respecte la condition de stabilité :

```math
\Delta t = 0{,}7 \, \frac{\Delta x}{\sqrt{g \, h_{\max}}}
```

**Pourquoi ce schéma.** Une crue de plaine est lente : le terme d'advection des équations de Saint-Venant y pèse peu, et l'enlever divise le coût de calcul. Le frottement traité de façon implicite (le dénominateur) garde le calcul stable même en eau très peu profonde. C'est ce qui permet de faire tourner le même modèle en Python sur 40 jours et dans un navigateur sur 5 à 12 jours.

**Calcul rapide, calcul précis (application).** Le calcul précis utilise la grille de 30 m. Le calcul rapide regroupe les cases par quatre (60 m) : le sol d'une grande case est la moyenne des quatre, et elle reste « en eau » si l'une des quatre l'était. Les grandes zones inondées sont justes ; les rues étroites, les fossés et les petites digues sont lissés.

### 4. Marée, tempête et crue de la Loire

Le lit de la Loire n'est pas calculé : son niveau est imposé, comme la somme de quatre termes.

```math
\eta_{\mathrm{Loire}}(t) = C(t) + a(t)\,\big[M(t) - \overline{M}\big] + S \cdot B(t;\,72,\,18,\,18) + \Delta_{\mathrm{mer}}(t)
```

- **Marée $M(t)$** : c'est la marée **mesurée** à Nantes, au pont Anne de Bretagne (Hub'Eau), centrée sur sa moyenne. Elle n'est pas modélisée, donc elle contient déjà la déformation réelle de l'onde dans l'estuaire.
- **Crue $C(t)$** : un niveau de base $C_0$ qui monte jusqu'à un pic $C_{\mathrm{pic}}$ puis redescend :

```math
C(t) = C_0 + (C_{\mathrm{pic}} - C_0)\, B(t;\,72,\,48,\,60)
```

- **Amortissement $a(t)$** : une Loire en crue écrase la marée. Le facteur baisse jusqu'à 40 % de sa valeur quand la crue passe de 2 à 6 m NGF :

```math
a(t) = a_0 \left[ 1 - 0{,}6 \; \mathrm{clip}\!\left( \frac{C(t) - 2}{4},\; 0,\; 1 \right) \right]
```

- **Tempête $S$** : la surcote, une bosse de 36 heures centrée sur le troisième jour.
- **$B(t; t_0, m, d)$** est une bosse lisse en cosinus, qui vaut 1 à l'instant $t_0$, monte en $m$ heures et redescend en $d$ heures :

```math
B(t; t_0, m, d) = \tfrac{1}{2}\left[1 - \cos\!\big(\pi\, u\big)\right], \qquad u = \mathrm{clip}\!\left(\frac{t - (t_0 - m)}{m},\,0,\,1\right) \ \text{avant } t_0, \quad u = \mathrm{clip}\!\left(1 - \frac{t - t_0}{d},\,0,\,1\right) \ \text{après}
```

Le niveau est imposé avec une pente le long du fleuve, de 0,015 m/km en temps normal à 0,05 m/km en forte crue.

**La Sèvre Nantaise** entre par l'amont avec un débit en bosse, du débit de base $Q_b$ au débit de pointe :

```math
Q(t) = Q_b + (Q_{\mathrm{pic}} - Q_b)\, B(t;\,70,\,40,\,50)
```

**La pluie** d'une journée est répartie sur un fond continu et deux averses, vers 7 h et 17 h, en conservant le cumul du jour :

```math
p(h) \;\propto\; 0{,}55 + 0{,}9\, e^{-\left(\frac{h-7}{2{,}5}\right)^2} + 1{,}3\, e^{-\left(\frac{h-17}{2}\right)^2}
```

**Pourquoi ce choix.** Additionner crue, marée et surcote est une simplification : dans la réalité ces trois ondes interagissent. Nous la corrigeons par le seul effet que nous savons important, l'amortissement de la marée par la crue. Le coefficient 0,6 et les durées des bosses sont des hypothèses de scénario, pas des valeurs calées.

### 5. La Loire à Nantes, prévue par le débit et la marée (application)

La formule du paragraphe 4 sert aux scénarios du modèle Python. Dans l'application, le niveau de la Loire à Nantes est **calculé heure par heure** :

```math
\eta_{\mathrm{Loire}}(t) = Z_m(Q) + K(Q)\, M_{\mathrm{astro}}(t) + r(t) + S \cdot B(t) + \Delta_{\mathrm{mer}}(t)
```

- **$Q$** : le débit de la Loire à Montjean, valeur du jour, en milliers de m³/s.
- **Niveau moyen** : il monte avec le débit.

```math
Z_m(Q) = 0{,}602 + 0{,}105\,Q + 0{,}0147\,Q^2 + 0{,}518\,\sqrt{Q}
```

- **Part de la marée qui subsiste** : entière en Loire basse, de plus en plus écrasée quand le fleuve grossit.

```math
K(Q) = \frac{1}{1 + (Q/30)^{0{,}529}}
```

- **Marée astronomique $M_{\mathrm{astro}}(t)$** : la somme de neuf ondes (M2 1,98 m, S2 0,64 m, N2 0,39 m, K2, K1, O1, M4 0,39 m, MS4, MN4), calculable pour n'importe quelle date à partir de la position de la Lune et du Soleil, avec la correction du cycle de 18,6 ans :

```math
M_{\mathrm{astro}}(t) = \sum_{k=1}^{9} f_k(t)\, a_k \cos\!\big(V_k(t) + u_k(t) - g_k\big)
```

- **Résidu $r(t)$** : les jours où le niveau a été mesuré à Nantes (depuis 1999), l'écart du jour entre la mesure et le modèle est ajouté, pour que la courbe passe par la mesure. Avant 1999, le modèle est seul.
- **$S \cdot B$** et **$\Delta_{\mathrm{mer}}$** : la surcote de tempête et la mer plus haute, comme aux paragraphes 4 et 6.

**Calage.** Amplitudes et phases des ondes : sur 4 397 hauteurs mesurées toutes les 10 minutes au pont Anne de Bretagne (un mois de Loire basse, 515 m³/s en médiane). K2 ne se sépare pas de S2 en un mois : elle en est déduite (rapport 0,27). $Z_m$ et $K$ : sur la plus haute eau de 7 342 jours mesurés à Nantes depuis 1999.

**Ce que ça vaut.** L'écart type entre modèle et mesure est de **0,25 m**, contre 0,56 m pour une formule qui n'utilise que le débit. Les plus gros écarts sont des tempêtes : le 26 février 2010, le modèle est 1,07 m trop bas, parce qu'il ignore le vent et la pression. C'est le rôle du curseur « tempête » et du résidu mesuré.

**L'Erdre** n'a pas de station de hauteur à Nantes sur Hub'Eau. Son niveau est donc calculé par un bilan d'eau du plan d'eau, retenu par l'écluse Saint-Félix :

```math
\frac{dE}{dt} = \frac{Q_{\mathrm{entrant}} - Q_{\mathrm{sortant}}}{A(E)}, \qquad Q_{\mathrm{entrant}} = 2{,}1 \times Q_{\mathrm{Nort}}
```

- $Q_{\mathrm{Nort}}$ : le débit mesuré à Nort-sur-Erdre ; le facteur 2,1 rapporte ce bassin à celui de l'Erdre à Nantes. Dans les scénarios, faute de mesure, on prend 12 % du débit de la Sèvre.
- $A(E)$ : la surface du plan d'eau, 1,5 fois la surface cartographiée (5,0 km²), qui s'élargit quand le niveau monte.
- $Q_{\mathrm{sortant}}$ : l'écluse ne laisse sortir l'eau que si la Loire est plus basse que l'Erdre, au plus $150\sqrt{E - \eta_{\mathrm{Loire}}}$ m³/s, et de quoi ramener le niveau à sa cote normale (4,48 m NGF) en six heures.
- Si la Loire dépasse 6 m NGF, elle passe par-dessus l'ouvrage et impose son niveau.

Sur les treize épisodes réels proposés, l'Erdre monte de 0 à 9 cm. Ce bilan n'est **pas calé** : c'est un ordre de grandeur.

**La durée d'un épisode réel.** La simulation couvre au moins cinq jours autour de la date choisie. Elle s'allonge, jusqu'à quatre jours avant et trois jours après (douze jours au plus), tant que l'une de ces conditions tient : Loire au-dessus de 70 % de son pic (si ce pic dépasse 2 000 m³/s), Sèvre au-dessus de 30 % de son pic (s'il dépasse 80 m³/s), ou pluie d'au moins 15 mm dans la journée.

### 6. Une mer plus haute

Ajouter 1 m partout serait faux : en crue, c'est le fleuve qui fixe le niveau à Nantes. Un modèle 1D de l'estuaire, de Saint-Nazaire à Ancenis, calcule donc la part de la hausse qui arrive à Nantes. Il résout les équations de Saint-Venant sans advection :

```math
\frac{\partial A}{\partial t} + \frac{\partial Q}{\partial x} = 0, \qquad \frac{\partial Q}{\partial t} + g\,A\,\frac{\partial \eta}{\partial x} + g\, n^2\, \frac{Q\,|Q|}{A\, R^{4/3}} = 0
```

avec $A$ la section mouillée, $Q$ le débit et $R$ le rayon hydraulique (pris égal à la profondeur, le lit étant large). La marée à Saint-Nazaire est reconstituée par sept ondes (M2, S2, N2, K2, K1, O1, M4). Le modèle est calé sur les hauteurs mesurées à Nantes et à Mauves (marnage de vives-eaux à Nantes : 5,36 m simulé pour 5,44 m mesuré).

On n'en garde que la **différence** entre mer actuelle et mer +1 m, rangée dans une table selon le niveau de crue. Le modèle 2D la lit ainsi :

```math
\Delta_{\mathrm{mer}}(t) = \Delta \times \Big[ r_{\mathrm{moy}}(C) + \big(r_{\mathrm{PM/BM}}(C) - r_{\mathrm{moy}}(C)\big)\, \varphi(t) \Big]
```

- $\Delta$ : la hausse choisie à Saint-Nazaire ;
- $r_{\mathrm{moy}}$, $r_{\mathrm{PM}}$, $r_{\mathrm{BM}}$ : parts de la hausse qui arrivent à Nantes en moyenne, à pleine mer et à basse mer, pour une crue de niveau $C$ ;
- $\varphi(t)$ : position dans le cycle de marée, de 0 (mi-marée) à 1 (pleine mer ou basse mer).

Exemple : pour 1 m à Saint-Nazaire, il arrive environ 0,9 m à Nantes par faible débit, et 0,5 m en moyenne quand la Loire roule 4 500 m³/s. La table est calculée pour +1 m ; les autres valeurs du curseur sont proportionnelles, ce qui devient une extrapolation au-delà de 1 m.

### 7. Ce qui est mesuré, repris ou supposé

| Élément | Statut |
|---|---|
| Relief (LiDAR HD), bâti, cours d'eau, occupation du sol | **Mesuré** (IGN) |
| Marée à Nantes | **Mesurée** (Hub'Eau) dans le modèle Python ; **reconstituée** par neuf ondes dans l'application |
| Niveau de la Loire à Nantes selon le débit | **Calé** sur 7 342 jours mesurés depuis 1999, écart type 0,25 m |
| Pluie, débits de la Loire, de la Sèvre et de l'Erdre depuis 1975 | **Mesurés** (Météo-France, Hub'Eau), valeurs quotidiennes |
| Niveau de l'Erdre à Nantes | **Bilan non calé** (pas de station de hauteur) |
| Répartition de la pluie dans la journée | **Hypothèse** : seul le cumul du jour est mesuré |
| Schéma inertiel local, D8, Manning | **Littérature** (Bates et al. 2010 ; de Almeida et al. 2012 ; O'Callaghan et Mark 1984) |
| Part de la hausse de la mer qui arrive à Nantes | **Calculée** par le modèle 1D, calé sur Nantes et Mauves |
| Emprise inondée sur la Sèvre | **Vérifiée** : 88 à 90 % de recouvrement avec les zones inondées potentielles de Vigicrues, à hauteur égale à Vertou |
| Coefficients de ruissellement, infiltration, réseau pluvial | **Ordres de grandeur**, non calés |
| Amortissement de la marée par la crue, forme des hydrogrammes | **Hypothèses** de scénario |
| Pic de la Loire dans les scénarios de mousson | **Hypothèse** : seule une partie du bassin reçoit ces pluies |

Le détail des paramètres, du calage et de la table de transfert est dans [docs/MODELE_INONDATION.md](docs/MODELE_INONDATION.md).

## Zoom sur la modélisation 3D avec Blender

Blender sert ici de moteur de rendu piloté entièrement en Python : aucune scène n'est modelée à la main. Chaque vue en relief se relance par une seule commande, sans interface (`Blender -b --factory-startup -P script.py`), ce qui la rend reproductible et laisse intacte toute session Blender ouverte.

![La Blordière en relief](docs/img/blordiere_3d.jpg)

### Trois temps

1. **La texture.** La carte 2D est exportée seule (sans cadre ni légende) par `matplotlib`, à 450 ou 600 dpi, avec `TEXTURE=1`. L'ombrage peint de la version à plat est retiré : en 3D, c'est le vrai relief qui fait les ombres.
2. **Le maillage et le rendu.** Le script Blender construit le terrain, y drape la texture, pose lumière et caméra, puis rend l'image à 300 dpi.
3. **L'habillage.** Un dernier script `matplotlib` ajoute le titre, l'encart et les noms de lieux par-dessus le rendu.

### Le terrain

- **Une grille régulière issue du LiDAR.** Sommets, faces et coordonnées de texture sont calculés avec `numpy`, puis versés d'un bloc dans Blender (`foreach_set`). C'est ce qui permet de monter à 7,1 millions de sommets pour la Blordière (pas de 1 m) en quelques secondes.
- **Un relief exagéré, et dit.** Les hauteurs sont multipliées par 9 sur le grand périmètre (26 × 21 km, pas de 10 m) et par 3 à l'échelle du quartier. Sans cela, 50 m de dénivelé sur 20 km restent invisibles. Le facteur est écrit sur chaque affiche.
- **Des plans d'eau aplanis.** Le LiDAR est bruité sur l'eau : chaque plan d'eau de la BD TOPO est ramené à sa hauteur médiane, pour que la Loire et le lac de Grand-Lieu soient lisses.
- **Des bâtiments en volume** (affiche de la Blordière). La hauteur de chaque bâtiment de la BD TOPO est ajoutée au sol, multipliée par 1,8. Les bâtiments portent ainsi une ombre.
- **Un bloc de papier.** Sur les vues non plein cadre, le terrain a une tranche bleue et repose sur une feuille crème.

### La lumière et la couleur

- **Un soleil du nord-ouest**, à environ 32° au-dessus de l'horizon. C'est la convention des cartes en relief : éclairé d'en haut à gauche, l'œil lit bien les creux et les bosses.
- **Un matériau « papier »** : diffus plus une part d'émission. Le soleil module la carte sans la délaver ni la noircir.
- **Des couleurs fidèles à l'affiche 2D.** Le rendu utilise la transformation de vue « Standard » de Blender, sans courbe de type film, pour que le crème et le bleu outremer restent ceux de la version à plat.
- **Moteur EEVEE**, 64 échantillons, sortie de 8 268 × 5 906 pixels (70 × 50 cm à 300 dpi).

### La caméra et les noms

- **Vue depuis le sud**, focale de 70 mm, entre 47° et 60° au-dessus de l'horizon selon l'affiche. Trois variables règlent le cadrage sans toucher au code : `CAM_E` (angle), `CAM_R` (recul), `CAM_T` (visée).
- **Les noms de cours d'eau sont drapés** sur le relief, dans la texture, grossis de 55 % pour rester lisibles en perspective.
- **Les noms de lieux du quartier sont posés à plat.** Sur les toits, un texte drapé se déforme. Blender calcule donc la position à l'image de chaque nom (`world_to_camera_view`), et l'habillage l'écrit ensuite par-dessus le rendu.

### Les scripts

| Script | Rôle |
|---|---|
| `scripts/vue_3d_circulation.py` | « La circulation de l'eau » en relief, grand périmètre (option `plein` pour le plein cadre) |
| `scripts/affiche_circulation_3d.py` | habillage de cette vue |
| `scripts/vue_3d_blordiere.py` | la Blordière en relief, avec bâtiments en volume |
| `scripts/affiche_blordiere_3d.py` | habillage, noms de lieux à plat ; `FEUILLE=A3` : la même affiche en 29,7 × 42 cm (`out/affiche_blordiere_eau_3d_A3.*`), textes et encart grossis d'un quart |
| `scripts/vue_3d.py`, `scripts/affiche_3d.py` | première série « Les chemins de l'eau » (fond photo aérienne, quatre cadrages) |
| `scripts/vue_3d.py` (zones `nm_*`), `scripts/affiche_nm.py` | série métropole : relief nettoyé des ponts, exagéré 14 fois (métropole) ou 8 fois (Loire, Sèvre, Erdre) |
| `scripts/water_meshes.py` | maillages des surfaces d'eau de la première démo (crue et pluie animées dans une scène Blender, non publiée) |

## Ce que ce travail ne dit pas

- **Le réseau pluvial n'est pas modélisé.** Caniveaux, avaloirs et tuyaux sont absents des chemins de la pluie, et représentés par une perte forfaitaire dans le modèle 2D.
- **Les digues, buses et ouvrages ne sont pas détaillés.** À 20 m, et plus encore à 30 ou 60 m dans l'application, une digue étroite peut disparaître de la grille.
- **Les scénarios extrêmes sont des hypothèses, pas des prévisions.** La mousson record transpose à Nantes des pluies mesurées en Inde ; le pic de Loire associé suppose qu'une partie seulement du bassin est touchée.
- **Le modèle 1D de l'estuaire a une géométrie schématique.** Il donne des ordres de grandeur.
- **Les surcotes de tempête ne sont pas prévues.** Le modèle de la Loire ne connaît que le débit et la marée astronomique ; vent et pression n'entrent que par le résidu mesuré ou le curseur « tempête ».
- **La pluie d'une date réelle est celle d'un seul poste**, appliquée à toute la métropole, avec une répartition horaire supposée.
- **L'Erdre est un ordre de grandeur**, et à 30 ou 60 m les petits affluents de la métropole sont lissés.
- **Le modèle 2D n'est pas calé sur une crue observée.** Rugosité et infiltration viennent de la littérature ; seule la cote de la Sèvre à Vertou est vérifiée, en régime permanent.

## Sources des données

| Donnée | Source | Licence |
|---|---|---|
| Relief (MNT, MNS LiDAR HD), photo aérienne, BD TOPO, CoSIA | IGN, Géoplateforme (WMS et WFS, sans clé) | Licence Ouverte Etalab 2.0 |
| Hauteurs et débits (Loire à Nantes, Mauves et Montjean, Sèvre Nantaise, Erdre à Nort-sur-Erdre) | Hub'Eau, Vigicrues | Licence Ouverte Etalab 2.0 |
| Pluie quotidienne depuis 1975 | Météo-France, données climatologiques de base | Licence Ouverte Etalab 2.0 |
| Recherche d'adresse dans l'application | IGN, service de géocodage de la Géoplateforme | Licence Ouverte Etalab 2.0 |
| Fossés, drains, buses, canalisations, bassins, stations d'épuration | OpenStreetMap (`scripts/download_osm_drainage.py`) | ODbL, © les contributeurs d'OpenStreetMap |
| Occupation du sol OCS 2022 | Nantes Métropole | Licence Ouverte |
| Bassins versants | BD TOPAGE (Sandre) | Licence Ouverte |
| Noms de cours d'eau complémentaires | © les contributeurs d'OpenStreetMap | ODbL |
| Limites et centres des communes | geo.api.gouv.fr | Licence Ouverte |

Les données ne sont pas dans le dépôt (plusieurs gigaoctets) : les scripts `scripts/download*.py` les retéléchargent.

## Licence

Tout le monde a le droit de reproduire, modifier et réutiliser ce travail, y compris à des fins commerciales.
- **Code** : licence MIT (fichier [LICENSE](LICENSE)).
- **Textes, affiches, images et films** : Creative Commons Attribution 4.0 (CC BY 4.0). Il suffit de citer la source.
- **Données d'origine** : elles restent sous la licence de leur producteur (tableau ci-dessus). Les rendus doivent mentionner l'IGN et, le cas échéant, les contributeurs d'OpenStreetMap.

## Refaire les calculs

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/download_ext.py                 # relief, BD TOPO, photo aérienne sur 16 × 14 km
SEUIL_HA=0.1 .venv/bin/python scripts/talwegs_fins.py app  # chemins de la pluie au pas de 2 m
.venv/bin/python scripts/affiche_circulation.py 110      # affiche d'essai dans out/
```

Pour la métropole entière (compter plusieurs gigaoctets de téléchargement) :

```bash
.venv/bin/python scripts/download_metropole.py           # relief, CoSIA, BD TOPO, photo aérienne sur 43 × 29 km
.venv/bin/python scripts/nm_talwegs.py                   # axes de ruissellement au pas de 4 m
.venv/bin/python scripts/download_historique.py          # pluie, Loire, Sèvre, Erdre depuis 1975
.venv/bin/python scripts/app_historique.py               # app/historique.json
.venv/bin/python scripts/loire_modele.py                 # app/loire.json et bilan du calage
.venv/bin/python scripts/nm_app.py                       # grille, fond et couches de l'application
python3 -m http.server 8765 -d app                       # l'application sur http://localhost:8765
python3 scripts/serveur_local.py                         # la même sur http://localhost:8766, qui peut écrire ses fichiers calculés :
#   http://localhost:8766/?ecrire-repos      app/repos_*.bin : les rivières déjà en eau au départ
#   http://localhost:8766/?ecrire-resultats  app/resultats/*.bin : les scénarios connus calculés d'avance
#   (chacun une fois en calcul précis, une fois en calcul rapide ; à refaire quand le modèle change, avec MODELE augmenté)
FOND=mixte TRAIT=uni .venv/bin/python scripts/affiche_nm.py sevre   # une affiche (nm, loire, sevre, erdre)
```

Options des affiches : `FOND=papier` (crème), `ortho` (photo aérienne) ou `mixte` (photo projetée sur le papier) ; `TRAIT=uni` pour un seul bleu. La version en relief passe par `TEXTURE=1`, puis `scripts/vue_3d.py` dans Blender, puis `scripts/affiche_nm.py <zone> 3d`.

Blender (4.x) n'est nécessaire que pour les vues en relief ; `ffmpeg` pour les films. Les commandes de chaque étape sont dans **[docs/JOURNAL.md](docs/JOURNAL.md)** et dans la documentation du modèle.

## Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `scripts/` | téléchargement, calculs hydrologiques, modèles 1D et 2D, affiches, films |
| `docs/` | méthode du modèle d'inondation, journal des versions, illustrations |
| `app/` | application web : un seul fichier `index.html` (WebGL2), ses données, et `methode.html` |
| `data/`, `out/` | données et rendus, non versionnés (voir le lien Drive pour les rendus) |

---

# Annexe : la première démo (v0)

## v0 – Démo hydrologie Rezé (44143)

Emprise : Rezé + tampon ≈ 500 m, 7 × 7 km, Lambert-93 (X 351600–358600, Y 6681300–6688300).
Dans Blender, l'origine est au centre de l'emprise et l'exagération verticale est de ×2 (relief seulement : hauteurs du bâti réelles).

## Données (toutes en open data, sans clé d'API)
| Couche | Source | Résolution / volume |
|---|---|---|
| MNT | IGN LiDAR HD MNT (WMS-R Géoplateforme, float32) | 2 m, 3500² px, −7 à 49 m NGF |
| Ortho | IGN BD ORTHO (WMS-R) | 1 m, 7000² px |
| Bâti | BD TOPO V3 `batiment` (WFS) | 57 134 bâtiments avec hauteur |
| Hydro | BD TOPO V3 `troncon_hydrographique`, `surface_hydrographique` | 286 tronçons, 226 surfaces |
| Limite communale | geo.api.gouv.fr | |
| Hauteurs Loire | Hub'Eau, station M800001010 (Nantes, pont Anne de Bretagne) | 30 derniers jours : 1,0 à 6,9 m |

## Modèles (paramètres illustratifs, NON calibrés)
1. **Crue Loire/Sèvre, remplissage connecté** (`hydro.py`) : niveau d'eau imposé de 4, 5, 6 et 7 m NGF, propagé depuis le lit mineur sur le MNT 2 m.
   Surfaces inondées : 2,65 / 2,89 / 3,75 / 6,37 km². Les digues et la dynamique ne sont pas prises en compte : on trace l'enveloppe topographique, pas une crue réelle.
2. **Ruissellement pluvial 2D** (`pluie.py`, solveur `hydro.rain_sim`) : schéma *local inertial* (Bates 2010), maille 5 m, Manning n = 0,035.
   Pluie de projet triangulaire de 50 mm en 1 h (pic à 20 min), 75 min simulées.
   Pertes : 20 mm/h sur les surfaces végétalisées (indice de verdure de l'ortho), 8 mm/h ailleurs (infiltration + réseau d'assainissement).
   Le bâti fait obstacle. Les exutoires sont la Loire, la Sèvre, les zones sous 2,5 m NGF qui leur sont connectées, et les bords du domaine.
   Résultat : 4,96 km² avec plus de 10 cm d'eau, dont 1,46 km² avec plus de 30 cm.

## Fichiers
- `scripts/download.py` : téléchargement · `scripts/hydro.py` : rastérisation, remplissage, solveur · `scripts/pluie.py` : lancement de la pluie
- `scripts/water_meshes.py` : passage des rasters d'eau en maillages · `scripts/cartes.py` : cartes 2D
- `reze_hydro.blend` (non publié, 264 Mo) : scène Blender (scène « Reze_Hydro », caméras Cam_Reze, Cam_Confluence, Cam_Ville ; animation de la pluie sur les images 1 à 144)
- `out/` : rendus et cartes (non publiés ici, voir le lien Drive en tête de page)

## Pour aller plus loin
- Remplacer le proxy de perméabilité par l'OCS 2022 de Nantes Métropole, et faire de même pour la rugosité.
- Lancer les crues avec HEC-RAS 2D ou TELEMAC : débits Hub'Eau à l'amont, marée SHOM à l'aval, digues extraites de la BD TOPO.
- Calibrer sur les PPRi Loire aval et Sèvre nantaise (Géorisques).
- Prendre les pluies de projet dans les séries de Nantes-Bouguenais (Météo-France).
