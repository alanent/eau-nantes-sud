# Les formules, et pourquoi celles-là

*Le modèle de Nantes Métropole, formule par formule. Retour au [README](../README.md).*

Cette partie donne les formules réellement codées, avec la raison de chaque choix et ce qui relève de la mesure, de la littérature ou d'une hypothèse. Les valeurs sont celles des scripts (`simulation/nantes/talwegs_fins.py`, `simulation/nantes/nm_talwegs.py`, `simulation/nantes/inondation.py`, `simulation/nantes/estuaire_1d.py`, `simulation/nantes/loire_modele.py`) et de l'application (`app/site/nantes.html`).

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

Le détail des paramètres, du calage et de la table de transfert est dans [docs/MODELE_INONDATION.md](MODELE_INONDATION.md).

