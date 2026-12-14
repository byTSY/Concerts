# Journal des versions

Numérotation `MAJEUR.MINEUR.CORRECTIF` :
- MINEUR : une étape ou une fonctionnalité nouvelle (ex. 1.2.0) ;
- CORRECTIF : correction sans fonctionnalité nouvelle (ex. 1.1.1) ;
- MAJEUR : changement qui rompt l'existant (format des données, retour impossible sans intervention).

À chaque version : `VERSION`, la mention dans `site/index.html` (pied de page) et une entrée ici,
puis une étiquette git `vX.Y.Z` sur le commit publié.

Revenir à une version antérieure :
1. site : Cloudflare Pages, Deployments, « Rollback to this deployment » sur le déploiement voulu ;
2. code : `git revert` des commits concernés (ou nouvelle branche depuis l'étiquette `vX.Y.Z`) ;
3. base D1 : les migrations ne s'annulent pas seules ; chaque entrée indique la commande inverse
   quand une migration est ajoutée.

## 1.17.0 (14 décembre 2026)

Garde-fou des grandes sources, après la panne d'Offi du 7 décembre 2026 (page vide rendue à la
lecture automatique : 0 concert au lieu de c. 2 850, site passé de 4 494 à 2 306 concerts).
- Ticketmaster, Que faire à Paris, Offi, Dice : volume de la dernière lecture normale gardé dans
  `data/cache/source_health.json` (valeurs de départ : lectures du 30 novembre pour Offi, du
  7 décembre pour les autres).
- Une source qui rend moins de 30 % de ce volume est considérée en panne : ses concerts à venir de
  la dernière lecture normale sont repris de `data/concerts.json` et passent par le dédoublonnage
  comme une lecture ordinaire (`src/sourceguard.py`). État de la source : « source en panne : N
  repris de la lecture du … ».
- E-mail à l'admin à chaque traitement en panne (« Source en panne : X »). Après 42 jours, la
  reprise s'arrête, le nouveau volume devient le volume normal et l'admin est prévenu
  (« Source toujours en panne : X »).
- Concert déjà vu cette semaine par une autre source : pas repris (évite les doublons
  Ticketmaster + Offi). Limite connue : un concert annulé pendant la panne reste affiché.
- Base des concerts : les artistes de chaque concert sont désormais gardés (`artists`), pour
  qu'un concert repris reste reconnu dans la liste des membres.
- Offi : une première page sans fiche est désormais signalée dans le journal du traitement.
- Pas de migration.

## 1.16.0 (29 octobre 2026)

Ajouter un concert à son agenda.
- Fiche d'un concert (Reels, cercles des mois, calendrier, liste, recherche, Intéressés, Mes
  prochains concerts, mode invité) et page publique `/partage/<id>` : bouton « Ajouter au
  calendrier », trois choix : Apple (iCal), Google Agenda, Outlook.
- Apple et Outlook : fichier iCalendar `/partage/<id>.ics` (RFC 5545, UTF-8, fuseau
  Europe/Paris, identifiant stable par concert). Google : `/partage/<id>.google`, redirection
  vers Google Agenda prérempli (`ctz=Europe/Paris`). Règles dans `functions/_lib/calendar.js`.
- Titre « Concert | Artiste - Salle » ; lieu : salle et adresse ; description : horaires (source
  citée), affiche Dice, description de l'artiste, liens de billetterie et de la fiche.
- Horaires : 19h30-23h30 sans heure connue ; sinon fin à 23h30, ou début + 3h avant 18h et à
  partir de 23h ; Dice : ouverture des portes et fin lues sur la page du concert (fin 23h59
  ignorée, valeur par défaut).
- Traitement : source de l'horaire gardée à la fusion (`time_source`) ; adresse manquante reprise
  d'une autre source de la même salle (même identifiant ou même libellé), effet au traitement
  suivant. Adresse affichée sans virgule vide ni ville répétée.
- Pas de migration. Retour arrière : Cloudflare Pages, « Rollback », ou `git revert`.

## 1.15.0 (28 octobre 2026)

Lien d'invité : montrer l'application à quelqu'un sans compte.
- Onglet Admin, section « Lien d'invité » : créer, copier, remplacer (l'ancien lien cesse de
  marcher) ou retirer le lien `/visite/<jeton>/`.
- L'invité voit l'application sans connexion, sur l'univers de l'admin (artistes, concerts
  retenus, préférences d'artistes, salles favorites) et peut tout essayer. Ses actions restent
  dans la page : rien n'est écrit côté serveur, un rechargement efface tout. Bandeau « Mode
  démo, vos actions ne sont pas enregistrées » avec lien vers la connexion.
- Exclus en mode invité : Admin, newsletter, Deezer et Spotify, « J'ai un problème »,
  propositions de salles, ★ des autres membres ; jamais de ★, adresse e-mail ou identifiant.
- Fiches partagées : lien `/partage/…` en chemin absolu (inchangé pour les membres).
- Tests : aucune route `/api` ne renvoie de donnée sans connexion ; lien d'invité en lecture
  seule, remplacé, refusé pour un jeton inconnu ou un admin suspendu.
- Base D1 : migration `0015_guest_link.sql` (table `guest_links`), à appliquer en preview puis
  en production avant la fusion (sans elle, la section reste vide et tout lien est refusé ; le
  reste du site fonctionne). Retour arrière :
  `DROP TABLE guest_links; DELETE FROM schema_migrations WHERE name = '0015_guest_link.sql';`
- Cloudflare Access : ajouter la destination `concerts-s2k.pages.dev/visite` à l'application
  publique (voir README, « Lien d'invité »).

## 1.14.0 (27 octobre 2026)

Cercles des mois : reprise là où vous vous êtes arrêté.
- Un concert compte comme vu quand vous passez à la fiche suivante (glisser à gauche, toucher à
  droite, flèche droite). Ouvrir le cercle, afficher une fiche, revenir en arrière ou fermer sur
  une fiche ne comptent pas.
- Un concert vu ne revient plus dans le cercle de son mois, sur aucun appareil ; statut propre à
  chaque membre. Il reste dans le calendrier, la recherche et « Intéressés ». Exclusions
  inchangées (places prises, concerts retirés). Un concert ajouté le lundi est non vu.
- Le cercle affiche le nombre de concerts restant à voir, puis « ✓ ». Ouvert, il indique « Tout
  est vu pour <mois> » avec « Tout revoir », qui remet ce mois à zéro.
- Statut distinct de « NEW » : une fiche affichée dans un mois sort des nouveautés (comme avant),
  une fiche vue dans « NEW » reste dans son mois ; « Tout revoir » ne touche pas aux nouveautés.
- Base D1 : migration `0014_month_seen.sql` (table `month_seen`), à appliquer en preview puis en
  production AVANT la fusion. Sans elle, les cercles des mois s'ouvrent avec tous les concerts et
  les passages ne s'enregistrent pas. Retour arrière :
  `DROP TABLE month_seen; DELETE FROM schema_migrations WHERE name = '0014_month_seen.sql';`

## 1.13.0 (26 octobre 2026)

Inscription simplifiée : moins d'écrans et moins de saisies pour un nouveau membre.
- Page d'invitation : l'adresse e-mail n'est plus saisie qu'une fois. Le choix Deezer ou Spotify
  se fait sur cette page ; avec Spotify, la demande de place part tout de suite à l'admin, qui
  peut ajouter le compte chez Spotify avant même la première connexion. Adresse Spotify
  facultative : celle de connexion à défaut. Compte Spotify préparé par l'admin : pas de choix.
- Page « C'est fait » : l'adresse inscrite en gros, un bouton vers le site, et « Ce n'est pas la
  bonne adresse ? ». Le lien reste utilisable 24 heures pour corriger l'adresse, tant que la
  personne ne s'est pas connectée, et seulement depuis le navigateur qui a fait l'inscription
  (cookie dédié ; un lien transféré affiche « lien expiré »). 3 corrections au plus. La liste
  Access suit, la demande Spotify aussi si elle reprenait l'adresse de connexion ; l'admin
  reçoit un e-mail.
- Ancien membre Spotify réinvité avec le même compte, encore présent chez Spotify : accès rouvert
  aussitôt (ni retrait ni nouvel ajout), comme depuis le site.
- Demande Spotify depuis le site : un seul champ (adresse prérempli), plus de nom ni de case à
  cocher (une phrase d'accord au-dessus du bouton).
- Corrections d'affichage : la case d'accord Spotify était déformée (mise en forme des champs de
  texte appliquée à la case) ; le formulaire Spotify restait visible sous le formulaire Deezer.
- Écran d'accueil allégé (texte sur les données déjà donné sur la page d'invitation). Salles
  favorites et installation sur le téléphone regroupées sur l'écran d'attente du premier calcul ;
  le mode d'emploi d'installation n'apparaît plus qu'à cet endroit (et dans « Mon compte »).
- Migration `0013_invitation_correction.sql` (colonnes `invitations.claimed_by`,
  `claim_secret_hash`, `corrections`), OBLIGATOIRE en preview avant l'essai et en production
  AVANT la fusion : sans elle, les liens d'invitation répondent par une erreur. Retour arrière :
  `ALTER TABLE invitations DROP COLUMN corrections; ALTER TABLE invitations DROP COLUMN claim_secret_hash; ALTER TABLE invitations DROP COLUMN claimed_by; DELETE FROM schema_migrations WHERE name = '0013_invitation_correction.sql';`

## 1.12.0 (14 octobre 2026)

Salles proposées : lecture universelle des pages programme et ajout automatique contrôlé.
- Nouveau lecteur des sites de salles. Il essaie, dans l'ordre, les fiches schema.org de la page,
  les cartes de concert de la page (date, heure et titre lus autour de chaque lien de concert),
  l'agenda des sites WordPress « The Events Calendar », les fiches des pages de chaque concert,
  puis les liens « agenda » ou « programmation » quand l'adresse donnée est la page d'accueil.
  Essai sur 25 salles parisiennes : 19 lues (le lecteur précédent n'en lisait qu'une), avec 64 à
  100 % de concerts communs avec les billetteries quand elles connaissent la salle.
- Contrôle de la lecture : refusée s'il y a moins de 3 concerts à venir, trop de dates passées,
  des titres manquants, répétés, génériques ou sans rapport avec leur lien, ou un désaccord
  avec les billetteries.
- Proposition d'une salle avec sa page programme : vérification lancée aussitôt (workflow
  « Vérification des salles », 1 à 2 minutes). Lecture réussie : la salle entre au catalogue,
  e-mail à l'admin avec 5 concerts lus, traitement complet lancé (au plus un toutes les 6 heures ;
  sinon la relance de sécurité s'en charge). Lecture refusée : la salle reste dans « Salles à
  valider » avec les raisons, e-mail à l'admin.
- Admin : résultat de la vérification sur chaque salle à valider, bouton « Relancer la
  vérification » (après correction de l'adresse), section « Salles ajoutées automatiquement »
  avec « Retirer du catalogue ». Une salle approuvée par l'admin déclenche aussi la collecte
  dans les heures qui suivent (au lieu du lundi suivant).
- Traitement du lundi : même lecteur et même contrôle ; une page devenue illisible ne donne
  aucun concert et l'admin est prévenu (une fois par semaine et par salle).
- Politesse : robots.txt respecté, pause de 1,5 s entre deux pages d'un même site, 40 pages de
  concert au plus par salle.
- Garde-fous (audits) : salle dont le nom est proche d'une salle du catalogue jamais ajoutée sans
  l'admin ; aucun traitement complet lancé du dimanche 20 h au lundi 9 h UTC ; lecture d'une salle
  limitée à 3 minutes et source « Sites des salles » à 15 minutes ; adresses internes refusées,
  y compris après redirection ; message « page illisible » envoyé une seule fois, quand une page
  lisible devient illisible ; concert lu sur le site d'une salle fusionné avec le même concert
  d'une billetterie (« Alex Cameron + Josh Da Costa » et « Alex Cameron »).

Migration `0012_venue_check.sql` à appliquer (production et essai) avant la mise en production
(commande inverse dans le fichier).

## 1.11.0 (14 octobre 2026)

- Le cercle des nouveautés s'appelle désormais « NEW ».
- Deux cercles à droite du cercle « NEW » : le mois en cours et le mois suivant, nommés en
  français (« Octobre », « Novembre »). Même lecteur que les Reels : concerts à venir du mois dans
  votre liste (vos artistes et découvertes), par date. Les fiches déjà vues y restent ; une fiche
  vue depuis un cercle de mois sort aussi des nouveautés. Un concert retiré ou avec places prises
  n'y figure pas. Un cercle sans concert reste visible, grisé, et affiche « Aucun concert ».
- Admin : pour un membre inscrit par lien, « vérifiez que l'adresse est bien la sienne » ne
  s'affiche plus dès sa première connexion (dernière visite renseignée). L'e-mail « Nouvelle
  inscription » garde l'avertissement.
  Aucune migration.

## 1.10.0 (14 octobre 2026)

- Calendrier : un concert avec places prises s'affiche sur fond jaune, un concert « intéressé »
  sur fond jaune foncé (vues Mois et Liste).
- Un jour où vous avez des places prises n'affiche que ce ou ces concerts ; les autres concerts
  du jour sont regroupés derrière un bouton « +N ». Un clic déroule la liste sous le jour, en
  surimpression (la case ne s'agrandit pas, y compris sur téléphone) ; un second clic, un clic
  ailleurs ou la touche Échap la referme. Les autres jours ne changent pas.
  Aucune migration.

## 1.9.2 (14 octobre 2026)

- Bouton retour du téléphone (et balayage retour sur iPhone) dans les Reels : il ferme les Reels
  et ramène à la page d'où vous les avez ouverts, au lieu de quitter l'application. Fiche ouverte
  par-dessus un Reel : un premier « retour » ferme la fiche, un second ferme les Reels.
  Aucune migration.

## 1.9.1 (14 octobre 2026)

Correction : la fiche d'un concert ne se fermait plus (depuis la version 1.8.0).
- « × » et le tap autour de la fiche la ferment de nouveau : le tap remontait jusqu'à « ouvrir la
  fiche » et la rouvrait aussitôt. Toucher la description de l'artiste ne recharge plus la fiche.
- Bouton retour du téléphone (et balayage retour sur iPhone) : il ferme la fiche et ramène à la
  liste ou au même Reel, à la même position, sans rechargement. Aucune migration.

## 1.9.0 (14 octobre 2026)

Incident du 13 octobre : Spotify a bloqué les appels de l'application (quota du compte
développeur, commun à tous les membres depuis juillet 2026) après plusieurs traitements complets
dans la soirée. Les membres Spotify sont restés « en erreur » sans explication jusqu'au lundi.
- Quota Spotify : Spotify est mis en pause jusqu'à l'heure qu'il indique ; aucun appel d'ici là,
  puis le calcul reprend tout seul. L'admin est prévenu par e-mail.
- Erreur passagère (quota, Spotify ou Deezer indisponible, erreur interne) : nouvel essai
  automatique au bout de 1 h, 3 h, 8 h puis 24 h, sans attendre le lundi.
- Moins d'appels à Spotify : un traitement complet relancé dans la journée réutilise une
  bibliothèque lue depuis moins de 20 heures ; la fiche d'un artiste n'interroge plus Spotify
  (lien Wikidata, ou recherche Spotify) ; « Synchroniser maintenant » limité à une demande toutes
  les 10 minutes après une erreur, et sans effet pendant une pause Spotify.
- Jeton Spotify renouvelé : écriture refaite en cas d'erreur réseau et vérifiée ; l'admin est
  prévenu si elle échoue.
- Site : bandeau qui explique un calcul en erreur et le prochain essai, au lieu d'un site vide.

Inscription plus simple.
- Spotify préparé dès l'invitation : l'admin saisit l'e-mail Spotify de la personne en créant le
  lien et l'ajoute chez Spotify aussitôt. À son arrivée, la personne n'a plus qu'à cliquer sur
  « Connecter Spotify » (plus de formulaire ni d'attente). La demande de place reste possible.
- Page d'invitation : étapes suivantes numérotées et mode d'emploi pour installer le site sur
  l'écran d'accueil (iPhone Safari et Chrome, Android Chrome et Samsung Internet), repris dans
  l'accueil, l'attente du calcul et « Mon compte ».

Notifications par e-mail (file D1, envoyée par GitHub Actions, workflow « Notifications »).
- À l'admin : inscription, connexion d'un membre (une fois par jour au plus), source reliée,
  demande de place Spotify, calcul en erreur à traiter, pause Spotify, signalement.
- Au membre : concerts prêts (premier calcul), source à reconnecter ou profil Deezer devenu
  privé, accès Spotify ouvert par l'admin.

« J'ai un problème » : bouton en bas de chaque page, sur les écrans d'arrivée et dans « Mon
compte ». Le message part à l'admin avec l'état du compte ; section « Signalements » dans
l'onglet Admin (réponse par e-mail, « Résolu »).

Migration `0011_notifications.sql` à appliquer avant la mise en production (commande inverse
dans le fichier).

## 1.8.2 (13 octobre 2026)

Correction de l'icône d'écran d'accueil de l'iPhone, toujours affichée en « C ».
- L'iPhone télécharge l'icône sans la connexion Cloudflare Access : l'image, protégée comme le
  reste du site, lui était refusée. Les icônes sont désormais servies sous `/partage/`, seul
  chemin ouvert à tous.
- Les fiches de partage d'un concert affichent aussi l'icône.

## 1.8.1 (13 octobre 2026)

Icônes du site.
- Onglet du navigateur : l'étoile bleue à l'éclair rose remplace l'émoji 🎟️.
- Écran d'accueil de l'iPhone : icône dédiée (étoile dans un cadre arrondi) au lieu du « C »
  généré par iOS. Supprimer puis ajouter de nouveau le raccourci pour la voir.

## 1.8.0 (13 octobre 2026)

Retirer un concert sans écarter l'artiste.
- « Ne plus voir ce concert » sur la fiche d'un concert et sur les fiches Reels : le concert sort
  du calendrier, des listes, des Reels et de la newsletter du membre. L'artiste reste recommandé
  pour ses autres dates.
- Reels : le geste vers le bas (et la flèche bas) retire désormais le concert, et non plus
  l'artiste, avec « Annuler » pendant 6 secondes. « Ne plus recommander l'artiste » reste
  disponible sous les boutons de la fiche.
- Un concert retiré perd son statut « Intéressé » ou « Places prises » (confirmation demandée pour
  « Places prises ») ; « Annuler » rétablit le statut.
- Section « Concerts retirés (n) » sous « Mes prochains concerts », repliée par défaut : concerts
  retirés à venir, avec « Remettre ». Un concert en sort le lendemain de sa date.
- Recherche : un concert retiré reste trouvable, avec l'étiquette « Retiré » et « Remettre ».
- Un concert dont l'identifiant change d'une semaine à l'autre reste reconnu par sa date et, soit
  sa salle et son titre, soit un lien de billetterie en commun.
- Migration D1 : 0010_removed_concerts.sql (table `removed_concerts`). Sans elle, le site
  fonctionne comme avant et le retrait affiche « pas encore disponible ». Retour arrière : voir
  l'en-tête du fichier.

## 1.7.0 (13 octobre 2026)

★ visibles par les autres membres par défaut.
- Nouveaux membres : réglage « visibles par les membres » à la création ; membres existants passés
  à ce réglage (migration 0009). Choix « masqués (visibles par vous seul) » dans « Mon compte », et
  case « Visible par les membres » à décocher sur la fiche d'un concert.
- Les ★ déjà posés gardent leur visibilité.
- Lien « Ajouter à mes Intéressés » de la newsletter : suit le réglage du membre ; le message
  indique la visibilité, avec « Annuler ».
- Migration D1 : 0009_visible_by_default.sql. Retour arrière : voir l'en-tête du fichier.

## 1.6.0 (13 octobre 2026)

Comprend les changements de 1.5.1 (non publiée seule).
- Catalogue : spectacles d'humour et de théâtre écartés (genres Ticketmaster « Comedy »,
  « Theatre », « Children's Theatre » ; 102 sur 5 105 le 13 octobre 2026), au prochain traitement.
- Fiche /partage/ ouverte depuis la newsletter (?app=1) : boutons « Ouvrir dans l'app » et
  « ★ Ajouter à mes Intéressés ». L'application ouvre la fiche du concert (?concert=<id>) et,
  pour le second, l'ajoute aux Intéressés s'il n'y est pas ; l'adresse est ensuite nettoyée.
  Une fiche partagée à quelqu'un d'autre (sans ?app=1) ne montre pas ces boutons. L'ajout par
  lien est toujours privé, avec « Annuler » (un lien venu d'ailleurs ne peut rien rendre visible).
- Revue complète du code, corrections :
  - workflow : relance de sécurité suspendue le lundi de 5 h à 9 h UTC (elle pouvait remplacer le
    traitement du lundi en attente) ; newsletter dans une tâche à part, envoyée même si la tâche
    membres échoue ou dépasse son délai (porté à 120 min) ; collecte publiée par la tâche membres
    seulement si elle l'a refaite ;
  - liens des sources (billetteries, écoute) limités à http(s) sur le site et la fiche /partage/ ;
    photo de la fiche encodée ; en-têtes de sécurité sur la page de désabonnement ;
  - newsletter : membre supprimé pendant l'envoi ignoré ; « Humour » écarté avec l'humour et le
    théâtre ; grandes salles lues une fois par traitement ; fiches Reels vues conservées pendant
    un envoi en cours ; textes « j'y vais » restants mis à jour.
Aucune migration D1.

## 1.5.1 (13 octobre 2026)

Newsletter : retours du premier essai.
- Style musical à la place de « Vos artistes, niveau X » (même règle que la fiche /partage/ :
  « Pop, Pop / Rock » donne « Pop », un lieu ou un instrument est sauté ; rien si la source n'en
  donne pas). Les découvertes gardent « Découverte, proche de … ».
- Secret SMTP_PORT : espaces tolérés ; valeur illisible : port 587, signalé dans le journal (le
  premier essai s'était arrêté sur une valeur mal saisie).
Aucune migration D1.

## 1.5.0 (13 octobre 2026)

Newsletter du lundi.
- À la fin du traitement programmé du lundi, un e-mail HTML par membre actif abonné : concerts de
  ses artistes annoncés cette semaine, recommandations des 30 jours suivants (ses artistes puis
  découvertes, 15 au plus), ses prochains concerts (« Places prises ») ; liens vers les fiches
  /partage/ et le site. Aucun envoi si les trois parties sont vides ; un envoi par semaine au plus.
- Envoi SMTP (src/newsletter.py, étape « Newsletter du lundi » de weekly.yml) : compte Gmail dédié
  avec mot de passe d'application, ou relais Brevo. Secrets GitHub SMTP_HOST, SMTP_PORT,
  SMTP_USER, SMTP_PASSWORD, NEWSLETTER_FROM ; sans eux, aucun envoi et le traitement continue.
- Essai : workflow « Newsletter (essai) » (newsletter-test.yml, bouton « Run workflow », champ
  member) : e-mail « [Essai] » à ce seul membre, sans collecte ni calcul, semaine non comptée ;
  groupe de concurrence à part, pour ne jamais remplacer le traitement du lundi en attente.
- Abonnement par défaut ; case « Newsletter du lundi » dans « Mon compte » ; lien de
  désabonnement dans chaque e-mail (page publique /partage/desabonnement/<jeton>, confirmation par
  un bouton) et désabonnement en un clic depuis la messagerie (List-Unsubscribe, RFC 8058).
- Audit : case « Mon compte » réellement enregistrée ; un envoi par semaine au plus même si le
  traitement est relancé ; newsletter envoyée même si un calcul de membre a échoué ; connexion SMTP
  impossible : envoi arrêté proprement, connexion perdue : un nouvel essai ; base sans la
  migration 0008 : aucun échec du traitement ni du site ; date du jour à Paris.
- Migration D1 : 0008_newsletter.sql (users.newsletter, newsletter_token, newsletter_sent_at),
  à appliquer en production avant le déploiement. Retour arrière : voir l'en-tête du fichier.

## 1.4.0 (13 octobre 2026)

Découvertes : grandes salles exclues.
- Liste dans config/venues.yaml (discovery_excluded) : Accor Arena, Zénith Paris La Villette,
  Paris La Défense Arena (libellée « Plenitude Arena » par les billetteries), Stade de France,
  avec leurs autres libellés. Adidas Arena gardée.
- Un concert dans ces salles n'est plus proposé en découverte (ni en fiche Reels). Les concerts
  de vos artistes y restent affichés, y compris un artiste repéré sous un autre libellé ; tous les
  concerts restent dans « Tous les concerts » et dans la recherche.
- Reconnaissance des salles par le comparateur existant (VenueMatcher) : 287 concerts reconnus
  dans le catalogue du 13 octobre 2026, aucun autre.
- Liste illisible ou entrée mal écrite : signalée dans le journal, aucun calcul arrêté.
- Pris en compte au calcul suivant de chaque membre (lundi, ou « Recalculer »).
Aucune migration D1.

## 1.3.0 (13 octobre 2026)

Recherche sur tout le catalogue, statut « Places prises », section « Mes prochains concerts ».
- Barre de recherche en haut de l'app (site/search.js) : tous les concerts à venir publiés, sans
  tenir compte des filtres, concerts non recommandés compris (étiquette « Non recommandé ») ;
  artiste, titre et salle, sans accents ni majuscules, plusieurs mots ; une ligne par date ;
  60 résultats affichés au plus. Exécutée dans le navigateur sur events.json.
- Depuis un résultat : « Intéressé » ou « Places prises » ; un clic sur l'autre statut passe de l'un
  à l'autre, un second clic sur le statut actif le retire (aussi sur la fiche concert).
- « J'y vais » renommé « Places prises » (statut going existant) ; « Y vont » devient « Ont leurs places ».
- « Mes prochains concerts » sous le cercle Reels : places prises à venir, du plus proche au plus lointain.
- L'ancien champ de recherche des filtres est retiré ; « Mes artistes » garde un filtre à lui.
Audit complet du code des versions 1.1.0 à 1.3.0, corrections :
- Reels : un toucher sur la fiche n'ouvre plus en plus la fiche concert de la carte suivante ;
  fiches vues relues au retour sur l'application et avant l'ouverture (liste illisible : pas
  d'ouverture) ; focus et flèches du clavier conservés ; bouton « ✓ Places prises » sur une fiche
  déjà en places prises ; « Annuler » proposé encore après la fermeture des fiches.
- ★ : enregistrements d'un même concert envoyés l'un après l'autre (clics rapprochés), affichage
  immédiat du statut avec retour en arrière en cas d'échec.
- Dice : page /partage/ sans cache seulement si la page Dice n'a pas été lue ; nouvel essai de la
  fiche concert si la présentation Dice manquait.
- Accessibilité : nom « Reels » du cercle lu, position des fiches et nombre de résultats annoncés.
Aucune migration D1.

## 1.2.1 (13 octobre 2026)

Correctifs du calcul des membres.
- D1 (src/cloud.py) : une connexion neuve par requête (en-tête « Connection: close », plus de
  session partagée). Cause : un grand membre Spotify (lecture de la bibliothèque et rapprochement
  Deezer, c. 9 min sans requête D1) échouait en « internal » (ReadTimeout après 60 s) sur une
  connexion gardée ouverte que Cloudflare avait fermée. Nouvel essai automatique d'une lecture
  après une erreur réseau, une réponse tronquée ou une erreur passagère de Cloudflare (429, 5xx ;
  3 essais) ; d'une écriture, seulement si elle n'a pas pu partir (délai de connexion, connexion
  impossible), pour ne rien écrire en double.
- Relais côté site : à l'ouverture du site (GET /api/me), un calcul demandé depuis plus de
  15 minutes et resté sans résultat est relancé (dispatchRun), au plus une fois par 15 minutes et
  par membre, 3 fois au plus par demande, jamais le lundi de 5 h à 9 h UTC (un lancement
  remplacerait le traitement hebdomadaire en attente). Les tâches programmées de GitHub (relance
  des 2 heures, gardée en complément) peuvent être retardées ou abandonnées.
- Fin d'un calcul : last_sync_at reçoit l'heure de début du calcul ; une demande faite pendant le
  calcul (« Synchroniser maintenant », « Recalculer ») reste en attente au lieu d'être absorbée.
- Traitement lancé par le site (--member X --pending) : un membre déjà calculé entre-temps n'est
  pas recalculé (relais arrivé après la fin d'un calcul long).
- Migration D1 : 0007_sync_relay.sql (colonnes music_sources.sync_relayed_at et sync_relay_count),
  à appliquer en production avant le déploiement. Retour arrière :
  `ALTER TABLE music_sources DROP COLUMN sync_relayed_at; ALTER TABLE music_sources DROP COLUMN sync_relay_count; DELETE FROM schema_migrations WHERE name = '0007_sync_relay.sql';`

## 1.2.0 (13 octobre 2026)

Fiches Reels des nouveautés de la semaine, à la place du bandeau de billets.
- Cercle « Reels » dans l'en-tête (nombre de fiches à voir, anneau gris quand tout est vu) ;
  les fiches ne s'ouvrent qu'en le touchant.
- Fiche plein écran : photo Deezer, description Wikidata et artistes similaires (mêmes données que
  /partage/), date, salle, badge, mise en vente. Boutons Intéressé (= ★), Pas pour moi, Voir la fiche.
- Gestes : gauche, suivante ; droite, précédente ; bas, « Pas pour moi » (Ne plus recommander
  l'artiste, barre Annuler 6 s) ; seuil 45 px ou geste rapide ; toucher la photo à droite ou à
  gauche comme sur Instagram. Clavier : flèches. Couleurs propres aux fiches (lisibles en mode clair).
- Fiche vue dès son affichage, jamais réaffichée, sur tous les appareils : table D1 `seen_cards`,
  route GET/POST /api/me/seen (50 identifiants par appel, lignes de plus de 400 jours effacées).
- Migration D1 : 0006_seen_cards.sql. Retour arrière :
  `DROP TABLE seen_cards; DELETE FROM schema_migrations WHERE name = '0006_seen_cards.sql';`

## 1.1.0 (13 octobre 2026)

Présentation de l'organisateur (Dice) : correctif sur la fiche concert et la page /partage/.
- Cause retenue : un échec ponctuel de lecture de la page Dice (erreur, lenteur) était gardé en
  cache une semaine comme « pas de texte ». Désormais : rien en cache si la page n'a pas pu être
  lue, un jour si elle n'a pas de texte, une semaine sinon. Nouvelle clé de cache (« dice2 ») :
  les résultats vides de l'ancienne version sont abandonnés.
- Lecture plus tolérante : bloc JSON-LD en liste ou en @graph, aperçu og:description en secours,
  entités HTML décodées. Page /partage/ non gardée en cache quand le texte Dice manque.
- Délai de 4 s sur la page Dice, pour ne pas retarder la description de l'artiste ; délai de la
  fiche concert porté de 4 à 8 s (au-delà, la section « L'artiste » disparaissait en entier).
- Causes écartées : la fusion multi-sources conserve le lien Dice (vérifié sur les 255 concerts
  Dice fusionnés) ; la structure des pages Dice est inchangée au 13 octobre 2026.
- Numérotation des versions : VERSION, CHANGELOG.md, pied de page du site.
Aucune migration D1.

## 1.0.0 (13 octobre 2026)

Point de départ de la numérotation : état en production au commit `97edee0`.
Multi-membres (Deezer et Spotify), communauté (★ partagés, propositions de salles), invitation
par lien personnel. Migrations D1 appliquées : 0001 à 0005.
