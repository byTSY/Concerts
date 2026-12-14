"""Garde-fou des grandes sources (version 1.17.0).

Le 7 décembre 2026, Offi a rendu une page vide à notre lecture : 0 concert au lieu de c. 2 850,
et le site est passé de 4 494 à 2 306 concerts sans alerte. Désormais, quand une grande source
rend moins de 30 % de son dernier volume normal, ses concerts de la dernière lecture réussie
sont repris de la base des concerts (data/concerts.json) et l'admin reçoit un e-mail.

Volume normal : data/cache/source_health.json, {source: {"count": n, "date": "AAAA-MM-JJ"}},
mis à jour à chaque lecture normale. Les concerts repris sont ceux de la base encore vus par la
source lors de sa dernière lecture normale (last_seen à cette date ou après), à venir, et
absents cette semaine des autres sources. Ils passent ensuite par le dédoublonnage comme une
lecture ordinaire. Limite connue : un concert annulé pendant la panne reste affiché.

Au-delà de MAX_DAYS de panne, la reprise s'arrête : le nouveau volume devient le volume normal
(une source peut aussi rétrécir pour de bon) et l'admin est prévenu une dernière fois.
"""
from collections import Counter
from datetime import date

from . import history
from .util import CACHE, load_json, log, save_json, today_iso

PATH = CACHE / "source_health.json"
GUARDED = ("Ticketmaster", "Que faire à Paris", "Offi", "Dice")
MIN_USUAL = 200    # volume normal sous lequel la source n'est pas surveillée
DROP_RATIO = 0.3   # moins de 30 % du volume normal : source considérée en panne
MAX_DAYS = 42      # durée maximale de reprise des concerts d'une source en panne


def _restore(label, base, since, today, present, live_keys):
    """Événements de la source label rebâtis depuis la base des concerts. Une fiche déjà vue cette
    semaine par une autre source n'est pas reprise : le concert est affiché, et la copie, au titre
    de la fiche fusionnée et sans artistes, ne serait pas reconnue comme le même concert."""
    prefix = f"{label}:"
    out = []
    for c in base.get("concerts", []):
        if c.get("date", "") < today or (c.get("last_seen") or "") < since:
            continue
        if live_keys & set(c.get("source_keys", [])):
            continue
        url = next((link.get("url") for link in c.get("links") or [] if link.get("source") == label), None)
        for key in c.get("source_keys", []):
            sid = key[len(prefix):] if key.startswith(prefix) else None
            if not sid or sid in present:
                continue
            present.add(sid)
            out.append({
                "source": label,
                "source_id": sid,
                "title": c.get("title"),
                "date": c["date"],
                "time": c.get("time"),
                "venue": c.get("venue"),
                "url": url,
                "price": c.get("price"),
                "genre": c.get("genre"),
                "artists": c.get("artists") or [],
                "title_only": not c.get("artists"),
            })
    return out


def apply(events, status, today=None):
    """Contrôle le volume de chaque grande source et reprend les concerts d'une source en panne.

    events : événements bruts des sources ; status : état des sources (modifié en place).
    Renvoie (événements, alertes) ; une alerte est un dict pour notify.queue (« source_down »
    ou « source_reset »)."""
    today = today or today_iso()
    health = load_json(PATH, {})
    base = load_json(history.PATH, None) or {}
    counts = Counter(ev.get("source") for ev in events)
    out, alerts = list(events), []

    for label in GUARDED:
        if label not in status or str(status[label]).startswith("ignorée"):
            continue  # source non interrogée (clé absente) : rien à comparer
        n = counts.get(label, 0)
        usual = health.get(label)
        if not usual or usual["count"] < MIN_USUAL or n >= usual["count"] * DROP_RATIO:
            health[label] = {"count": n, "date": today}
            continue

        days = (date.fromisoformat(today) - date.fromisoformat(usual["date"])).days
        payload = {"source": label, "count": n, "usual": usual["count"], "since": usual["date"]}
        if days > MAX_DAYS:
            health[label] = {"count": n, "date": today}
            log(f"  {label} : {n} concerts depuis plus de {MAX_DAYS} jours, nouveau volume normal")
            alerts.append({"kind": "source_reset", "payload": payload, "dedupe": f"source_reset:{label}:{today}"})
            continue

        present = {ev.get("source_id") for ev in events if ev.get("source") == label}
        live_keys = {f"{ev.get('source')}:{ev.get('source_id') or ev.get('url') or ''}" for ev in events}
        restored = _restore(label, base, usual["date"], today, present, live_keys)
        out += restored
        status[label] = (f"{n} événements (source en panne : {len(restored)} repris de la lecture "
                         f"du {usual['date']})")
        log(f"  {label} : {n} concerts au lieu de c. {usual['count']} : source en panne, "
            f"{len(restored)} concerts repris de la lecture du {usual['date']}")
        alerts.append({"kind": "source_down", "payload": {**payload, "restored": len(restored)},
                       "dedupe": f"source_down:{label}:{today}"})

    save_json(PATH, health)
    return out, alerts

