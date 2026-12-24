# Twitch Clipper

Transforme une rediffusion Twitch ou une vidéo locale en aperçus verticaux pour les réseaux sociaux. Tu choisis le nombre de clips par VOD, le style du titre et les sous-titres avant le rendu. La surveillance Twitch peut importer les nouvelles VOD et lancer le rendu. PlugKit programme ensuite les clips validés. [Configurer l’automatisation](AUTOMATISATION.md).

## Ouvrir avec Claude Code ou Codex

Ouvre une session qui peut cloner le dépôt, accéder à tes fichiers et exécuter des commandes sur ta machine. Copie le prompt ci-dessous dans cette session. Tu peux répondre **« utilise les réglages proposés »** pour lancer la démo avec les réglages par défaut.

### Prompt à copier

```text
Je veux essayer Twitch Clipper.
https://github.com/skyfallcloud/Twitch-Clipper-

Ouvre le dépôt et suis son README et ses consignes de démarrage. Lance le diagnostic de ma machine, puis pose-moi en un seul message les questions sur la source, les moments à privilégier, le nombre et la durée des clips, le cadrage, le titre (police et couleurs), les sous-titres (police et couleur du mot prononcé) et le dossier de réception. Propose des réglages par défaut.

Après mes réponses, lance un premier aperçu en 9:16 et donne-moi le chemin exact du MP4. Si je n’ai pas de vidéo, utilise le MP4 de démonstration inclus. Si tu ne peux pas exécuter de commandes, donne-moi celles à copier dans mon terminal.
```

Le README et les consignes du dépôt guident la session lorsqu’elle travaille sur le projet. Le diagnostic et le rendu démarrent à la demande, lorsque l’assistant peut exécuter les commandes. Une session distante doit avoir accès à la vidéo et à FFmpeg dans son propre environnement. Tu peux aussi lancer la démo depuis le terminal.

## Premier aperçu sans compte

Télécharge ou clone le dépôt, puis ouvre un terminal à sa racine. Il te faut Python 3.10 ou plus récent et FFmpeg. Sur Windows, remplace `python3` par `py -3` dans les commandes de base.

```bash
python3 scripts/clipper.py demo
```

La commande vérifie FFmpeg, ffprobe, les filtres vidéo et les encodeurs. Elle génère ensuite un MP4 de 1080 × 1920 avec titre, parole synthétique et sous-titres fournis. Ouvre le chemin affiché, sous `exports/demo/apercus/lot-…/short-01.mp4`. Le fichier SRT est dans le même dossier. La démo prend ses sous-titres dans un fichier d’exemple et fonctionne hors ligne après téléchargement du dépôt.

<img src="examples/apercu.jpg" alt="Exemple vertical avec titre en bas et sous-titres jaunes" width="240">

Essaye une palette et une position différentes.

```bash
python3 scripts/clipper.py demo --nombre-clips 2 --duree 12 --position-titre bas \
  --couleur-titre '#FFFFFF' --fond-titre '#003D5C' --couleur-sous-titres '#FFDD66'
```

Chaque rendu crée un nouvel aperçu. Pour afficher le diagnostic avec le système, Python et l’espace disque, lance `python3 scripts/clipper.py diagnostic`. Voici comment préparer FFmpeg si le diagnostic indique qu’il manque.

- **macOS avec Homebrew**. Lance `brew install ffmpeg-full`, puis `export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"` dans le terminal utilisé pour le clipper. [Formule Homebrew](https://formulae.brew.sh/formula/ffmpeg-full)
- **Debian ou Ubuntu**. Installe le paquet `ffmpeg` depuis le gestionnaire de paquets.
- **Windows**. Prends un build dans les [téléchargements FFmpeg](https://ffmpeg.org/download.html), puis ajoute son dossier `bin` au PATH. Ouvre un nouveau PowerShell et lance `py -3 scripts/clipper.py diagnostic`.

Relance le diagnostic après l’installation. Le rendu est vérifié sous Linux dans l’environnement de développement. Les essais sur de vrais Mac et PC restent à réaliser. Le service d’arrière-plan LaunchAgent est propre à macOS. La commande de surveillance en premier plan est aussi prévue pour Linux et Windows.

## Ta VOD et tes préférences

```bash
python3 scripts/clipper.py configurer --nombre-clips 3 --duree 30 --position-titre haut \
  --cadrage entier --langue fr --priorite "réactions et actions lisibles"
```

Le clipper crée le dossier de réception. Par défaut, les résultats vont dans `exports/`. Tu peux choisir un dossier en dehors du dépôt pour les rendus manuels et automatiques.

```bash
python3 scripts/clipper.py configurer --dossier-clips "$HOME/Movies/Twitch Clipper"
```

Sous Windows, utilise par exemple `py -3 scripts/clipper.py configurer --dossier-clips "$HOME\Videos\Twitch Clipper"`. Le profil `config.local.json` est ignoré par Git. `entier` conserve toute l’image sur fond flou. `recadre` remplit la verticale avec un recadrage centré. Les positions du titre sont `haut`, `bas` et `masque`. Les couleurs du titre, du fond et des sous-titres acceptent le format `#RRGGBB`. Le nombre demandé est une cible, et la durée s’applique au repérage automatique. Ton assistant peut tenir compte de la priorité et fournir des timecodes explicites.

### Lisible sur tous les réseaux

Le titre et les sous-titres restent dans la zone sûre commune à TikTok, Reels, Shorts et Snapchat : entre x = 120 et x = 888, et entre y = 288 et y = 1248 sur l’image de 1080 × 1920. Le bandeau-titre commence à y = 300, sur deux lignes au plus (32 caractères par ligne ; `clips.md` signale un titre trop long). Les sous-titres sont centrés vers y = 1150, par groupes de 1 à 3 mots, sans virgule ni point (« ? » et « ! » restent). Le mot prononcé change de couleur.

```bash
python3 scripts/clipper.py configurer --couleur-mot '#FFD84D' --police-titre "Baloo 2" \
  --police-sous-titres "Baloo 2" --dossier-polices "$HOME/Polices"
```

`--couleur-mot sans` garde une couleur unique. Une police doit être installée sur l’ordinateur ou se trouver, en `.ttf` ou `.otf`, dans le dossier `--dossier-polices`. Choisis-la bien grasse, avec tous les accents, et libre de droits (Google Fonts par exemple).

### Des coupes qu’on n’entend pas

Quand la transcription est disponible, chaque clip démarre juste avant le premier mot et finit sur la fin de phrase la plus proche, plus un quart de seconde : un mot n’est jamais coupé. Le calage reste limité (au plus 1 s de blanc retiré au début, 1,5 s en arrière et 2,5 s en avant à la fin) pour ne pas perdre une action sans parole. Les vrais silences d’au moins 1 s, sans parole, sont ramenés à un tiers de seconde, avec un fondu de 12 ms à chaque coupe. `rapport.json` indique les bornes demandées, les bornes retenues et les secondes retirées. Pour garder des bornes exactes, ajoute `--bornes-exactes` à `lancer --passage` (ou `"bornes_exactes": true` au clip dans le choix) ; pour garder les blancs, `configurer --resserrer-silences non`.

Pour une vidéo avec parole, prépare le moteur de transcription locale dans un environnement isolé.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-transcription.txt
.venv/bin/python scripts/clipper.py lancer "/chemin/vers/video.mp4" --telecharger-modele
```

Sous Windows PowerShell, crée l’environnement avec `py -3 -m venv .venv`, puis utilise `.\.venv\Scripts\python.exe` à la place de `.venv/bin/python`.

`--telecharger-modele` autorise la récupération initiale du modèle Whisper small. Aux prochains rendus, lance avec le même Python et sans cette option pour réutiliser le cache. `--transcription` permet de fournir un JSON au [format de l’exemple](examples/demo.json). Pour une capture sans parole, ajoute `--sans-parole` après l’avoir écoutée. Pour des vidéos parlées où tu veux volontairement masquer les sous-titres, utilise `--sous-titres sans`.

Le moteur propose des fenêtres distinctes selon des signaux audio et vidéo. Pour rendre les passages et titres que tu as choisis avec ton assistant, donne les timecodes et les titres associés dans le même ordre. Chaque lot contient trois titres simples par extrait dans `clips.md`. Les propositions s’appuient sur les mots transcrits lorsqu’ils sont disponibles et sur des repères comme le timecode. Dans le parcours guidé, demande à l’assistant trois propositions qui décrivent le passage visionné.

Si un passage ne reçoit aucune ligne de transcription, le lot sort quand même. `clips.md` et `rapport.json` signalent l’extrait à vérifier avant diffusion.

Pour changer le titre d’un seul clip, donne le dossier du lot affiché à la fin du rendu. Garde le fichier source à son chemin d’origine.

```bash
python3 scripts/clipper.py retitrer "/chemin/vers/apercus/lot-…" --clip 1 --choix 2
```

Remplace `--choix 2` par `--titre "Mon titre"` pour écrire le tien. Le clip produit s’ajoute dans un nouveau dossier de lot.

```bash
.venv/bin/python scripts/clipper.py lancer "/chemin/vers/video.mp4" --nombre-clips 1 \
  --passage 14:38 --titre "Le titre que tu as choisi"
```

Pour une VOD publique que tu as le droit d’utiliser, installe [TwitchDownloaderCLI](https://github.com/lay295/TwitchDownloader/releases), mets-le dans ton PATH ou dans `bin/`, puis remplace le chemin du MP4 par son URL `https://www.twitch.tv/videos/ID`. Le MP4 peut être réutilisé et le chat est téléchargé s’il est accessible. Pour retrouver la dernière VOD d’une chaîne ou surveiller les prochains lives, suis le [guide d’automatisation](AUTOMATISATION.md#twitch-de-la-chaîne-au-premier-aperçu).

## Après le montage

Valide le MP4 et sa légende avant de programmer une publication. Le [guide PlugKit](AUTOMATISATION.md#plugkit-du-clip-validé-au-calendrier) explique comment créer un brouillon, programmer sur plusieurs comptes et vérifier le statut par destination. Les connexions à Twitch et PlugKit se configurent avec tes propres comptes.

[Provenance du moteur et du média d’exemple](third_party/NOTICE.md)

## Revue éditoriale locale

Après chaque nouveau lot, le clipper génère automatiquement `editorial.md` (à relire) et `editorial.json` (structuré). Aucun compte ni service de clipping externe n'est nécessaire. Si le chat de la VOD est disponible, son activité peut donner un bonus borné aux passages déjà repérés techniquement ; sans chat ou avec trop peu de messages, le classement technique reste inchangé. Le chat n'est pas une prédiction de viralité. Chaque clip reçoit aussi une **note d'autonomie** sur 8 (`scripts/autonomie.py`) : ouverture compréhensible sans le live, fin sur une pensée complète, aucune référence au reste du live (« comme je disais », « le chat »), durée de 20 à 60 s ; « une seule idée » reste à juger au visionnage. Cette note informe la revue, elle ne change ni le classement ni le rendu.

Choisis une catégorie et, si pertinent, le crédit proposé dans les légendes :

```bash
python scripts/clipper.py configurer --categorie gaming --credit "@createur"
```

Catégories : general, gaming, podcast, humour, sport, education, musique, interview. Elles fournissent des consignes de revue éditoriale ; elles ne constituent pas un modèle de détection spécialisé.

Pour refaire la revue d'un lot déjà généré :

```bash
python scripts/editorial.py CHEMIN_DU_LOT --categorie gaming --credit "@createur" --droits a_verifier --spoiler a_verifier
```

Le rapport propose des brouillons de légendes pour TikTok, Instagram, YouTube Shorts, X et Threads, une image candidate de couverture, les signaux du chat et du début du clip, et des alertes de similarité textuelle au sein du lot. Relis les légendes, les premières secondes, les sous-titres, le cadrage et les droits avant tout partage. Les statuts de droits et de spoilers sont des déclarations humaines par lot, pas une certification. Un crédit ne remplace pas une autorisation. Cette étape ne publie jamais automatiquement et ne modifie pas les exports MP4.

Le calendrier éditorial, le suivi des performances réelles, la détection visuelle avancée et le recadrage dynamique restent des évolutions possibles, pas des fonctionnalités annoncées comme terminées.

Tests de la revue : `python -m unittest discover -s tests -p "test_editorial.py"`.
