"""Gebiet: Wien und Umgebung. Die Seitennamen stammen aus der Sitemap von immmo.at."""
WIEN = {
    1010: "Innere-Stadt", 1020: "Leopoldstadt", 1030: "Landstrasse", 1040: "Wieden", 1050: "Margareten",
    1060: "Mariahilf", 1070: "Neubau", 1080: "Josefstadt", 1090: "Alsergrund", 1100: "Favoriten",
    1110: "Simmering", 1120: "Meidling", 1130: "Hietzing", 1140: "Penzing", 1150: "Rudolfsheim-Fuenfhaus",
    1160: "Ottakring", 1170: "Hernals", 1180: "Waehring", 1190: "Doebling", 1200: "Brigittenau",
    1210: "Floridsdorf", 1220: "Donaustadt", 1230: "Liesing",
}
UMGEBUNG = ["Moedling", "Baden", "Korneuburg", "Gaenserndorf", "Bruck-an-der-Leitha", "Tulln",
            "Mistelbach", "Sankt-Poelten-Land"]


def in_area(zip_code: str) -> bool:
    return zip_code.isdigit() and len(zip_code) == 4 and (
        int(zip_code) in WIEN or 2000 <= int(zip_code) <= 2599 or 3000 <= int(zip_code) <= 3499)


def region(zip_code: str) -> str:
    return "wien" if zip_code.startswith("1") else "umgebung"


def wien_name(zip_code: str) -> str:
    name = WIEN[int(zip_code)].replace("ae", "ä").replace("oe", "ö").replace("Landstrasse", "Landstraße")
    return f"{int(zip_code[1:3])}. {name.replace('Fuenf', 'Fünf').replace('Innere-', 'Innere ')}"
