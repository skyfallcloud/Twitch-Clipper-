"""Note d'autonomie d'un extrait : tient-il seul, sans le reste du live ?

Version autonome de la grille du skill global `video-courte` (scripts/extraits.py), elle-même adaptée du pack
short-video de Vincent Ventalon (MIT). Quatre critères mesurés, 0 à 2 chacun (/8) ; « une seule idée » reste au
jugement humain. Information pour la revue : ne change ni le classement ni le rendu des clips.
"""
from __future__ import annotations

import re

DEBUT_FAIBLE = re.compile(
    r"^(donc|et|mais|alors|ou|non|oui|ouais|nan|tu vois|exactement|grave|d'accord|ça|ca|cela|il|elle|ils|elles|lui|eux"
    r"|celui|celle|ceux|cette|voilà|voila|du coup|en fait|bref|parce que|puisque|comme je disais|so|and|but|because|it|he|she|they)\b",
    re.I)
FIN_FAIBLE = re.compile(r"\b(et|mais|donc|parce que|puis|ou|alors|genre|enfin|que|qui|de|des|le|la|les|un|une|and|but|so|because)\W*$", re.I)
REFERENCE = re.compile(
    r"comme je (le )?disais|comme on (l'a )?vu|tout à l'heure|plus tôt|dans cette vidéo|notre invité|la suite|on en reparle|"
    r"je l'ai dit|vous l'avez vu|dans le chat|le chat|au début du live|as i said|earlier|in this video", re.I)


def noter(mots: list[dict], debut: float, fin: float) -> dict:
    """mots : [{"s": début, "e": fin?, "w" ou "mot": texte}] ; renvoie notes, total /8 et raisons."""
    dedans = [m for m in mots if debut - 0.05 <= m["s"] < fin]
    texte = re.sub(r"\s+", " ", " ".join((m.get("mot") or m.get("w") or "").strip() for m in dedans)).strip()
    notes, raisons = {}, []
    if not texte:
        notes["ouverture"] = 0
        raisons.append("pas de parole transcrite")
    elif DEBUT_FAIBLE.match(texte):
        notes["ouverture"] = 0
        raisons.append(f"commence par « {texte.split()[0]} » : dépend de ce qui précède")
    else:
        notes["ouverture"] = 2
    apres = next((m["s"] for m in mots if m["s"] >= fin - 0.01), None)
    dernier = dedans[-1].get("e", dedans[-1]["s"]) if dedans else fin
    if re.search(r"[.!?…]\s*$", texte) or (apres is not None and apres - dernier >= 0.7 and not FIN_FAIBLE.search(texte)):
        notes["fin"] = 2
    elif FIN_FAIBLE.search(texte):
        notes["fin"] = 0
        raisons.append("finit sur un mot de liaison : pensée coupée")
    else:
        notes["fin"] = 1
        raisons.append("fin à vérifier à l'écoute")
    ref = REFERENCE.search(texte)
    notes["sans_reference"] = 0 if ref else 2
    if ref:
        raisons.append(f"renvoie au live : « {ref.group(0)} »")
    duree = fin - debut
    notes["duree"] = 2 if 20 <= duree <= 60 else 1 if 15 <= duree <= 75 else 0
    if notes["duree"] < 2:
        raisons.append(f"{duree:.0f} s (idéal 20 à 60 s)")
    return {"notes": notes, "total_sur_8": sum(notes.values()), "une_idee": "à juger", "raisons": raisons}
