# Fiches de travaux pratiques — GravityEngine

Toutes les grandeurs sont en unités SI. Charger un scénario depuis **C → Classroom Scenarios**. Mettre la simulation en pause avant de modifier un corps. Les valeurs calculées dépendent du pas de temps et du modèle numérique : les résultats ci-dessous sont des relations théoriques à vérifier, pas des mesures simulées garanties.

## 1. Chute libre et pesanteur
- **Objectif :** mesurer l'accélération d'une sonde près d'un astre.
- **Théorie :** \(g=GM/R^2\).
- **Question :** comment varie \(g\) si la distance au centre double ?
- **Protocole :** relever la vitesse de la sonde à intervalles réguliers et estimer \(\Delta v/\Delta t\).
- **Résultat attendu :** accélération dirigée vers l'astre, de norme proche de \(GM/R^2\) hors de la surface.
- **Vigilance :** éviter de placer la sonde dans l'astre; l'intégrateur et le pas peuvent modifier la mesure.

## 2. Problème à deux corps
- **Objectif :** observer le mouvement autour du barycentre.
- **Théorie :** \(\mu=m_1m_2/(m_1+m_2)\); le barycentre reste fixe si le système est isolé.
- **Question :** lequel des deux corps parcourt la plus grande orbite autour du barycentre ?
- **Protocole :** suivre les deux positions et calculer \((m_1r_1+m_2r_2)/(m_1+m_2)\).
- **Résultat attendu :** corps plus massif avec un déplacement barycentrique plus faible.
- **Vigilance :** inclure les vitesses initiales des deux corps.

## 3. Orbite circulaire et libération
- **Objectif :** comparer orbite circulaire et échappement.
- **Théorie :** \(v_c=\sqrt{GM/r}\), \(v_e=\sqrt{2GM/r}\).
- **Question :** que devient l'orbite lorsque la vitesse tangentielle dépasse \(v_e\) ?
- **Protocole :** dupliquer la sonde et lancer chaque essai à une vitesse tangentielle différente.
- **Résultat attendu :** trajectoire liée près de \(v_c\), trajectoire non liée au voisinage de \(v_e\).
- **Vigilance :** l'énergie spécifique détermine l'échappement; l'orientation de la vitesse compte.

## 4. Lois de Kepler
- **Objectif :** comparer période et demi-grand axe.
- **Théorie :** \(T^2/a^3=4\pi^2/[G(M+m)]\).
- **Question :** les mesures donnent-elles une pente identique pour les planètes du même astre ?
- **Protocole :** mesurer plusieurs périodes, relever \(a\), tracer \(T^2\) selon \(a^3\).
- **Résultat attendu :** pente commune pour des orbites autour du même astre.
- **Vigilance :** employer le demi-grand axe, pas la distance instantanée.

## 5. Équation vis-viva
- **Objectif :** comparer la vitesse orbitale à la position.
- **Théorie :** \(v^2=GM(2/r-1/a)\).
- **Question :** à quel point de l'orbite la sonde se déplace-t-elle le plus vite ?
- **Protocole :** relever \(r\), \(v\) et \(a\) à plusieurs points de l'orbite.
- **Résultat attendu :** vitesse maximale au périastre, minimale à l'apoastre.
- **Vigilance :** utiliser la vitesse relative au corps central.

## 6. Transfert de Hohmann
- **Objectif :** étudier un transfert entre orbites circulaires.
- **Théorie :** orbite de transfert elliptique, durée \(T_t/2=\pi\sqrt{a_t^3/\mu}\).
- **Question :** où faut-il placer les deux impulsions pour rendre l'ellipse tangente aux orbites ?
- **Protocole :** appliquer deux impulsions tangentielles et relever la trajectoire.
- **Résultat attendu :** ellipse tangente aux deux rayons orbitaux.
- **Vigilance :** la simulation ne calcule pas automatiquement les impulsions optimales.

## 7. Assistance gravitationnelle
- **Objectif :** observer la déviation d'une sonde par une planète mobile.
- **Théorie :** la vitesse relative à la planète change de direction; l'énergie peut changer dans le référentiel stellaire.
- **Question :** la vitesse héliocentrique de la sonde est-elle conservée après le survol ?
- **Protocole :** comparer les vitesses avant et après le survol.
- **Résultat attendu :** trajectoire déviée et échange d'énergie avec la planète.
- **Vigilance :** éviter une collision et comparer dans le même référentiel.

## 8. Points de Lagrange
- **Objectif :** examiner les équilibres du problème restreint.
- **Théorie :** \(L_4/L_5\) sont stables si le rapport de masse satisfait le critère de Routh.
- **Question :** une petite perturbation autour de \(L_4\) s'amplifie-t-elle ou reste-t-elle bornée ?
- **Protocole :** placer une masse test près de \(L_4\) ou \(L_5\) et perturber légèrement sa position.
- **Résultat attendu :** libration pour un système suffisamment hiérarchisé.
- **Vigilance :** un modèle inertiel gravitationnel seul ne montre pas directement la force centrifuge du référentiel tournant.

## 9. Sphère de Hill et limite de Roche
- **Objectif :** comparer les échelles d'influence d'un satellite.
- **Théorie :** \(r_H\simeq a(m/3M)^{1/3}\); limite fluide \(d\simeq2.44R_M(\rho_M/\rho_m)^{1/3}\).
- **Question :** comment le rayon de Hill varie-t-il lorsque la masse du satellite est divisée par huit ?
- **Protocole :** modifier la distance ou la densité et comparer à ces estimations.
- **Résultat attendu :** influence satellite plus faible lorsque le rapport de masses diminue.
- **Vigilance :** la simulation ne modélise pas les forces de marée internes ni la fragmentation.

## 10. Problème à trois corps
- **Objectif :** observer la sensibilité aux conditions initiales.
- **Théorie :** le problème général à trois corps n'a pas de solution fermée simple.
- **Question :** après combien de temps deux états initiaux légèrement différents deviennent-ils visiblement distincts ?
- **Protocole :** comparer deux simulations dont une position initiale diffère légèrement.
- **Résultat attendu :** divergence éventuelle des trajectoires après plusieurs interactions.
- **Vigilance :** ne pas confondre divergence physique et erreur numérique; réduire le pas.

## 11. Étoile binaire et exoplanète
- **Objectif :** observer le barycentre et le mouvement d'une planète.
- **Théorie :** les deux étoiles orbitent autour du barycentre; un transit dépend de l'alignement.
- **Question :** comment la masse du compagnon modifie-t-elle le mouvement de l'étoile ?
- **Protocole :** suivre les positions et rechercher un alignement planète-étoile-observateur.
- **Résultat attendu :** oscillation de l'étoile autour du barycentre.
- **Vigilance :** GravityEngine ne calcule pas de courbe de lumière photométrique.

## 12. Système solaire simplifié
- **Objectif :** comparer des orbites de planètes autour du Soleil.
- **Théorie :** \(T^2\propto a^3\).
- **Question :** quelle planète a la période orbitale la plus longue et pourquoi ?
- **Protocole :** laisser évoluer le système et comparer les périodes orbitales.
- **Résultat attendu :** orbite externe plus lente que l'orbite interne.
- **Vigilance :** le preset est simplifié et ne représente pas tous les corps.

## 13. Force de marée
- **Objectif :** comparer le champ en deux points voisins.
- **Théorie :** \(\Delta g\simeq2GMr/R^3\) pour une petite séparation radiale.
- **Question :** comment le gradient de champ évolue-t-il quand les sondes se rapprochent ?
- **Protocole :** relever l'accélération de sondes proches à différentes distances.
- **Résultat attendu :** gradient plus grand près de l'astre.
- **Vigilance :** soustraire les vecteurs d'accélération, pas seulement leurs normes.

## 14. Gravité répulsive
- **Objectif :** comparer attraction et répulsion comme expérience de pensée.
- **Théorie :** inverser le signe de l'accélération gravitationnelle.
- **Question :** que devient le mouvement relatif lorsque le signe de la gravité est inversé ?
- **Protocole :** comparer les mêmes conditions initiales avec gravité normale et inversée.
- **Résultat attendu :** éloignement des masses dans le mode répulsif.
- **Vigilance :** ce mode est un contre-exemple pédagogique, pas un modèle gravitationnel réel.

## Tableau récapitulatif des résultats attendus

| TP | Résultat à vérifier | Piège numérique principal |
|---|---|---|
| 1 | \(g\) varie comme \(1/R^2\) | Pas de temps et proximité de la surface |
| 2 | Barycentre fixe et rayon inversement lié à la masse | Oublier la vitesse du barycentre |
| 3 | Énergie spécifique négative pour une orbite liée | Confondre vitesse tangentielle et radiale |
| 4 | Pente \(T^2/a^3\) constante pour un même astre | Mesurer \(r\) au lieu de \(a\) |
| 5 | La vitesse augmente au périastre | Utiliser une vitesse non relative |
| 6 | Transfert elliptique tangent aux deux orbites | Impulsions et phase d'arrivée |
| 7 | Déviation et échange d'énergie dans le référentiel stellaire | Mélanger les référentiels |
| 8 | Libration locale autour d'un équilibre stable | Oublier le référentiel tournant |
| 9 | \(r_H\) augmente avec la masse du satellite | Oublier que la limite de Roche est une estimation |
| 10 | Deux états initiaux proches divergent à terme | Confondre chaos et erreur d'intégration |
| 11 | L'étoile se déplace autour du barycentre | Une courbe de lumière n'est pas simulée |
| 12 | Les planètes externes ont des périodes plus longues | Preset volontairement simplifié |
| 13 | Le gradient du champ croît près de l'astre | Comparer les vecteurs, pas seulement leurs normes |
| 14 | Les masses s'éloignent en gravité inversée | Modèle de démonstration non physique |
