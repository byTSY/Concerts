"""Garde-fou des grandes sources (version 1.17.0) : source vide ou presque, reprise des concerts
de la dernière lecture normale, alerte à l'admin, fin de la reprise après MAX_DAYS."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src import history, notify, sourceguard


def offi(sid, day="2026-12-20"):
    return {"source": "Offi", "source_id": sid, "title": f"Concert {sid}", "date": day, "time": "20:00",
            "venue": "Salle", "url": f"https://offi/{sid}", "artists": [], "title_only": True}


BASE = {"baseline_date": "2026-10-01", "concerts": [
    {"id": "c1", "title": "Un", "date": "2026-12-20", "time": "20:00", "venue": "Salle", "genre": "Jazz",
     "price": "10 €", "links": [{"source": "Offi", "url": "https://offi/1"}], "first_seen": "2026-10-01",
     "baseline": True, "last_seen": "2026-11-30", "source_keys": ["Offi:1-2026-12-20T20:00"]},
    # vu par Ticketmaster et Offi : la fiche Offi est rebâtie, le dédoublonnage la fusionnera
    {"id": "c2", "title": "Deux", "date": "2026-12-21", "time": "21:00", "venue": "Salle", "genre": None,
     "price": None, "links": [{"source": "Ticketmaster", "url": "https://tm/2"}, {"source": "Offi", "url": "https://offi/2"}],
     "first_seen": "2026-10-01", "baseline": True, "last_seen": "2026-12-07",
     "source_keys": ["Offi:2-2026-12-21T21:00", "Ticketmaster:tm2"]},
    # passé : écarté
    {"id": "c3", "title": "Trois", "date": "2026-12-01", "time": None, "venue": "Salle", "links": [],
     "first_seen": "2026-10-01", "baseline": True, "last_seen": "2026-11-30", "source_keys": ["Offi:3-2026-12-01T20:00"]},
    # déjà absent de la lecture normale (last_seen antérieur) : écarté
    {"id": "c4", "title": "Quatre", "date": "2026-12-22", "time": None, "venue": "Salle", "links": [],
     "first_seen": "2026-10-01", "baseline": True, "last_seen": "2026-11-23", "source_keys": ["Offi:4-2026-12-22T20:00"]},
    # autre source seulement : écarté
    {"id": "c5", "title": "Cinq", "date": "2026-12-22", "time": None, "venue": "Salle", "links": [],
     "first_seen": "2026-10-01", "baseline": True, "last_seen": "2026-12-07", "source_keys": ["Dice:d5"]},
]}


class Guard(unittest.TestCase):
    def setUp(self):
        tmp = Path(tempfile.mkdtemp())
        self.health, self.base = tmp / "health.json", tmp / "concerts.json"
        self.base.write_text(json.dumps(BASE), encoding="utf-8")
        self.p1 = mock.patch.object(sourceguard, "PATH", self.health)
        self.p2 = mock.patch.object(history, "PATH", self.base)
        self.p1.start(), self.p2.start()

    def tearDown(self):
        self.p1.stop(), self.p2.stop()

    def set_health(self, **kw):
        self.health.write_text(json.dumps(kw), encoding="utf-8")

    def saved(self):
        return json.loads(self.health.read_text(encoding="utf-8"))

    def test_first_run_records_volume(self):
        events = [offi(str(i)) for i in range(300)]
        out, alerts = sourceguard.apply(events, {"Offi": "300 événements"}, today="2026-12-14")
        self.assertEqual((len(out), alerts), (300, []))
        self.assertEqual(self.saved()["Offi"], {"count": 300, "date": "2026-12-14"})

    def test_normal_week_updates_volume(self):
        self.set_health(Offi={"count": 2840, "date": "2026-11-30"})
        events = [offi(str(i)) for i in range(2500)]
        out, alerts = sourceguard.apply(events, {"Offi": "2500 événements"}, today="2026-12-14")
        self.assertEqual((len(out), alerts), (2500, []))
        self.assertEqual(self.saved()["Offi"], {"count": 2500, "date": "2026-12-14"})

    def test_empty_source_restored_and_alert(self):
        self.set_health(Offi={"count": 2840, "date": "2026-11-30"})
        status = {"Offi": "0 événements"}
        out, alerts = sourceguard.apply([], status, today="2026-12-14")
        self.assertEqual(sorted(e["source_id"] for e in out), ["1-2026-12-20T20:00", "2-2026-12-21T21:00"])
        first = next(e for e in out if e["source_id"].startswith("1-"))
        self.assertEqual((first["url"], first["genre"], first["title_only"]), ("https://offi/1", "Jazz", True))
        self.assertIn("source en panne : 2 repris de la lecture du 2026-11-30", status["Offi"])
        self.assertEqual(len(alerts), 1)
        self.assertEqual(alerts[0]["kind"], "source_down")
        self.assertEqual(alerts[0]["payload"], {"source": "Offi", "count": 0, "usual": 2840, "since": "2026-11-30", "restored": 2})
        self.assertEqual(self.saved()["Offi"], {"count": 2840, "date": "2026-11-30"})  # volume normal gardé

    def test_partial_read_not_duplicated(self):
        self.set_health(Offi={"count": 2840, "date": "2026-11-30"})
        out, _ = sourceguard.apply([offi("1-2026-12-20T20:00")], {"Offi": "1 événements"}, today="2026-12-14")
        self.assertEqual(sorted(e["source_id"] for e in out), ["1-2026-12-20T20:00", "2-2026-12-21T21:00"])

    def test_seen_by_another_source_not_restored(self):
        self.set_health(Offi={"count": 2840, "date": "2026-11-30"})
        tm = {"source": "Ticketmaster", "source_id": "tm2", "title": "DEUX - TOUR", "date": "2026-12-21",
              "venue": "Salle", "artists": ["Deux"], "title_only": False}
        out, _ = sourceguard.apply([tm], {"Offi": "0 événements"}, today="2026-12-14")
        self.assertEqual([e["source_id"] for e in out if e["source"] == "Offi"], ["1-2026-12-20T20:00"])

    def test_artists_restored_when_stored(self):
        base = json.loads(self.base.read_text(encoding="utf-8"))
        base["concerts"][0]["artists"] = ["Un"]
        self.base.write_text(json.dumps(base), encoding="utf-8")
        self.set_health(Offi={"count": 2840, "date": "2026-11-30"})
        out, _ = sourceguard.apply([], {"Offi": "0 événements"}, today="2026-12-14")
        first = next(e for e in out if e["source_id"].startswith("1-"))
        self.assertEqual((first["artists"], first["title_only"]), (["Un"], False))

    def test_failed_source_also_guarded(self):
        self.set_health(Offi={"count": 2840, "date": "2026-11-30"})
        out, alerts = sourceguard.apply([], {"Offi": "échec"}, today="2026-12-14")
        self.assertEqual((len(out), len(alerts)), (2, 1))

    def test_ignored_and_small_sources(self):
        self.set_health(Ticketmaster={"count": 1460, "date": "2026-12-07"}, Dice={"count": 150, "date": "2026-12-07"})
        out, alerts = sourceguard.apply([], {"Ticketmaster": "ignorée (clé absente)", "Dice": "0 événements"},
                                        today="2026-12-14")
        self.assertEqual((out, alerts), ([], []))
        self.assertEqual(self.saved()["Ticketmaster"], {"count": 1460, "date": "2026-12-07"})

    def test_long_outage_resets(self):
        self.set_health(Offi={"count": 2840, "date": "2026-10-01"})
        status = {"Offi": "0 événements"}
        out, alerts = sourceguard.apply([], status, today="2026-12-14")
        self.assertEqual(out, [])
        self.assertEqual(status["Offi"], "0 événements")
        self.assertEqual(alerts[0]["kind"], "source_reset")
        self.assertEqual(self.saved()["Offi"], {"count": 0, "date": "2026-12-14"})


class Messages(unittest.TestCase):
    def render(self, kind, payload):
        row = {"kind": kind, "payload": json.dumps(payload), "user_id": None, "to_admin": 1}
        return notify.render(row, None, "https://site")

    def test_source_down(self):
        subject, text = self.render("source_down", {"source": "Offi", "count": 0, "usual": 2840,
                                                     "since": "2026-11-30", "restored": 1527})
        self.assertEqual(subject, "Source en panne : Offi")
        self.assertIn("1527 concerts", text)
        self.assertIn("le 2026-11-30", text)

    def test_source_reset(self):
        subject, _ = self.render("source_reset", {"source": "Offi", "count": 0, "usual": 2840, "since": "2026-10-01"})
        self.assertEqual(subject, "Source toujours en panne : Offi")


if __name__ == "__main__":
    unittest.main()
