# -*- coding: utf-8 -*-
"""MasterWork: Local TF-IDF Smart Scanner for plot, tagline, tags, genres, and directors."""
import json
import math
import os
import re
import time
import urllib.parse

import xbmc
import xbmcvfs

DATA_DIR = xbmcvfs.translatePath("special://profile/addon_data/skin.master.work/")
INDEX_PATH = os.path.join(DATA_DIR, "keyword_index.json")

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "from", "they", "have", "were", "been", "their",
    "when", "where", "which", "while", "into", "after", "before", "about", "through", "between",
    "under", "over", "again", "further", "then", "once", "here", "there", "all", "any", "both",
    "each", "few", "more", "most", "other", "some", "such", "only", "own", "same", "than", "too",
    "very", "can", "will", "just", "should", "now", "his", "her", "him", "she", "who", "whom",
    "whose", "what", "are", "was", "has", "had", "does", "did", "doing", "would", "could", "might",
    "must", "shall", "being", "having", "out", "off", "down", "upon", "against", "among", "during",
    "without", "within", "along", "following", "across", "behind", "beyond", "plus", "except",
    "but", "yet", "nor", "not", "also", "even", "still", "back", "way", "new", "old", "one", "two",
    "three", "first", "last", "long", "great", "little", "own", "other", "right", "big", "high",
    "different", "small", "large", "next", "early", "young", "important", "public", "bad", "good",
    "best", "better", "life", "world", "man", "woman", "men", "women", "people", "time", "year",
    "years", "day", "days", "story", "film", "movie", "series", "season", "episode", "finds",
    "find", "must", "tries", "takes", "makes", "gets", "goes", "comes", "becomes", "begins",
    # Dutch stopwords
    "een", "het", "van", "dat", "die", "voor", "met", "zijn", "niet", "aan", "ook", "als", "maar",
    "omdat", "door", "over", "naar", "uit", "bij", "nog", "wel", "geen", "meer", "hun", "zij",
    "hij", "haar", "hem", "ons", "onze", "jullie", "deze", "dit", "waar", "wanneer", "hoe",
}

TOKEN_RX = re.compile(r"[a-zA-Z0-9\u00C0-\u017F]{3,}")


def _rpc(method, params):
    raw = xbmc.executeJSONRPC(json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}))
    return (json.loads(raw) or {}).get("result") or {}


def _tokenize(text):
    if not text:
        return []
    out = []
    for tok in TOKEN_RX.findall(str(text).lower()):
        if tok.isdigit() or tok in STOPWORDS:
            continue
        out.append(tok)
    return out


def _extract_weighted_terms(item):
    weights = {}
    for tag in (item.get("tag") or []):
        clean = str(tag).strip().lower()
        if clean and not clean.startswith("composer:"):
            weights[f"tag:{clean}"] = weights.get(f"tag:{clean}", 0.0) + 3.2
            for tok in _tokenize(clean):
                weights[tok] = weights.get(tok, 0.0) + 2.5
    for g in (item.get("genre") or []):
        clean = str(g).strip().lower()
        if clean:
            weights[f"genre:{clean}"] = weights.get(f"genre:{clean}", 0.0) + 2.4
    for d in (item.get("director") or []):
        clean = str(d).strip().lower()
        if clean:
            weights[f"dir:{clean}"] = weights.get(f"dir:{clean}", 0.0) + 2.6
    for tok in _tokenize(item.get("tagline") or ""):
        weights[tok] = weights.get(tok, 0.0) + 2.0
    for tok in _tokenize(item.get("plot") or ""):
        weights[tok] = weights.get(tok, 0.0) + 1.0
    return weights


def _clean_art(art_dict):
    out = {}
    for k, v in (art_dict or {}).items():
        if isinstance(v, str) and v:
            out[k] = urllib.parse.unquote(v[8:-1]) if v.startswith("image://") else v
    return out


def build_index(force=False):
    """Build or incrementally refresh local TF-IDF keyword index for movies and TV shows."""
    os.makedirs(DATA_DIR, exist_ok=True)
    m_res = _rpc("VideoLibrary.GetMovies", {
        "properties": ["title", "year", "plot", "tagline", "tag", "genre", "director", "rating", "playcount", "dateadded", "uniqueid", "art", "file"]
    })
    t_res = _rpc("VideoLibrary.GetTVShows", {
        "properties": ["title", "year", "plot", "tag", "genre", "rating", "playcount", "dateadded", "uniqueid", "art", "file"]
    })
    movies = m_res.get("movies") or []
    tvshows = t_res.get("tvshows") or []

    max_added = ""
    for row in movies + tvshows:
        da = str(row.get("dateadded") or "")
        if da > max_added:
            max_added = da
    sig = f"{len(movies)}:{len(tvshows)}:{max_added}"

    if not force and os.path.isfile(INDEX_PATH):
        try:
            with open(INDEX_PATH, "r", encoding="utf-8") as fh:
                existing = json.load(fh)
            if existing.get("sig") == sig and existing.get("docs"):
                return existing
        except Exception:
            pass

    raw_docs = []
    df = {}
    for kind, rows in (("movie", movies), ("tvshow", tvshows)):
        id_key = "movieid" if kind == "movie" else "tvshowid"
        for it in rows:
            dbid = int(it.get(id_key) or 0)
            if dbid <= 0:
                continue
            tf = _extract_weighted_terms(it)
            if not tf:
                continue
            for term in tf:
                df[term] = df.get(term, 0) + 1
            uids = it.get("uniqueid") or {}
            raw_docs.append({
                "key": f"{kind}:{dbid}",
                "kind": kind,
                "dbid": dbid,
                "title": (it.get("title") or "").strip(),
                "year": int(it.get("year") or 0),
                "rating": round(float(it.get("rating") or 0.0), 1),
                "playcount": int(it.get("playcount") or 0),
                "tmdb": str(uids.get("tmdb") or "").strip(),
                "imdb": str(uids.get("imdb") or "").strip(),
                "art": _clean_art(it.get("art")),
                "tf": tf,
            })

    total_docs = max(1, len(raw_docs))
    idf = {term: math.log((total_docs + 1.0) / (freq + 1.0)) + 1.0 for term, freq in df.items()}

    docs = {}
    for d in raw_docs:
        vec = {}
        norm_sq = 0.0
        for term, w in d["tf"].items():
            score = w * idf.get(term, 1.0)
            vec[term] = round(score, 4)
            norm_sq += score * score
        # Keep top 45 weighted terms per item so index stays compact and ultra-fast
        top_terms = dict(sorted(vec.items(), key=lambda kv: -kv[1])[:45])
        d["vec"] = top_terms
        d["norm"] = round(math.sqrt(norm_sq) or 1.0, 4)
        del d["tf"]
        docs[d["key"]] = d

    payload = {"sig": sig, "built": int(time.time()), "docs": docs}
    try:
        with open(INDEX_PATH, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)
    except Exception:
        pass
    return payload


def load_index():
    if os.path.isfile(INDEX_PATH):
        try:
            with open(INDEX_PATH, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if data.get("docs"):
                return data
        except Exception:
            pass
    return build_index(force=True)


def similar_local(kind, dbid=0, tmdb_id="", title="", year=0, limit=24, unwatched_only=False):
    """Return top locally-owned similar items ranked by TF-IDF plot/tagline/tag/genre similarity."""
    idx = load_index()
    docs = idx.get("docs") or {}
    if not docs:
        return []

    target = None
    if dbid and int(dbid) > 0:
        target = docs.get(f"{kind}:{int(dbid)}")
    if target is None and tmdb_id:
        for d in docs.values():
            if d["kind"] == kind and d.get("tmdb") == str(tmdb_id):
                target = d
                break
    if target is None and title:
        low = title.strip().lower()
        for d in docs.values():
            if d["kind"] == kind and d.get("title", "").lower() == low and (not year or d.get("year") == int(year)):
                target = d
                break
    if target is None:
        return []

    t_vec = target.get("vec") or {}
    t_norm = float(target.get("norm") or 1.0)
    scored = []
    for k, d in docs.items():
        if k == target["key"] or d["kind"] != kind:
            continue
        if unwatched_only and int(d.get("playcount") or 0) > 0:
            continue
        d_vec = d.get("vec") or {}
        dot = 0.0
        for term, tw in t_vec.items():
            dw = d_vec.get(term)
            if dw:
                dot += tw * dw
        if dot <= 0:
            continue
        sim = dot / (t_norm * float(d.get("norm") or 1.0))
        scored.append((sim, d))

    scored.sort(key=lambda pair: (-pair[0], -pair[1].get("rating", 0.0)))
    return [d for _s, d in scored[:limit]]


if __name__ == "__main__":
    res = build_index(force="--force" in sys.argv)
    xbmc.log(f"[skin.master.work] smart_scanner: indexed {len(res.get('docs') or {})} local titles", xbmc.LOGINFO)
