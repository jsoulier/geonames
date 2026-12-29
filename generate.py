#!python3
# https://download.geonames.org/export/dump/readme.txt

from pathlib import Path
import argparse
import io
import json
import tempfile
import time
import unicodedata
import urllib.request
import zipfile

DATASET = "cities15000"
URL = "https://download.geonames.org/export/dump"
LETTERS = Path("lib") / Path("icu") / Path("Latin_ASCII.txt")
EXTENDED_LETTERS = Path("lib") / Path("icu") / Path("Latin_ASCII_extended.txt")
CITIES = Path("src") / Path("geonames.cities.generated.hpp")
KEYWORDS = Path("src") / Path("geonames.keywords.generated.hpp")
ACCENTS = Path("src") / Path("geonames.accents.generated.hpp")
CACHE = Path(tempfile.gettempdir()) / "geonames"
MAX_AGE = 24 * 60 * 60

def download(filename):
    cache = CACHE / filename
    if cache.exists() and time.time() - cache.stat().st_mtime < MAX_AGE:
        print(f"Using cached {cache}")
        return cache
    url = f"{URL}/{filename}"
    print(f"Downloading {url}")
    CACHE.mkdir(exist_ok=True)
    urllib.request.urlretrieve(url, cache.with_suffix(cache.suffix + ".tmp"))
    cache.with_suffix(cache.suffix + ".tmp").replace(cache)
    return cache

def get_lookup(filename, key, name, id):
    lookup = {}
    text = download(filename).read_text("utf-8")
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        lookup[fields[key]] = (fields[name], int(fields[id]))
    return lookup

def get_cities():
    admin1 = get_lookup("admin1CodesASCII.txt", 0, 1, 3)
    admin2 = get_lookup("admin2Codes.txt", 0, 2, 3)
    countries = get_lookup("countryInfo.txt", 0, 4, 16)
    archive = zipfile.ZipFile(download(f"{DATASET}.zip"))
    with archive.open(f"{DATASET}.txt") as raw:
        for line in io.TextIOWrapper(raw, encoding="utf-8"):
            fields = line.rstrip("\n").split("\t")
            name = fields[2]
            latitude = float(fields[4])
            longitude = float(fields[5])
            country = fields[8]
            admin1_code = fields[10]
            admin2_code = fields[11]
            population = int(fields[14] or 0)
            county = admin2.get(f"{country}.{admin1_code}.{admin2_code}")
            state = admin1.get(f"{country}.{admin1_code}")
            nation = countries.get(country, (country, None))
            yield (int(fields[0]), name, county, state, nation, latitude, longitude, population, country)

def get_display_names(ids, language):
    display = {}
    archive = zipfile.ZipFile(download("alternateNames.zip"))
    with archive.open("alternateNames.txt") as raw:
        for line in io.TextIOWrapper(raw, encoding="utf-8"):
            fields = line.rstrip("\n").split("\t")
            if len(fields) < 4 or fields[2] != language:
                continue
            id = int(fields[1])
            if id not in ids:
                continue
            name = fields[3].strip()
            if not name:
                continue
            preferred = len(fields) > 4 and fields[4] == "1"
            current = display.get(id)
            if current is None or (preferred and not current[1]):
                display[id] = (name, preferred)
    return {id: name for id, (name, _) in display.items()}

def get_aliases(countries, language):
    aliases = {}
    languages = get_languages()
    archive = zipfile.ZipFile(download("alternateNames.zip"))
    with archive.open("alternateNames.txt") as raw:
        for line in io.TextIOWrapper(raw, encoding="utf-8"):
            fields = line.rstrip("\n").split("\t")
            if len(fields) < 8:
                continue
            id = int(fields[1])
            if id not in countries:
                continue
            colloquial = fields[6] == "1"
            historic = fields[7] == "1"
            if colloquial or historic:
                continue
            code = fields[2]
            local = code.split("-")[0] in languages.get(countries[id], [])
            if code != language and code != "abbr" and not local:
                continue
            name = fields[3].strip()
            if not name:
                continue
            aliases.setdefault(id, []).append(name)
    return aliases

def get_languages():
    languages = {}
    text = download("countryInfo.txt").read_text("utf-8")
    for line in text.splitlines():
        if not line or line.startswith("#"):
            continue
        fields = line.split("\t")
        languages[fields[0]] = [language.split("-")[0] for language in fields[15].split(",")]
    return languages

def get_letters():
    letters = {}
    text = LETTERS.read_text("utf-8") + EXTENDED_LETTERS.read_text("utf-8")
    for line in text.splitlines():
        fields = line.split(" ")
        if len(fields) < 4 or fields[1] != "→":
            continue
        letter = fields[0]
        no_accent = fields[2]
        if not no_accent.isalnum():
            continue
        letters[letter] = no_accent.lower()
    return str.maketrans(letters)

def get_accents():
    accents = {}
    letters = get_letters()
    for code in list(range(160, 1280)) + list(range(7680, 8224)):
        text = unicodedata.normalize("NFKD", chr(code).lower().translate(letters))
        no_accent = ""
        for char in text:
            if unicodedata.category(char) in ("Mn", "Cf"):
                continue
            no_accent += char if char.isalnum() else " "
        if no_accent != chr(code):
            accents[code] = no_accent
    return accents

def remove_accents(text, accents):
    no_accent = ""
    for char in unicodedata.normalize("NFC", text).translate(accents).lower():
        if char.isascii() and not char.isalnum():
            char = " "
        no_accent += char
    return no_accent

def get_keywords(location, aliases, accents):
    words = []
    for name in [location] + aliases:
        words += remove_accents(name, accents).split()
    city = location.split(",")[0]
    words.append(remove_accents(city, accents).replace(" ", ""))
    return " ".join(word for word in dict.fromkeys(words) if word)

def main():
    parser = argparse.ArgumentParser(description="Generate the GeoNames tables")
    parser.add_argument("--lang", default="en")
    args = parser.parse_args()
    rows = list(get_cities())
    ids = {row[0] for row in rows}
    for row in rows:
        for admin in (row[2], row[3], row[4]):
            if admin and admin[1]:
                ids.add(admin[1])
    display = get_display_names(ids, args.lang)
    countries = {row[0]: row[8] for row in rows}
    aliases = get_aliases(countries, args.lang)
    accents = get_accents()
    cities = []
    for id, name, county, state, nation, latitude, longitude, population, country in rows:
        parts = [display.get(id) or name]
        for admin in (county, state, nation):
            if admin:
                parts.append(display.get(admin[1]) or admin[0])
            else:
                parts.append("")
        location = ", ".join(part for part in parts if part)
        keywords = get_keywords(location, aliases.get(id, []), accents)
        cities.append((parts, location, latitude, longitude, population, keywords))
    cities.sort(key=lambda city: city[4], reverse=True)
    with open(CITIES, "w", encoding="utf-8", newline="\n") as header:
        header.write("#pragma once\n")
        header.write("\n")
        header.write("static constexpr struct\n")
        header.write("{\n")
        header.write("    const char* City;\n")
        header.write("    const char* County;\n")
        header.write("    const char* State;\n")
        header.write("    const char* Country;\n")
        header.write("    float Latitude;\n")
        header.write("    float Longitude;\n")
        header.write("}\n")
        header.write("kCities[] =\n")
        header.write("{\n")
        for parts, location, latitude, longitude, population, keywords in cities:
            strings = ",".join(json.dumps(part, ensure_ascii=False) for part in parts)
            header.write(f"    {{{strings},{latitude}f,{longitude}f}},\n")
        header.write("};\n")
    with open(KEYWORDS, "w", encoding="utf-8", newline="\n") as header:
        header.write("#pragma once\n")
        header.write("\n")
        header.write("static constexpr const char* kKeywords[] =\n")
        header.write("{\n")
        for parts, location, latitude, longitude, population, keywords in cities:
            header.write(f'    "{keywords}", // {location}\n')
        header.write("};\n")
    with open(ACCENTS, "w", encoding="utf-8", newline="\n") as header:
        header.write("#pragma once\n")
        header.write("\n")
        header.write("static constexpr struct\n")
        header.write("{\n")
        header.write("    const char* Accent;\n")
        header.write("    const char* NoAccent;\n")
        header.write("}\n")
        header.write("kAccents[] =\n")
        header.write("{\n")
        for code, no_accent in accents.items():
            header.write(f'    {{"{chr(code)}","{no_accent}"}},\n')
        header.write("};\n")
    print(f"Wrote {len(cities)} cities to {CITIES} ({CITIES.stat().st_size} bytes)")
    print(f"Wrote {len(cities)} keywords to {KEYWORDS} ({KEYWORDS.stat().st_size} bytes)")
    print(f"Wrote {len(accents)} accents to {ACCENTS} ({ACCENTS.stat().st_size} bytes)")

if __name__ == "__main__":
    main()
