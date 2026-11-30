import re
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
}

NAME2ISO = {
    "united states": "us", "united kingdom": "gb", "canada": "ca", "australia": "au",
    "new zealand": "nz", "germany": "de", "france": "fr", "netherlands": "nl",
    "belgium": "be", "spain": "es", "portugal": "pt", "italy": "it", "switzerland": "ch",
    "austria": "at", "sweden": "se", "norway": "no", "denmark": "dk", "finland": "fi",
    "ireland": "ie", "iceland": "is", "poland": "pl", "czech republic": "cz", "czechia": "cz",
    "slovakia": "sk", "slovenia": "si", "croatia": "hr", "serbia": "rs", "romania": "ro",
    "bulgaria": "bg", "greece": "gr", "hungary": "hu", "russia": "ru", "ukraine": "ua",
    "belarus": "by", "lithuania": "lt", "latvia": "lv", "estonia": "ee", "moldova": "md",
    "turkey": "tr", "israel": "il", "india": "in", "pakistan": "pk", "indonesia": "id",
    "philippines": "ph", "malaysia": "my", "singapore": "sg", "thailand": "th",
    "vietnam": "vn", "cambodia": "kh", "china": "cn", "hong kong": "hk", "japan": "jp",
    "south korea": "kr", "taiwan": "tw", "brazil": "br", "mexico": "mx", "argentina": "ar",
    "chile": "cl", "colombia": "co", "peru": "pe", "venezuela": "ve", "ecuador": "ec",
    "bolivia": "bo", "paraguay": "py", "uruguay": "uy", "nigeria": "ng", "ghana": "gh",
    "kenya": "ke", "south africa": "za", "egypt": "eg", "morocco": "ma", "algeria": "dz",
    "tunisia": "tn", "saudi arabia": "sa", "united arab emirates": "ae", "qatar": "qa",
    "kuwait": "kw", "oman": "om", "iraq": "iq", "iran": "ir", "kazakhstan": "kz",
    "uzbekistan": "uz", "azerbaijan": "az", "georgia": "ge", "armenia": "am",
    "bangladesh": "bd", "sri lanka": "lk", "nepal": "np", "myanmar": "mm",
    "puerto rico": "pr", "dominican republic": "do", "guatemala": "gt",
}

def flag_of(name):
    iso = NAME2ISO.get((name or "").strip().lower())
    if not iso:
        return "🌐"
    return "".join(chr(0x1F1E6 + (ord(c) - 97)) for c in iso)

def soup_of(url):
    r = requests.get(url, headers=HEADERS, timeout=25)
    r.raise_for_status()
    return BeautifulSoup(r.text, "html.parser")

def find_number(text):
    m = re.search(r"\+?\d[\d\s\-().]{6,19}", text)
    return m.group(0).strip() if m else None

def parse_table_messages(soup):
    msgs = []
    for table in soup.find_all("table"):
        for tr in table.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if len(cells) < 3:
                continue
            texts = [c.get_text(" ", strip=True) for c in cells]
            if texts[0].strip().lower() in ("sender", "from", "who", ""):
                continue
            sender = texts[0]
            text = " ".join(t for t in texts[1:-1] if t)
            when = texts[-1]
            if not text:
                continue
            msgs.append({"from": sender, "text": text, "time": when})
    return msgs

def parse_div_messages(soup):
    msgs = []
    for el in soup.select("[class*='message']"):
        txt = el.get_text(" ", strip=True)
        if len(txt) > 5:
            msgs.append({"from": "", "text": txt, "time": ""})
    return msgs

class Sms24:
    NAME = "sms24"
    BASE = "https://sms24.me/en"

    def countries(self):
        soup = soup_of(self.BASE + "/countries")
        seen, out = set(), []
        for a in soup.find_all("a", href=True):
            m = re.match(r"^/en/countries/([a-z]{2,30})/?$", a["href"])
            if not m:
                continue
            code = m.group(1)
            if code in seen:
                continue
            seen.add(code)
            name = a.get_text(" ", strip=True)
            name = re.sub(r"[^\w\s\-]", "", name).strip()
            img = a.find("img")
            if (not name) and img and img.get("alt"):
                name = img["alt"]
            if not name:
                name = code.replace("-", " ").title()
            out.append({"name": name, "url": self.BASE + "/countries/" + code})
        return out

    def numbers(self, url):
        soup = soup_of(url)
        out, seen = [], set()
        for a in soup.find_all("a", href=True):
            m = re.search(r"/en/numbers/(\d+)/?$", a["href"])
            if not m:
                continue
            full = a["href"] if a["href"].startswith("http") else "https://sms24.me" + a["href"]
            if full in seen:
                continue
            seen.add(full)
            block = a.get_text(" ", strip=True) or m.group(1)
            num = find_number(block) or ("+" + m.group(1))
            out.append({"number": num, "url": full})
        return out

    def messages(self, url):
        soup = soup_of(url)
        msgs = parse_table_messages(soup)
        if not msgs:
            msgs = parse_div_messages(soup)
        return msgs

RS_FALLBACK = [
    ("united-states", "United States"), ("united-kingdom", "United Kingdom"),
    ("canada", "Canada"), ("australia", "Australia"), ("new-zealand", "New Zealand"),
    ("germany", "Germany"), ("france", "France"), ("netherlands", "Netherlands"),
    ("belgium", "Belgium"), ("spain", "Spain"), ("portugal", "Portugal"),
    ("italy", "Italy"), ("switzerland", "Switzerland"), ("austria", "Austria"),
    ("sweden", "Sweden"), ("norway", "Norway"), ("denmark", "Denmark"),
    ("finland", "Finland"), ("ireland", "Ireland"), ("poland", "Poland"),
    ("czech-republic", "Czech Republic"), ("slovakia", "Slovakia"),
    ("slovenia", "Slovenia"), ("croatia", "Croatia"), ("serbia", "Serbia"),
    ("romania", "Romania"), ("bulgaria", "Bulgaria"), ("greece", "Greece"),
    ("hungary", "Hungary"), ("russia", "Russia"), ("ukraine", "Ukraine"),
    ("lithuania", "Lithuania"), ("latvia", "Latvia"), ("estonia", "Estonia"),
    ("turkey", "Turkey"), ("israel", "Israel"), ("india", "India"),
    ("pakistan", "Pakistan"), ("indonesia", "Indonesia"),
    ("philippines", "Philippines"), ("malaysia", "Malaysia"),
    ("singapore", "Singapore"), ("thailand", "Thailand"), ("vietnam", "Vietnam"),
    ("china", "China"), ("hong-kong", "Hong Kong"), ("japan", "Japan"),
    ("south-korea", "South Korea"), ("brazil", "Brazil"), ("mexico", "Mexico"),
    ("argentina", "Argentina"), ("chile", "Chile"), ("colombia", "Colombia"),
    ("peru", "Peru"), ("venezuela", "Venezuela"), ("nigeria", "Nigeria"),
    ("south-africa", "South Africa"), ("egypt", "Egypt"), ("morocco", "Morocco"),
    ("algeria", "Algeria"), ("tunisia", "Tunisia"), ("saudi-arabia", "Saudi Arabia"),
    ("united-arab-emirates", "United Arab Emirates"),
]

class ReceiveSmss:
    NAME = "receive-smss"
    BASE = "https://receive-smss.com"

    def countries(self):
        try:
            soup = soup_of(self.BASE + "/countries")
            found, seen = [], set()
            for a in soup.find_all("a", href=True):
                m = re.search(r"/country/([a-z0-9-]+)/?$", a["href"])
                if not m or m.group(1) in seen:
                    continue
                seen.add(m.group(1))
                name = a.get_text(" ", strip=True)
                img = a.find("img")
                if (not name) and img and img.get("alt"):
                    name = img["alt"]
                if not name:
                    name = m.group(1).replace("-", " ").title()
                found.append({"name": name,
                              "url": self.BASE + "/country/" + m.group(1) + "/"})
            if found:
                return found
        except Exception:
            pass
        return [{"name": n, "url": self.BASE + "/country/" + s + "/"}
                for s, n in RS_FALLBACK]

    def numbers(self, url):
        soup = soup_of(url)
        out, seen = [], set()
        for a in soup.find_all("a", href=True):
            m = re.search(r"receive-smss\.com/sms/(\d+)/?", a["href"])
            if not m or a["href"] in seen:
                continue
            seen.add(a["href"])
            block = a.parent.get_text(" ", strip=True)
            num = find_number(block) or ("+" + m.group(1))
            out.append({"number": num, "url": a["href"]})
        return out

    def messages(self, url):
        soup = soup_of(url)
        msgs = parse_table_messages(soup)
        if not msgs:
            msgs = parse_div_messages(soup)
        return msgs

CLASSES = [Sms24, ReceiveSmss]

def provider_by_name(name):
    for c in CLASSES:
        if c.NAME == name:
            return c()
    raise KeyError("unknown provider: " + name)

def all_countries():
    def fetch(cls):
        try:
            return cls.NAME, cls().countries()
        except Exception:
            return cls.NAME, []
    merged = {}
    with ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(fetch, CLASSES))
    for pname, clist in results:
        for c in clist:
            key = c["name"].strip().lower()
            if not key:
                continue
            if key not in merged:
                merged[key] = {"key": key, "name": c["name"].strip(),
                               "flag": flag_of(c["name"]), "sources": []}
            merged[key]["sources"].append({"provider": pname, "url": c["url"]})
    return sorted(merged.values(), key=lambda x: x["name"])

def get_numbers_for(source):
    try:
        return provider_by_name(source["provider"]).numbers(source["url"])
    except Exception:
        return []
