"""Zone sûre, coupes calées sur la parole, blancs resserrés et sous-titres mot à mot."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("clipping", ROOT / "scripts/clipping.py")
clipping = importlib.util.module_from_spec(spec)
spec.loader.exec_module(clipping)


def mots(*items):
    return [{"w": w, "s": s, "e": e} for w, s, e in items]


def styles(ass: str) -> dict:
    noms = None
    result = {}
    for line in ass.splitlines():
        if line.startswith("Format:") and noms is None and "Fontname" in line:
            noms = [x.strip() for x in line[7:].split(",")]
        elif line.startswith("Style:"):
            valeurs = [x.strip() for x in line[6:].split(",")]
            result[valeurs[0]] = dict(zip(noms, valeurs))
    return result


class ZoneSureTests(unittest.TestCase):
    def ecrire(self, **clip):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp) / "short-01"
            infos = clipping.ecrire_sous_titres(base, {"debut": 0, "fin": 5, **clip},
                                                [{"debut": 0, "fin": 1, "texte": "Salut",
                                                  "mots": [{"w": "Salut", "s": 0, "e": .5}]}])
            return base.with_suffix(".ass").read_text(encoding="utf-8"), infos

    def test_titre_et_sous_titres_dans_la_zone_sure(self):
        ass, _ = self.ecrire(bandeau="Il commande pour 70 €")
        s = styles(ass)
        for nom in ("Mots", "Bandeau"):
            self.assertEqual(int(s[nom]["MarginL"]), 120)
            self.assertEqual(int(s[nom]["MarginR"]), 1080 - 888)
        # Bandeau aligné en haut : le fond (contour de 8) commence à y = 300.
        self.assertEqual(s["Bandeau"]["Alignment"], "8")
        self.assertEqual(int(s["Bandeau"]["MarginV"]) - int(s["Bandeau"]["Outline"]), 300)
        # Sous-titres alignés en bas : bas de ligne à y = 1190, donc au-dessus de y = 1248.
        bas = 1920 - int(s["Mots"]["MarginV"])
        self.assertLessEqual(bas, 1248)
        self.assertGreater(bas - int(s["Mots"]["Fontsize"]) * 1.2, 288)

    def test_titre_en_bas_reste_dans_la_zone(self):
        ass, _ = self.ecrire(bandeau="Il paie 700 €", position_titre="bas")
        s = styles(ass)
        self.assertEqual(1920 - int(s["Bandeau"]["MarginV"]) + int(s["Bandeau"]["Outline"]), 1248)
        self.assertGreater(int(s["Mots"]["MarginV"]), int(s["Bandeau"]["MarginV"]))

    def test_titre_coupe_en_deux_lignes(self):
        ass, infos = self.ecrire(bandeau="Il commande pour 70 euros et il paie 700")
        self.assertEqual(infos["titre_lignes"], 2)
        self.assertFalse(infos["titre_trop_long"])
        dialogue = [l for l in ass.splitlines() if ",Bandeau," in l][0]
        self.assertIn("\\N", dialogue)
        _, infos = self.ecrire(bandeau="Un titre beaucoup trop long qui ne tiendra jamais sur deux lignes de trente-deux")
        self.assertTrue(infos["titre_trop_long"])

    def test_police_choisie_et_nom_dangereux_refuse(self):
        ass, _ = self.ecrire(police_titre="Baloo 2", police_sous_titres="Bangers")
        s = styles(ass)
        self.assertEqual(s["Bandeau"]["Fontname"], "Baloo 2")
        self.assertEqual(s["Mots"]["Fontname"], "Bangers")
        for nom in ("Arial,64", "Arial\nStyle", ""):
            with self.subTest(nom=nom), self.assertRaises(ValueError):
                self.ecrire(police_titre=nom)


class SousTitresTests(unittest.TestCase):
    def test_ponctuation_retiree_sauf_question_et_exclamation(self):
        entries = clipping.sous_titres({"debut": 0, "fin": 6}, mots(("Bon,", 0, .3), ("alors.", .4, .8),
                                       ("Tu", 2, 2.2), ("viens", 2.3, 2.6), ("?", 2.6, 2.7), ("Oui…", 3, 3.4), ("Génial !", 4, 4.6)))
        textes = [e["texte"] for e in entries]
        self.assertTrue(all("," not in t and "." not in t and "…" not in t for t in textes))
        self.assertIn("?", " ".join(textes))
        self.assertIn("Génial !", textes)

    def test_un_paquet_ne_traverse_pas_une_fin_de_phrase(self):
        entries = clipping.sous_titres({"debut": 0, "fin": 3}, mots(("Il", 0, .2), ("paie.", .25, .5), ("Elle", .55, .8), ("rit", .85, 1)))
        self.assertEqual([e["texte"] for e in entries], ["Il paie", "Elle rit"])

    def test_mot_prononce_en_couleur(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp) / "short-01"
            entries = clipping.sous_titres({"debut": 0, "fin": 2}, mots(("Il", 0, .3), ("paie", .4, .7), ("700", .8, 1.2)))
            clipping.ecrire_sous_titres(base, {"debut": 0, "fin": 2, "couleur_mot": "#FFD84D"}, entries)
            lignes = [l for l in base.with_suffix(".ass").read_text(encoding="utf-8").splitlines() if ",Mots," in l and l.startswith("Dialogue")]
            self.assertEqual(len(lignes), 3)
            self.assertIn("{\\1c&H4DD8FF&}paie{\\r}", lignes[1])
            # Sans couleur de mot : une seule ligne par paquet, comme avant.
            clipping.ecrire_sous_titres(base, {"debut": 0, "fin": 2, "couleur_mot": ""}, entries)
            lignes = [l for l in base.with_suffix(".ass").read_text(encoding="utf-8").splitlines() if ",Mots," in l and l.startswith("Dialogue")]
            self.assertEqual(len(lignes), 1)

    def test_temps_decales_apres_un_blanc_retire(self):
        entries = clipping.sous_titres({"debut": 10, "fin": 16}, mots(("Avant", 10.1, 10.5), ("après", 14.2, 14.6)),
                                       [(0, 1.2), (3.8, 6)])
        self.assertAlmostEqual(entries[1]["debut"], 14.2 - 10 - 2.6, places=3)


class BornesTests(unittest.TestCase):
    PAROLE = mots(("Bon", 0, .3), ("les", .35, .5), ("gars.", .55, .9), ("Le", 2, 2.2), ("serveur", 2.25, 2.7),
                  ("arrive.", 2.75, 3.3), ("Il", 3.6, 3.8), ("paie", 3.85, 4.2), ("700", 4.3, 4.9), ("euros.", 5, 5.6), ("Puis", 6.5, 6.8))

    def test_ne_coupe_jamais_un_mot(self):
        clip = clipping.ajuster_bornes({"debut": 2.4, "fin": 4.5}, self.PAROLE, 60)
        self.assertLessEqual(clip["debut"], 2.25)       # « serveur » entier
        self.assertGreater(clip["debut"], .9)            # sans la phrase d'avant
        self.assertAlmostEqual(clip["fin"], 5.6 + .25)    # fin de phrase la plus proche, plus un quart de seconde
        self.assertEqual(clip["bornes_demandees"], [2.4, 4.5])

    def test_blanc_initial_court_retire_action_longue_gardee(self):
        self.assertAlmostEqual(clipping.ajuster_bornes({"debut": 1.2, "fin": 3.4}, self.PAROLE, 60)["debut"], 2 - .15)
        clip = clipping.ajuster_bornes({"debut": 0, "fin": 10}, mots(("Ouah", 6, 6.5)), 60)
        self.assertEqual(clip["debut"], 0)                # 6 s d'action sans parole : on ne touche pas au début

    def test_bornes_exactes_et_sous_titres_corriges_respectes(self):
        for extra in ({"bornes_exactes": True}, {"sous_titres": []}):
            clip = {"debut": 2.4, "fin": 4.5, **extra}
            self.assertIs(clipping.ajuster_bornes(clip, self.PAROLE, 60), clip)

    def test_pas_de_chevauchement_apres_calage(self):
        clips = clipping.caler([{"debut": 2.4, "fin": 4.5}, {"debut": 5.3, "fin": 7}], self.PAROLE, 60)
        self.assertLessEqual(clips[0]["fin"], clips[1]["debut"])


class SegmentsTests(unittest.TestCase):
    def test_blanc_long_sans_parole_ramene_a_un_tiers(self):
        segments = clipping.segments_gardes({"debut": 0, "fin": 10}, mots(("un", 1, 1.5), ("deux", 5, 5.5)), [(2, 4.5)])
        self.assertEqual(len(segments), 2)
        garde = segments[1][0] - segments[0][1]
        self.assertAlmostEqual(4.5 - 2 - garde, clipping.SILENCE_GARDE, places=2)

    def test_blanc_avec_parole_ou_court_garde(self):
        clip = {"debut": 0, "fin": 10}
        self.assertEqual(len(clipping.segments_gardes(clip, mots(("chut", 3, 3.4)), [(2, 4.5)])), 1)
        self.assertEqual(len(clipping.segments_gardes(clip, [], [(2, 2.6)])), 1)
        self.assertEqual(len(clipping.segments_gardes({**clip, "resserrer_silences": False}, [], [(2, 4.5)])), 1)


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg requis pour les rendus")
class RenduTests(unittest.TestCase):
    def test_blanc_retire_et_duree_du_fichier(self):
        with tempfile.TemporaryDirectory(prefix="clipper-zone-") as temp:
            root = Path(temp)
            video = root / "blanc.mp4"
            # 1 s de son, 2 s de silence, 1 s de son.
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=30:duration=4",
                            "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=4",
                            "-af", "volume='if(between(t,1,3),0,1)':eval=frame", "-c:a", "aac",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(video)], check=True, capture_output=True)
            transcription = root / "mots.json"
            clipping.ecrire_json(transcription, {"langue": "fr", "mots": mots(("Un", .1, .5), ("deux", .55, .9), ("trois", 3.1, 3.6))})
            dossier = root / "travail"
            clipping.analyser(video, dossier, 1, 4, transcription, False, False, 0)
            choix = dossier / "choix.json"
            clipping.ecrire_json(choix, {"source": clipping.lire_json(dossier / "analyse.json")["source"],
                                         "clips": [{"debut": 0, "fin": 4, "titre": "Test", "bandeau": "Test"}]})
            rapport = clipping.rendre(video, dossier, choix, "auto", False, False)
            clip = rapport["clips"][0]
            self.assertEqual(clip["blancs_resserres"], 1)
            self.assertGreater(clip["secondes_retirees"], 1.5)
            self.assertAlmostEqual(clip["duree"], 4 - clip["secondes_retirees"], delta=.15)
            self.assertEqual(clip["zone_sure"], {"gauche": 120, "droite": 888, "haut": 288, "bas": 1248})


if __name__ == "__main__":
    unittest.main()
