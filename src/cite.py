"""Citation formats for the publication list: APA 7 and BibTeX text for the
"Cite" button, and a schema.org ScholarlyArticle for each published paper."""
import re
import unicodedata

SITE = "https://arvanitidismichail.com/"
PERSON_ID = SITE + "#person"


def _plain(s):
    return re.sub(r"<[^>]+>", "", s)


def _authors(p):
    """[(surname, initials)] from 'Parrella M, <b>Arvanitidis M</b>, van der Windt DA'."""
    out = []
    for a in _plain(p["authors"]).split(","):
        a = a.strip()
        if not a:
            continue
        parts = a.split()
        if len(parts) > 1 and re.fullmatch(r"[A-Z]{1,4}", parts[-1]):
            out.append((" ".join(parts[:-1]), parts[-1]))
        else:
            out.append((a, ""))
    return out


def _vol(p):
    """(volume, issue, pages) from '2026;141(5):1349–1362' style strings."""
    v = (p.get("vol") or "").split(";", 1)
    rest = v[1].strip() if len(v) == 2 else ""
    m = re.fullmatch(r"([^():]+)(?:\(([^)]+)\))?(?::(.+))?", rest)
    if not m:
        return "", "", ""
    pages = (m.group(3) or "").strip()
    a, _, b = pages.partition("–")
    if b and a == b:          # 'S9–S9' is a single page
        pages = a
    return m.group(1).strip(), (m.group(2) or "").strip(), pages


def _dotted(initials):
    return " ".join(c + "." for c in initials)


def apa(p):
    names = [f"{s}, {_dotted(i)}" if i else s for s, i in _authors(p)]
    if len(names) > 20:
        names = names[:19] + ["... " + names[-1]]
        who = ", ".join(names)
    elif len(names) > 1:
        who = ", ".join(names[:-1]) + ", & " + names[-1]
    else:
        who = names[0]
    vol, iss, pages = _vol(p)
    src = p["journal"]
    if vol:
        src += f", {vol}" + (f"({iss})" if iss else "")
    if pages:
        src += f", {pages}"
    doi = f" https://doi.org/{p['doi']}" if p.get("doi") else ""
    title = p["title"].rstrip(".")
    return f"{who} ({p['year']}). {title}. {src}.{doi}"


def _key(p):
    s = _authors(p)[0][0].split()[-1]
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    w = next((w for w in re.findall(r"[a-z]+", p["title"].lower())
              if w not in {"the", "a", "an", "of", "on", "in", "and", "for"}), "paper")
    return f"{re.sub('[^a-z]', '', s)}{p['year']}{w}"


def bibtex(p):
    vol, iss, pages = _vol(p)
    who = " and ".join(f"{s}, {_dotted(i)}" if i else s for s, i in _authors(p))
    fields = [("author", who), ("title", "{" + p["title"] + "}"), ("journal", p["journal"]),
              ("year", str(p["year"])), ("volume", vol), ("number", iss),
              ("pages", pages.replace("–", "--")), ("doi", p.get("doi") or "")]
    body = ",\n".join(f"  {k} = {{{v}}}" for k, v in fields if v)
    return f"@article{{{_key(p)},\n{body}\n}}"


def article_ld(p):
    vol, iss, pages = _vol(p)
    authors = []
    for s, i in _authors(p):
        if s == "Arvanitidis":
            authors.append({"@id": PERSON_ID})
        else:
            authors.append({"@type": "Person", "name": f"{s} {i}".strip()})
    d = {
        "@type": "ScholarlyArticle",
        "name": p["title"],
        "author": authors,
        "datePublished": str(p["year"]),
        "isPartOf": {"@type": "Periodical", "name": p["journal"]},
        "inLanguage": "en",
    }
    if len(p["title"]) <= 110:
        d["headline"] = p["title"]
    if p.get("doi"):
        d["url"] = d["sameAs"] = f"https://doi.org/{p['doi']}"
        d["identifier"] = {"@type": "PropertyValue", "propertyID": "DOI", "value": p["doi"]}
    if vol:
        d["volumeNumber"] = vol
    if iss:
        d["issueNumber"] = iss
    if pages:
        d["pagination"] = pages
    return d
