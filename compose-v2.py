#!/usr/bin/env python3
"""compose-v2.py — renderer entry news-image-20261128 V2 ("Night edition").

Menggambar satu gambar 1024x1024 (PNG) yang merangkum berita dunia Sabtu
28 November 2026: 38 cerita, 12 wilayah, peta 36 pin, garis waktu UTC,
date check. Dijalankan di SESI BUILD (bukan oleh penilai):
    python3 compose-v2.py
menulis entry.png di sebelah skrip. Program penilai (main.py) hanya menyalin
entry.png itu. Deterministik: tanpa waktu, tanpa acak, tanpa jaringan.
Fit-check: semua teks diukur dengan font sebenarnya; satu teks yang tidak
muat membuat skrip keluar 1.
"""
import hashlib
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
MAP_CANDIDATES = [
    os.path.join(HERE, "data", "peta-ne110m.json"),
    os.path.expanduser("~/workspace/custom-skills/alat/peta-ne110m.json"),
]

SERIF_B = "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf"
SANS_B = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SANS_R = "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"

W = H = 1024
MARGIN = 20
CW = 984

# ---- palet (arah-v2.md) ----
PAGE = (14, 27, 38)        # navy-tinta gelap
PANEL = (22, 40, 58)       # panel kartu
LINE = (42, 63, 84)        # garis pemisah
INK = (245, 241, 230)      # teks kertas
SUB = (185, 196, 206)      # teks sekunder
ACCENT = (229, 72, 77)     # merah, hanya titik fokus
UTC_BG = (245, 241, 230)   # pita UTC kertas
UTC_INK = (30, 42, 56)     # teks navy di pita UTC
SCENE_BG = (30, 47, 66)    # latar gambar slate gelap
NIGHT_BG = (11, 21, 32)    # latar gambar malam
BANNER_BG = (11, 21, 32)   # strip banner angka lead
MAP_SEA = (11, 24, 38)
MAP_LAND = (34, 56, 78)
MAP_COAST = (53, 80, 107)

REGION = {  # kode -> (warna, rona kira-kira)
    "NA": ((91, 141, 239), 217),
    "SA": ((34, 197, 94), 142),
    "EU": ((167, 139, 250), 258),
    "ME": ((163, 230, 53), 84),
    "AF": ((45, 212, 191), 172),
    "AS": ((248, 113, 113), 0),
    "OC": ((232, 121, 249), 296),
}
DARK_ON_PIN = (14, 27, 38)  # angka tinta gelap di dalam pin warna terang

# ---- skala tipografi bernama ----
F_NAMEPLATE = 13
F_MASTHEAD = 44
F_COUNT = 12
F_STAT_NUM = 20
F_STAT_LAB = 9
F_UTC = 11
F_HOOK = 12
F_KICKER = 10
F_STATUS = 9
F_TITLE_HERO = 20
F_DEK_HERO = 12
F_TITLE_CARD = 15
F_DEK_CARD = 11
F_LIST = 11
F_MAP_TITLE = 11
F_LEGEND = 10
F_DATECHECK = 11
F_FOOTER = 10
F_BANNER = 16
F_PIN = 7

NAMEPLATE = "THE WORLD IN ONE DAY"
MASTHEAD = "SATURDAY 28 NOVEMBER 2026"
COUNT = "38 STORIES \u00b7 12 REGIONS \u00b7 EVERY STORY DATED 28 NOVEMBER 2026 (UTC)"
STATS = [
    ("10", "KILLED AT A SCHOOL"),
    ("1,246", "DRONES CLAIMED"),
    ("9 OF 22", "TAIWAN WINS"),
    ("$13.1BN", "BLACK FRIDAY ONLINE"),
    ("21", "KILLED AT A WEDDING"),
    ("12 YEARS", "OF LABOR RULE END"),
]
UTC_ITEMS = [
    ("05:30", "Kunar school blast"),
    ("06:00", "1,246 drones"),
    ("08:00", "Taiwan polls close"),
    ("09:00", "Victoria called"),
    ("14:00", "Black Friday $13bn"),
    ("18:00", "Wall St best week"),
]

# ---- data cerita (teks-v2.md) ----
# scene: id gambar; banner: teks banner angka (hero saja); pin: (lat, lon) / None
HEROES = [
    dict(n=1, reg="AS", place="KUNAR", topic="DISASTER", status="CONFIRMED",
         hook="SCHOOL BLAST IN KUNAR", banner="10 DEAD \u00b7 110 HURT",
         scene="school_blast",
         title="Blast by Afghan school kills 10",
         dek="A mining explosives depot blows up at 10 a.m.; 110 hurt, most of them children. \u2014 AP",
         pin=(34.9, 71.1)),
    dict(n=2, reg="AS", place="TAIPEI", topic="ELECTION", status="CONFIRMED",
         hook="TAIWAN VOTES UNDER PRESSURE", banner="9 OF 22",
         scene="ballot_jets",
         title="Taiwan's ruling party gains ground",
         dek="DPP takes 9 of 22 cities and counties; KMT holds Taipei as jets circle. \u2014 Reuters",
         pin=(25.0, 121.6)),
    dict(n=3, reg="EU", place="MOSCOW", topic="WAR", status="CLAIM",
         hook="A NIGHT OF 1,246 DRONES", banner="1,246 DRONES",
         scene="drone_night",
         title="Russia claims record 1,246 drones downed",
         dek="400 aimed at Moscow; Kyiv says 141 of 162 stopped; 10 civilians killed. \u2014 Reuters",
         pin=(55.8, 37.6)),
]
CARDS = [
    dict(n=4, reg="OC", place="VICTORIA", topic="ELECTION", status="CONFIRMED",
         scene="parliament",
         title="Coalition sweeps Victoria after 12 years",
         dek="Wilson to be premier. \u2014 AAP", pin=(-37.8, 144.9)),
    dict(n=5, reg="AS", place="MOE BYE", topic="WAR", status="REPORTED",
         scene="wedding_house",
         title="Airstrike hits a wedding; 21 killed",
         dek="Five dead are children. \u2014 AFP", pin=(19.7, 97.1)),
    dict(n=6, reg="ME", place="GAZA CITY", topic="WAR", status="REPORTED",
         scene="clinic",
         title="Strike kills two MSF staff at a clinic",
         dek="MSF Gaza toll now 17. \u2014 Reuters", pin=(31.5, 34.5)),
    dict(n=7, reg="NA", place="US", topic="ECONOMY", status="CONFIRMED",
         scene="black_friday",
         title="Black Friday: $13.1bn spent online",
         dek="Record day, up 11.1%. \u2014 Adobe", pin=None),
    dict(n=8, reg="NA", place="NEW YORK", topic="MARKETS", status="CONFIRMED",
         scene="stock_exchange",
         title="Wall Street's best week since 2022",
         dek="S&P up 1.6% to 7,297. \u2014 Reuters", pin=None),
    dict(n=9, reg="ME", place="RIYADH", topic="WAR", status="CONFIRMED",
         scene="shield_missile",
         title="Saudi defences stop missile at Riyadh",
         dek="Third in 72 hrs. \u2014 Reuters", pin=(24.7, 46.7)),
    dict(n=10, reg="EU", place="MADRID", topic="ELECTION", status="CONFIRMED",
         scene="three_ballots",
         title="Spain votes on Sunday; the right leads",
         dek="Right leads polls. \u2014 Reuters", pin=(40.4, -3.7)),
    dict(n=11, reg="SA", place="VRAEM", topic="CRASH", status="REPORTED",
         scene="heli_valley",
         title="Army helicopter crashes; eight dead",
         dek="Pilot sole survivor. \u2014 Reuters", pin=(-12.0, -74.0)),
    dict(n=12, reg="AF", place="GLOBAL", topic="HUNGER", status="CONFIRMED",
         scene="empty_plate",
         title="UN: hunger to deepen in 16 hotspots",
         dek="Famine risk in Sudan. \u2014 UN", pin=(4.9, 31.6)),
    dict(n=13, reg="NA", place="US EAST", topic="STORM", status="CONFIRMED",
         scene="power_pole",
         title="Thanksgiving storm leaves thousands dark",
         dek="374,000 still dark. \u2014 Reports", pin=(40.0, -75.0)),
]
LIST_ITEMS = [
    (14, "EU", "KYIV", "Zelenskyy honours Holodomor victims", "AP", (50.4, 30.5)),
    (15, "AS", "PYONGYANG", "N. Korea vows nuclear arms", "Reuters", (39.0, 125.8)),
    (16, "NA", "QUEBEC", "Religious-symbols ban upheld", "Reports", (46.8, -71.2)),
    (17, "NA", "PUERTO RICO", "Thousands protest", "Reports", (18.5, -66.1)),
    (18, "EU", "BELGIUM", "IT outage hits train stations", "Reports", (50.8, 4.4)),
    (19, "EU", "LATVIA", "Drone briefly enters airspace", "Reports", (56.9, 24.1)),
    (20, "AS", "ARMENIA", "Russian border guards to leave", "Reports", (40.2, 44.5)),
    (21, "EU", "RUSSIA", "Nuclear submarine Perm delivered", "Reports", (64.6, 39.8)),
    (22, "ME", "DUBAI", "Flydubai resumes Tel Aviv flights", "Reports", (25.2, 55.3)),
    (23, "EU", "KYIV", "Nine children return home", "Reports", (50.4, 30.5)),
    (24, "EU", "GREECE", "400 rescued at sea; several dead", "Reports", (38.0, 25.0)),
    (25, "SA", "PERU", "El Ni\u00f1o floods hit cities", "Horizon", (-12.0, -77.0)),
    (26, "ME", "SYRIA", "732 officers graduate", "Reports", (33.5, 36.3)),
    (27, "AS", "BANGLADESH", "December rallies planned", "Reports", (23.8, 90.4)),
    (28, "ME", "WEST BANK", "Eight states urge PA vote", "Reports", (31.9, 35.2)),
    (29, "NA", "WASHINGTON", "Trump questions GDP data", "Reports", (38.9, -77.0)),
    (30, "NA", "WASHINGTON", "Trump unsure Putin at G20", "Reports", (38.9, -77.0)),
    (31, "EU", "BRUSSELS", "Kushner remarks anger Europe", "Reports", (50.8, 4.4)),
    (32, "EU", "KYIV", "Zelenskyy curbs strike reporting", "Reports", (50.4, 30.5)),
    (33, "NA", "WASHINGTON", "Pentagon denies cloud hack", "Reuters", (38.9, -77.0)),
    (34, "EU", "VIENNA", "Oil falls ahead of OPEC+ talks", "Horizon", (48.2, 16.4)),
    (35, "EU", "LONDON", "European shares rise at close", "Horizon", (51.5, -0.1)),
    (36, "ME", "JERUSALEM", "Speaker accuses Netanyahu", "Reports", (31.8, 35.2)),
    (37, "ME", "JERUSALEM", "Netanyahu open to Eisenkot", "Reports", (31.8, 35.2)),
    (38, "EU", "CROATIA", "Nord Stream ruling reversed", "Reports", (45.8, 16.0)),
]
MAP_TITLE = "WHERE IT HAPPENED \u2014 36 PLACES, 28 NOVEMBER 2026"
LEGEND = "NA 6 \u00b7 SA 2 \u00b7 EU 13 \u00b7 ME 7 \u00b7 AF 1 \u00b7 AS 6 \u00b7 OC 1"
DATECHECK = ("DATE CHECK \u2014 Every story above happened or was first reported on Saturday "
    "28 November 2026 (UTC). Left out as earlier news: Germany\u2019s \u20ac556bn budget, 27 Nov; "
    "Kenya cult verdict, 27 Nov; Kuwait drone strike, 26 Nov; Niger attack, 26 Nov. "
    "Not yet: Spain votes Sunday; OPEC+ meets Sunday.")
FOOTER = ("Sources named with each story \u00b7 Illustrations drawn for this page \u00b7 "
    "One day, one page \u2014 Saturday 28 November 2026")
LIST_TITLE = "ALSO ON SATURDAY 28 NOVEMBER \u2014 25 MORE STORIES"

# ---- geometri (layout-v2.md, susunan A) ----
GAP = 12
HERO_IMG_H = 120
BANNER_H = 26
CARD_IMG_H = 80
MAP_W, MAP_H = 340, 133
MAP_LON = (-100.0, 180.0)
MAP_LAT = (-45.0, 75.0)
PIN_D = 11

# ---- helpers ----
FAILS = []

def F(path, size):
    return ImageFont.truetype(path, size)

def wrap(d, text, fnt, width):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=fnt) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def fit(d, text, fnt, width, max_lines, tag):
    lines = wrap(d, text, fnt, width)
    if len(lines) > max_lines:
        FAILS.append(f"{tag}: {len(lines)} lines > {max_lines} :: {text[:60]}")
    return lines

def draw_lines(d, x, y, lines, fnt, fill, leading=1.25):
    for ln in lines:
        d.text((x, y), ln, font=fnt, fill=fill)
        y += int(round(fnt.size * leading))
    return y

def status_pill(d, x_right, y, text, fnt):
    w = int(d.textlength(text, font=fnt)) + 10
    d.rectangle([x_right - w, y - 1, x_right, y + 12], outline=INK, width=1)
    d.text((x_right - w + 5, y + 1), text, font=fnt, fill=INK)

# ---- blok teks ----
def draw_header(d, y):
    f_np, f_mh = F(SANS_B, F_NAMEPLATE), F(SERIF_B, F_MASTHEAD)
    f_ct, f_sn = F(SANS_B, F_COUNT), F(SERIF_B, F_STAT_NUM)
    f_sl, f_utc = F(SANS_B, F_STAT_LAB), F(SANS_B, F_UTC)
    x0 = MARGIN
    d.text((x0, y), NAMEPLATE, font=f_np, fill=INK)
    y += 17
    d.rectangle([x0, y, x0 + CW, y + 2], fill=ACCENT)
    y += 8
    fit(d, MASTHEAD, f_mh, CW, 1, "masthead")
    d.text((x0, y), MASTHEAD, font=f_mh, fill=INK)
    y += int(round(F_MASTHEAD * 1.25)) + 4
    fit(d, COUNT, f_ct, CW, 1, "count")
    d.text((x0, y), COUNT, font=f_ct, fill=SUB)
    y += 15 + 6
    cell_w = CW // 6
    for i, (num, lab) in enumerate(STATS):
        cx = x0 + i * cell_w
        fit(d, num, f_sn, cell_w - 8, 1, f"stat-num-{i}")
        d.text((cx, y), num, font=f_sn, fill=ACCENT if i in (0, 1) else INK)
        fit(d, lab, f_sl, cell_w - 8, 1, f"stat-lab-{i}")
        d.text((cx, y + 22), lab, font=f_sl, fill=SUB)
        if i:
            d.line([cx - 6, y + 2, cx - 6, y + 34 - 4], fill=SUB, width=1)
    y += 34 + 6
    d.rectangle([x0, y, x0 + CW, y + 24], fill=UTC_BG)
    tx = x0 + 8
    d.text((tx, y + 6), "THE DAY IN UTC  |", font=f_utc, fill=UTC_INK)
    tx += d.textlength("THE DAY IN UTC  |", font=f_utc) + 8
    for hh, ev in UTC_ITEMS:
        fit(d, f"{hh} {ev}", f_utc, 150, 1, f"utc-{hh}")
        d.text((tx, y + 6), hh, font=F(SANS_B, 11), fill=ACCENT)
        tx += d.textlength(hh + " ", font=f_utc)
        d.text((tx, y + 6), ev, font=f_utc, fill=UTC_INK)
        tx += d.textlength(ev + "  \u00b7  ", font=f_utc)
    y += 24
    return y

def draw_hero_text(d, x, y, w, hero):
    f_hook, f_kick = F(SANS_B, F_HOOK), F(SANS_B, F_KICKER)
    f_title, f_dek = F(SERIF_B, F_TITLE_HERO), F(SANS_R, F_DEK_HERO)
    fit(d, hero["hook"], f_hook, w, 1, f"hook-{hero['n']}")
    d.text((x, y), hero["hook"], font=f_hook, fill=ACCENT)
    y += 16
    y += HERO_IMG_H + 6  # gambar digambar terpisah (draw_hero_image)
    kick = f"{hero['place']} \u00b7 {hero['topic']}"
    fit(d, kick, f_kick, w - 70, 1, f"kicker-{hero['n']}")
    d.text((x, y), kick, font=f_kick, fill=SUB)
    status_pill(d, x + w, y, hero["status"], F(SANS_B, F_STATUS))
    y += 15
    tl = fit(d, hero["title"], f_title, w, 2, f"title-{hero['n']}")
    y = draw_lines(d, x, y, tl, f_title, INK)
    dl = fit(d, hero["dek"], f_dek, w, 2, f"dek-{hero['n']}")
    y = draw_lines(d, x, y, dl, f_dek, SUB)
    return y

def draw_card_text(d, x, y, w, card):
    f_kick, f_title = F(SANS_B, 9), F(SERIF_B, F_TITLE_CARD)
    f_dek = F(SANS_R, F_DEK_CARD)
    y += CARD_IMG_H + 5  # gambar digambar terpisah
    kick = f"{card['place']} \u00b7 {card['topic']}"
    fit(d, kick, f_kick, w - 58, 1, f"kicker-{card['n']}")
    d.text((x, y), kick, font=f_kick, fill=SUB)
    status_pill(d, x + w, y, card["status"], F(SANS_B, 8))
    y += 14
    tl = fit(d, card["title"], f_title, w, 2, f"title-{card['n']}")
    y = draw_lines(d, x, y, tl, f_title, INK)
    dl = fit(d, card["dek"], f_dek, w, 1, f"dek-{card['n']}")
    y = draw_lines(d, x, y, dl, f_dek, SUB)
    return y

def draw_list(d, x, y, w):
    f_t, f_i = F(SANS_B, F_LIST), F(SANS_R, F_LIST)
    cols, pitch = 2, 12
    fit(d, LIST_TITLE, f_t, w, 1, "list-title")
    d.text((x, y), LIST_TITLE, font=f_t, fill=INK)
    y += 16
    per_col = (len(LIST_ITEMS) + cols - 1) // cols
    col_w = w // cols
    top = y
    for c in range(cols):
        yy = top
        for (n, reg, place, t, src, _pin) in LIST_ITEMS[c * per_col:(c + 1) * per_col]:
            bx = x + c * col_w
            rc, _h = REGION[reg]
            d.ellipse([bx, yy, bx + 11, yy + 11], fill=rc)
            badge = str(n)
            tw = d.textlength(badge, font=F(SANS_B, 7))
            d.text((bx + 5.5 - tw / 2, yy + 2), badge, font=F(SANS_B, 7), fill=DARK_ON_PIN)
            line = f"{place} \u2014 {t} \u00b7 {src}"
            fit(d, line, f_i, col_w - 22, 1, f"list-{n}")
            d.text((bx + 20, yy + 2), line, font=f_i, fill=INK)
            yy += pitch
    return top + per_col * pitch

def draw_datecheck_footer(d, y):
    f_dc, f_ft = F(SANS_R, F_DATECHECK), F(SANS_R, F_FOOTER)
    x0 = MARGIN
    lines = fit(d, DATECHECK, f_dc, CW - 16, 2, "datecheck")
    box_h = len(lines) * 14 + 12
    d.rectangle([x0, y, x0 + CW, y + box_h], outline=INK, width=1)
    yy = y + 6
    for ln in lines:
        d.text((x0 + 8, yy), ln, font=f_dc, fill=INK)
        yy += 14
    y += box_h + 6
    fit(d, FOOTER, f_ft, CW, 1, "footer")
    d.text((x0, y), FOOTER, font=f_ft, fill=SUB)
    y += 13
    return y

# ---- peta ----
def load_land():
    for path in MAP_CANDIDATES:
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                return json.load(f)["benua"]
    raise FileNotFoundError("peta-ne110m.json tidak ditemukan di " + "; ".join(MAP_CANDIDATES))

def lonlat_to_xy(lon, lat, x0, y0, w, h):
    fx = (lon - MAP_LON[0]) / (MAP_LON[1] - MAP_LON[0])
    fy = (MAP_LAT[1] - lat) / (MAP_LAT[1] - MAP_LAT[0])
    return (x0 + fx * w, y0 + fy * h)

def draw_map(d, x, y, land):
    f_t, f_l = F(SANS_B, F_MAP_TITLE), F(SANS_R, F_LEGEND)
    fit(d, MAP_TITLE, f_t, MAP_W, 1, "map-title")
    d.text((x, y), MAP_TITLE, font=f_t, fill=INK)
    y += 16
    d.rectangle([x, y, x + MAP_W, y + MAP_H], fill=MAP_SEA)
    for poly in land:
        pts = [lonlat_to_xy(lon, lat, x, y, MAP_W, MAP_H)
               for lon, lat in poly["poligon"]]
        pts = [(px, py) for px, py in pts
               if -20 <= px - x <= MAP_W + 20 and -20 <= py - y <= MAP_H + 20]
        if len(pts) >= 3:
            d.polygon(pts, fill=MAP_LAND, outline=MAP_COAST)
    # pin bernomor (nomor = nomor cerita), dengan declutter deterministik:
    # cari posisi bebas pada cincin yang membesar (0, 14, 20, 26, 32, 40, 48 px)
    import math
    stories = [(h["n"], h["reg"], h["pin"]) for h in HEROES]
    stories += [(c["n"], c["reg"], c["pin"]) for c in CARDS]
    stories += [(n, reg, pin) for (n, reg, _pl, _t, _s, pin) in LIST_ITEMS]
    placed = []  # (px, py, n)
    cands = [(0, 0)]
    for r in (14, 20, 26, 32, 40, 48):
        for a in (0, 45, 90, 135, 180, 225, 270, 315):
            rad = math.radians(a)
            cands.append((round(r * math.cos(rad)), round(r * math.sin(rad))))
    for n, reg, pin in sorted(stories):
        if pin is None:
            continue
        lat, lon = pin
        tx, ty = lonlat_to_xy(lon, lat, x, y, MAP_W, MAP_H)
        cx, cy = tx, ty
        for dx, dy in cands:
            px, py = tx + dx, ty + dy
            if not (x + 6 <= px <= x + MAP_W - 6 and y + 6 <= py <= y + MAP_H - 6):
                continue
            if all((px - qx) ** 2 + (py - qy) ** 2 >= 13 ** 2 for qx, qy, _ in placed):
                cx, cy = px, py
                break
        if (cx, cy) != (tx, ty):
            d.line([tx, ty, cx, cy], fill=SUB, width=1)
            d.ellipse([tx - 1.5, ty - 1.5, tx + 1.5, ty + 1.5], fill=SUB)
        rc, _h = REGION[reg]
        d.ellipse([cx - PIN_D / 2, cy - PIN_D / 2, cx + PIN_D / 2, cy + PIN_D / 2],
                  fill=rc, outline=PAGE, width=1)
        s = str(n)
        f_pin = F(SANS_B, F_PIN)
        tw = d.textlength(s, font=f_pin)
        d.text((cx - tw / 2, cy - 4), s, font=f_pin, fill=DARK_ON_PIN)
        placed.append((cx, cy, n))
    y += MAP_H + 5
    fit(d, LEGEND, f_l, MAP_W, 1, "legend")
    d.text((x, y), LEGEND, font=f_l, fill=SUB)
    y += 13
    return y, placed

# ---- ilustrasi: satu bahasa, vektor datar, tanpa wajah, tanpa teks ----
SAND = (232, 220, 195)
BRICK = (224, 101, 58)
GOLD = (232, 177, 60)
SLATE_L = (126, 147, 166)
SEA = (46, 110, 142)
FLAME = (232, 89, 12)
LEAF = (76, 154, 91)
PAPER_W = (245, 241, 230)

def star(d, cx, cy, r_out, r_in, n, fill):
    import math
    pts = []
    for i in range(2 * n):
        r = r_out if i % 2 == 0 else r_in
        a = math.pi * i / n - math.pi / 2
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.polygon(pts, fill=fill)

def scene_school_blast(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    d.rectangle([x, y + h - 12, x + w, y + h], fill=(24, 38, 54))
    bx, by, bw, bh = x + w * 0.18, y + h * 0.48, w * 0.52, h * 0.40
    d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
    d.polygon([(bx - 8, by), (bx + bw / 2, by - h * 0.20), (bx + bw + 8, by)], fill=BRICK)
    d.rectangle([bx + bw * 0.42, by + bh * 0.55, bx + bw * 0.58, by + bh], fill=(11, 21, 32))
    for i in range(3):
        wx = bx + bw * (0.12 + i * 0.32)
        d.rectangle([wx, by + bh * 0.18, wx + bw * 0.14, by + bh * 0.42], fill=(11, 21, 32))
    star(d, bx + bw * 0.80, by - h * 0.16, h * 0.26, h * 0.11, 8, FLAME)
    star(d, bx + bw * 0.80, by - h * 0.16, h * 0.14, h * 0.06, 8, GOLD)
    for cx, cy, r in [(0.72, 0.16, 0.09), (0.60, 0.10, 0.07), (0.84, 0.08, 0.06)]:
        d.ellipse([x + w * cx - h * r, y + h * cy - h * r,
                   x + w * cx + h * r, y + h * cy + h * r], fill=SLATE_L)
    d.rectangle([x + w * 0.78, y + h * 0.78, x + w * 0.88, y + h * 0.92], fill=BRICK)
    d.rectangle([x + w * 0.80, y + h * 0.74, x + w * 0.86, y + h * 0.78], fill=BRICK)

def scene_ballot_jets(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    d.ellipse([x + w * 0.80, y + h * 0.06, x + w * 0.94, y + h * 0.06 + w * 0.14], fill=GOLD)
    bx, by, bw, bh = x + w * 0.30, y + h * 0.52, w * 0.40, h * 0.36
    d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
    d.rectangle([bx - 6, by - 8, bx + bw + 6, by + 2], fill=BRICK)
    d.polygon([(bx + bw * 0.30, by - h * 0.28), (bx + bw * 0.62, by - h * 0.28),
               (bx + bw * 0.56, by - h * 0.06), (bx + bw * 0.36, by - h * 0.06)],
              fill=PAPER_W)
    d.line([bx + bw * 0.30, by + bh * 0.55, bx + bw * 0.46, by + bh * 0.75,
            bx + bw * 0.74, by + bh * 0.28], fill=GOLD, width=4)
    for i, jy in enumerate((0.14, 0.22, 0.30)):
        jx = x + w * (0.08 + i * 0.14)
        d.polygon([(jx, y + h * jy), (jx + w * 0.10, y + h * jy + 3),
                   (jx + w * 0.02, y + h * jy + 7)], fill=(11, 21, 32))
        d.line([jx, y + h * jy + 4, jx - w * 0.10, y + h * jy + 10], fill=SLATE_L, width=2)

def scene_drone_night(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=NIGHT_BG)
    d.ellipse([x + w * 0.78, y + h * 0.08, x + w * 0.90, y + h * 0.08 + w * 0.12], fill=SAND)
    for sx in (0.06, 0.30, 0.55, 0.80):
        d.rectangle([x + w * sx, y + h * 0.78, x + w * (sx + 0.12), y + h], fill=(24, 38, 54))
    d.polygon([(x + w * 0.22, y + h), (x + w * 0.42, y + h * 0.30),
               (x + w * 0.52, y + h)], fill=(38, 56, 78))
    d.polygon([(x + w * 0.60, y + h), (x + w * 0.76, y + h * 0.42),
               (x + w * 0.84, y + h)], fill=(38, 56, 78))
    for dx, dy in [(0.16, 0.22), (0.38, 0.14), (0.58, 0.26), (0.74, 0.16), (0.48, 0.38)]:
        cx, cy = x + w * dx, y + h * dy
        d.line([cx - 8, cy, cx + 8, cy], fill=GOLD, width=2)
        d.line([cx, cy - 8, cx, cy + 8], fill=GOLD, width=2)
        d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=PAPER_W)
        d.line([cx, cy + 4, cx + 10, cy + 18], fill=SLATE_L, width=2)

def scene_parliament(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    bx, by, bw, bh = x + w * 0.16, y + h * 0.34, w * 0.68, h * 0.54
    d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
    d.pieslice([bx + bw * 0.30, by - h * 0.30, bx + bw * 0.70, by + h * 0.10],
               180, 360, fill=GOLD)
    for i in range(4):
        cx = bx + bw * (0.14 + i * 0.24)
        d.rectangle([cx, by + bh * 0.10, cx + bw * 0.10, by + bh * 0.90], fill=PAPER_W)
    d.rectangle([bx - 6, by + bh, bx + bw + 6, by + bh + 6], fill=BRICK)
    d.rectangle([x + w * 0.72, y + h * 0.62, x + w * 0.88, y + h * 0.86], fill=PAPER_W)
    d.rectangle([x + w * 0.72, y + h * 0.62, x + w * 0.88, y + h * 0.68], fill=BRICK)
    d.line([x + w * 0.74, y + h * 0.80, x + w * 0.78, y + h * 0.70,
            x + w * 0.86, y + h * 0.66], fill=GOLD, width=3)

def scene_wedding_house(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    bx, by, bw, bh = x + w * 0.18, y + h * 0.46, w * 0.56, h * 0.42
    d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
    d.polygon([(bx - 8, by), (bx + bw / 2, by - h * 0.22), (bx + bw + 8, by)], fill=BRICK)
    d.polygon([(bx + bw * 0.55, by - h * 0.22), (bx + bw + 8, by),
               (bx + bw * 0.80, by), (bx + bw * 0.68, by - h * 0.10)], fill=(11, 21, 32))
    gx0, gx1 = bx + bw * 0.30, bx + bw * 0.70
    gy0, gy1 = by + bh * 0.28, by + bh * 0.95
    d.rectangle([gx0, gy0, gx0 + 4, gy1], fill=GOLD)
    d.rectangle([gx1 - 4, gy0, gx1, gy1], fill=GOLD)
    d.rectangle([gx0 - 4, gy0, gx1 + 4, gy0 + 5], fill=GOLD)
    for fx, fy in [(0.36, 0.44), (0.50, 0.38), (0.64, 0.44)]:
        d.ellipse([x + w * fx - 3, y + h * fy - 3, x + w * fx + 3, y + h * fy + 3],
                  fill=FLAME)
    for cx, cy, r in [(0.78, 0.20, 0.08), (0.86, 0.12, 0.06), (0.68, 0.10, 0.05)]:
        d.ellipse([x + w * cx - h * r, y + h * cy - h * r,
                   x + w * cx + h * r, y + h * cy + h * r], fill=SLATE_L)

def scene_clinic(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    bx, by, bw, bh = x + w * 0.14, y + h * 0.36, w * 0.60, h * 0.52
    d.rectangle([bx, by, bx + bw, by + bh], fill=PAPER_W)
    d.rectangle([bx, by, bx + bw, by + bh * 0.16], fill=SEA)
    cx = bx + bw * 0.50
    d.rectangle([cx - 4, by + bh * 0.30, cx + 4, by + bh * 0.62], fill=FLAME)
    d.rectangle([cx - 12, by + bh * 0.42, cx + 12, by + bh * 0.50], fill=FLAME)
    d.rectangle([bx + bw * 0.12, by + bh * 0.30, bx + bw * 0.26, by + bh * 0.44], fill=(11, 21, 32))
    d.rectangle([bx + bw * 0.72, by + bh * 0.30, bx + bw * 0.86, by + bh * 0.44], fill=(11, 21, 32))
    jx, jy = x + w * 0.80, y + h * 0.16
    d.line([jx - 9, jy, jx + 9, jy], fill=GOLD, width=2)
    d.line([jx, jy - 9, jx, jy + 9], fill=GOLD, width=2)
    for tx, ty, s in [(0.80, 0.82, 0.10), (0.88, 0.88, 0.07), (0.72, 0.90, 0.06)]:
        d.polygon([(x + w * tx, y + h * ty), (x + w * (tx + s), y + h * ty),
                   (x + w * (tx + s / 2), y + h * (ty - s * 0.7))], fill=SLATE_L)

def scene_black_friday(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    bx, by, bw, bh = x + w * 0.10, y + h * 0.30, w * 0.80, h * 0.58
    d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
    for i in range(5):
        col = BRICK if i % 2 == 0 else PAPER_W
        d.rectangle([bx + i * bw / 5, by, bx + (i + 1) * bw / 5, by + bh * 0.22], fill=col)
    d.rectangle([bx + bw * 0.10, by + bh * 0.40, bx + bw * 0.34, by + bh * 0.80], fill=(11, 21, 32))
    d.rectangle([bx + bw * 0.56, by + bh * 0.40, bx + bw * 0.80, by + bh * 0.80], fill=SEA)
    d.line([bx + bw * 0.10, by + bh * 0.20, bx + bw * 0.30, by + bh * 0.34,
            bx + bw * 0.52, by + bh * 0.22, bx + bw * 0.72, by + bh * 0.36],
           fill=GOLD, width=3)
    d.polygon([(x + w * 0.66, y + h * 0.10), (x + w * 0.78, y + h * 0.10),
               (x + w * 0.72, y + h * 0.26)], fill=GOLD)
    d.text((x + w * 0.68, y + h * 0.11), "$", font=F(SANS_B, 12), fill=(11, 21, 32))

def scene_stock_exchange(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    bx, by, bw, bh = x + w * 0.10, y + h * 0.42, w * 0.80, h * 0.46
    d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
    d.polygon([(bx - 6, by), (bx + bw / 2, by - h * 0.18), (bx + bw + 6, by)], fill=BRICK)
    for i in range(4):
        cx = bx + bw * (0.10 + i * 0.22)
        d.rectangle([cx, by + bh * 0.14, cx + bw * 0.10, by + bh * 0.92], fill=PAPER_W)
    for i, (bhgt, col) in enumerate([(0.22, LEAF), (0.34, GOLD), (0.48, LEAF)]):
        px = x + w * (0.58 + i * 0.13)
        d.rectangle([px, y + h * (0.42 - bhgt), px + w * 0.09, y + h * 0.42], fill=col)
    d.line([x + w * 0.56, y + h * 0.36, x + w * 0.68, y + h * 0.24,
            x + w * 0.80, y + h * 0.28, x + w * 0.92, y + h * 0.12], fill=GOLD, width=3)
    d.polygon([(x + w * 0.92, y + h * 0.12), (x + w * 0.86, y + h * 0.12),
               (x + w * 0.92, y + h * 0.20)], fill=GOLD)

def scene_shield_missile(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    sx, sy = x + w * 0.42, y + h * 0.50
    d.polygon([(sx - w * 0.20, sy - h * 0.28), (sx + w * 0.20, sy - h * 0.28),
               (sx + w * 0.20, sy + h * 0.08), (sx, sy + h * 0.34),
               (sx - w * 0.20, sy + h * 0.08)], fill=SEA, outline=PAPER_W)
    d.line([sx, sy - h * 0.16, sx, sy + h * 0.16], fill=PAPER_W, width=3)
    d.line([sx - w * 0.10, sy, sx + w * 0.10, sy], fill=PAPER_W, width=3)
    mx, my = x + w * 0.82, y + h * 0.16
    d.polygon([(mx, my), (mx - w * 0.10, my + h * 0.22), (mx - w * 0.04, my + h * 0.26),
               (mx + w * 0.02, my + h * 0.12)], fill=BRICK)
    d.polygon([(mx - w * 0.10, my + h * 0.22), (mx - w * 0.14, my + h * 0.30),
               (mx - w * 0.06, my + h * 0.28)], fill=FLAME)
    star(d, sx + w * 0.20, sy - h * 0.24, h * 0.16, h * 0.07, 8, GOLD)

def scene_three_ballots(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    cols = [(91, 141, 239), (34, 197, 94), (232, 177, 60)]
    for i, col in enumerate(cols):
        bx = x + w * (0.08 + i * 0.30)
        bw, bh = w * 0.24, h * 0.52
        by = y + h * 0.36
        d.rectangle([bx, by, bx + bw, by + bh], fill=SAND)
        d.rectangle([bx - 3, by - 8, bx + bw + 3, by + 2], fill=col)
        d.line([bx + bw * 0.24, by + bh * 0.60, bx + bw * 0.42, by + bh * 0.78,
                bx + bw * 0.78, by + bh * 0.30], fill=col, width=3)

def scene_heli_valley(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    d.polygon([(x, y + h), (x + w * 0.30, y + h * 0.28), (x + w * 0.55, y + h)], fill=(24, 38, 54))
    d.polygon([(x + w * 0.45, y + h), (x + w * 0.72, y + h * 0.18), (x + w, y + h)], fill=(38, 56, 78))
    d.polygon([(x + w * 0.30, y + h * 0.28), (x + w * 0.26, y + h * 0.38),
               (x + w * 0.34, y + h * 0.38)], fill=PAPER_W)
    hx, hy = x + w * 0.50, y + h * 0.42
    d.ellipse([hx - w * 0.16, hy - h * 0.10, hx + w * 0.16, hy + h * 0.10], fill=BRICK)
    d.line([hx + w * 0.14, hy, hx + w * 0.30, hy - h * 0.04], fill=BRICK, width=4)
    d.line([hx - w * 0.22, hy - h * 0.16, hx + w * 0.22, hy - h * 0.16], fill=PAPER_W, width=3)
    d.line([hx - w * 0.08, hy + h * 0.10, hx - w * 0.08, hy + h * 0.20], fill=PAPER_W, width=3)
    d.line([hx + w * 0.08, hy + h * 0.10, hx + w * 0.08, hy + h * 0.20], fill=PAPER_W, width=3)
    for cx, cy, r in [(0.22, 0.62, 0.07), (0.30, 0.70, 0.05), (0.16, 0.72, 0.05)]:
        d.ellipse([x + w * cx - h * r, y + h * cy - h * r,
                   x + w * cx + h * r, y + h * cy + h * r], fill=SLATE_L)

def scene_empty_plate(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    cx, cy, r = x + w * 0.42, y + h * 0.52, h * 0.30
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=PAPER_W)
    d.ellipse([cx - r * 0.62, cy - r * 0.62, cx + r * 0.62, cy + r * 0.62],
              outline=SLATE_L, width=2)
    for sx in (0.72, 0.82, 0.90):
        px = x + w * sx
        d.line([px, y + h * 0.86, px + 4, y + h * 0.30], fill=GOLD, width=2)
        for gy in (0.34, 0.46, 0.58):
            d.ellipse([px + 2, y + h * gy - 2, px + 8, y + h * gy + 2], fill=GOLD)
    d.line([x + w * 0.08, y + h * 0.88, x + w * 0.30, y + h * 0.80,
            x + w * 0.52, y + h * 0.90], fill=(11, 21, 32), width=2)

def scene_power_pole(d, x, y, w, h):
    d.rectangle([x, y, x + w, y + h], fill=SCENE_BG)
    d.ellipse([x + w * 0.08, y + h * 0.06, x + w * 0.58, y + h * 0.24], fill=(24, 38, 54))
    d.ellipse([x + w * 0.48, y + h * 0.02, x + w * 0.92, y + h * 0.20], fill=(38, 56, 78))
    d.line([x + w * 0.42, y + h * 0.94, x + w * 0.56, y + h * 0.22], fill=(11, 21, 32), width=5)
    d.line([x + w * 0.38, y + h * 0.30, x + w * 0.66, y + h * 0.26], fill=(11, 21, 32), width=4)
    d.line([x + w * 0.10, y + h * 0.34, x + w * 0.38, y + h * 0.30], fill=SLATE_L, width=2)
    d.line([x + w * 0.66, y + h * 0.26, x + w * 0.94, y + h * 0.20], fill=SLATE_L, width=2)
    d.line([x + w * 0.14, y + h * 0.44, x + w * 0.40, y + h * 0.40], fill=SLATE_L, width=2)
    for rx in (0.16, 0.30, 0.70, 0.84):
        d.line([x + w * rx, y + h * 0.52, x + w * (rx - 0.04), y + h * 0.66],
               fill=SLATE_L, width=2)
    d.ellipse([x + w * 0.30, y + h * 0.86, x + w * 0.70, y + h * 0.94], fill=SEA)

SCENES = {
    "school_blast": scene_school_blast,
    "ballot_jets": scene_ballot_jets,
    "drone_night": scene_drone_night,
    "parliament": scene_parliament,
    "wedding_house": scene_wedding_house,
    "clinic": scene_clinic,
    "black_friday": scene_black_friday,
    "stock_exchange": scene_stock_exchange,
    "shield_missile": scene_shield_missile,
    "three_ballots": scene_three_ballots,
    "heli_valley": scene_heli_valley,
    "empty_plate": scene_empty_plate,
    "power_pole": scene_power_pole,
}

def draw_hero_image(d, x, y, w, hero):
    d.rectangle([x, y, x + w, y + HERO_IMG_H], fill=SCENE_BG)
    d.rectangle([x, y, x + w, y + BANNER_H], fill=BANNER_BG)
    d.rectangle([x, y, x + 5, y + BANNER_H], fill=ACCENT)
    f_b = F(SANS_B, F_BANNER)
    fit(d, hero["banner"], f_b, w - 16, 1, f"banner-{hero['n']}")
    d.text((x + 12, y + 5), hero["banner"], font=f_b, fill=INK)
    SCENES[hero["scene"]](d, x, y + BANNER_H, w, HERO_IMG_H - BANNER_H)

def draw_card_image(d, x, y, w, card):
    d.rectangle([x, y, x + w, y + CARD_IMG_H], fill=SCENE_BG)
    SCENES[card["scene"]](d, x, y, w, CARD_IMG_H)

# ---- rakit halaman ----
def build():
    land = load_land()
    img = Image.new("RGB", (W, H), PAGE)
    d = ImageDraw.Draw(img)
    y = draw_header(d, MARGIN)
    y += 8
    col_w = (CW - 2 * GAP) // 3
    y_end = y
    for i, hero in enumerate(HEROES):
        hx = MARGIN + i * (col_w + GAP)
        draw_hero_image(d, hx, y + 16, col_w, hero)
        yy = draw_hero_text(d, hx, y, col_w, hero)
        y_end = max(y_end, yy)
    y = y_end + 10
    card_w = (CW - 4 * GAP) // 5
    for r in range(2):
        y_row = y
        for c in range(5):
            card = CARDS[r * 5 + c]
            cx = MARGIN + c * (card_w + GAP)
            draw_card_image(d, cx, y, card_w, card)
            yy = draw_card_text(d, cx, y, card_w, card)
            y_row = max(y_row, yy)
        y = y_row + 10
    y -= 10
    y += 10
    list_w = CW - MAP_W - GAP
    ym, _pins = draw_map(d, MARGIN, y, land)
    yl = draw_list(d, MARGIN + MAP_W + GAP, y, list_w)
    y = max(ym, yl) + 7
    y = draw_datecheck_footer(d, y)
    return img, y

def main():
    img, end_y = build()
    if FAILS:
        print(f"FIT-CHECK GAGAL ({len(FAILS)}):", file=sys.stderr)
        for f in FAILS:
            print(f"  {f}", file=sys.stderr)
        sys.exit(1)
    if end_y > 1004:
        print(f"END-Y {end_y} > 1004: halaman meluber", file=sys.stderr)
        sys.exit(1)
    out = os.path.join(HERE, "entry.png")
    img.save(out, optimize=True, compress_level=9)
    data = open(out, "rb").read()
    print(f"entry.png: {img.size[0]}x{img.size[1]}, {len(data)} byte, "
          f"sha256 {hashlib.sha256(data).hexdigest()}, end-y {end_y}")

if __name__ == "__main__":
    main()
