#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FastVer — une fenêtre « À propos » pour Fastfetch, inspirée de Winver (Windows 11)
et dessinée avec les composants Fluent de WinUI 3 (PySide6 + QFluentWidgets).

Le logo ASCII de Fastfetch est rendu en couleurs, la couleur d'accent s'adapte au
logo de votre système, un fond acrylique (fond d'écran flouté et teinté) habille la fenêtre, et les
spécifications complètes se déplient comme dans Paramètres > Système > Informations système.

Installation :
    pip install PySide6-Fluent-Widgets
    (sinon FastVer propose de l'installer lui-même au premier lancement)

Utilisation :
    python fastver.py                  lit votre système via Fastfetch
    python fastver.py --demo           données de démonstration (sans Fastfetch)
    python fastver.py --theme dark     thème : auto (défaut) | light | dark
    python fastver.py --accent system  accent : logo (défaut) | system | #RRGGBB
    python fastver.py --backdrop solid fond uni au lieu de l'acrylique
    python fastver.py --wallpaper IMG  image à flouter pour l'acrylique (défaut : fond d'écran)
    python fastver.py --expand         ouvre directement les spécifications
    python fastver.py --fastfetch C:\\outils\\fastfetch.exe
    python fastver.py --lang en        langue pour cette session : auto | fr | en
    python fastver.py --cli            version en ligne de commande, sans fenêtre ni Qt
                                       (aide : --cli --help ; sous Windows : FastVer-cli.exe)

Réglages (roue dentée, en bas de la fenêtre) : langue, vérification et mise à jour de
Fastfetch et de FastVer, manuellement ou automatiquement au démarrage. Ils sont enregistrés
dans %APPDATA%\\FastVer\\settings.json (Windows) ou ~/.config/FastVer/settings.json.

Raccourcis : Entrée / Échap = fermer · F5 = actualiser · Ctrl+Maj+C = tout copier
             D = déplier / replier les spécifications · T = changer de thème
Astuce : cliquez sur le logo.

──────────────────────────────────────────────────────────────────────────────

FastVer — an “About” window for Fastfetch, inspired by Winver (Windows 11)
and drawn with the Fluent components of WinUI 3 (PySide6 + QFluentWidgets).

Fastfetch's ASCII logo is rendered in color, the accent color adapts to your
system's logo, an acrylic background (blurred, tinted wallpaper) dresses the window, and the
full specifications expand like in Settings > System > About.

Installation:
    pip install PySide6-Fluent-Widgets
    (otherwise FastVer offers to install it by itself on first launch)

Usage:
    python fastver.py                  reads your system through Fastfetch
    python fastver.py --demo           sample data (without Fastfetch)
    python fastver.py --theme dark     theme: auto (default) | light | dark
    python fastver.py --accent system  accent: logo (default) | system | #RRGGBB
    python fastver.py --backdrop solid solid background instead of the acrylic
    python fastver.py --wallpaper IMG  image to blur for the acrylic (default: wallpaper)
    python fastver.py --expand         opens the specifications right away
    python fastver.py --fastfetch C:\\tools\\fastfetch.exe
    python fastver.py --lang en        language for this session: auto | fr | en
    python fastver.py --cli            command-line version, without a window or Qt
                                       (help: --cli --help; on Windows: FastVer-cli.exe)

Settings (gear button, at the bottom of the window): language, checking and updating
Fastfetch and FastVer, manually or automatically at startup. They are saved
in %APPDATA%\\FastVer\\settings.json (Windows) or ~/.config/FastVer/settings.json.

Shortcuts: Enter / Esc = close · F5 = refresh · Ctrl+Shift+C = copy everything
           D = expand / collapse the specifications · T = switch theme
Tip: click the logo.

"""

import argparse
import colorsys
import ctypes
import datetime
import functools
import getpass
import glob
import importlib.util
import json
import locale
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
import threading
import time
import traceback
if os.name == "nt":
    import winreg
else:
    import pwd
if sys.platform == "darwin":
    import plistlib   # fond d'écran de macOS 14 et plus / macOS 14+ wallpaper
    import sqlite3    # fond d'écran de macOS 13 et avant / macOS 13 and earlier wallpaper
    # Lancée depuis le Finder, une appli reçoit un PATH minimal (/usr/bin:/bin:/usr/sbin:/sbin) : les dossiers
    # de Homebrew sont ajoutés à la fin, pour trouver fastfetch et brew (mise à jour de Fastfetch).
    # Launched from the Finder, an app gets a minimal PATH (/usr/bin:/bin:/usr/sbin:/sbin): the Homebrew folders
    # are appended, to find fastfetch and brew (Fastfetch update).
    _path = (os.environ.get("PATH") or "/usr/bin:/bin:/usr/sbin:/sbin").split(os.pathsep)
    os.environ["PATH"] = os.pathsep.join(_path + [d for d in ("/opt/homebrew/bin", "/opt/homebrew/sbin",
                                                              "/usr/local/bin") if d not in _path])
# Tous les modules de la bibliothèque standard sont chargés avant Qt (cf. Python 3.15, où le système d'import
# de PySide6 casse certains imports différés) : aucun import ne doit avoir lieu dans une fonction appelée une fois
# Qt chargé. Les modules réseau (urllib, ssl, hashlib…) sont chargés juste avant Qt pour la fenêtre, et à la
# demande seulement en mode CLI, qui n'en a besoin que pour --check et --update (voir load_network).
# Every standard-library module is loaded before Qt (see Python 3.15, where PySide6's import system breaks some
# deferred imports): no import may happen inside a function called once Qt is loaded. The network modules
# (urllib, ssl, hashlib…) are loaded just before Qt for the window, and only on demand in CLI mode, which needs
# them only for --check and --update (see load_network).


def load_network():
    """Modules réseau et d'empreintes (mises à jour). / Network and checksum modules (updates)."""
    global hashlib, hmac, ssl, urllib
    import hashlib
    import hmac
    import http.client  # noqa: F401 — utilisé en interne par urllib / used internally by urllib
    import ssl
    import urllib.error
    import urllib.parse
    import urllib.request

APP_NAME = "FastVer"
APP_VERSION = "1.5.0"   # version publiée (comparée aux releases GitHub pour la mise à jour)
                        # published version (compared with GitHub releases for updates)
BUILD = "2026-12-07-a"  # change à chaque correctif : permet de vérifier quelle version tourne
                        # changes with every fix: lets you check which version is running
# Nouveautés affichées dans la fenêtre « Nouveautés de la v… » (la plus récente en premier).
# Ajouter une entrée à chaque nouvelle version ; seule celle d'APP_VERSION est montrée.
# What's new, shown in the “What's new in v…” window (most recent first).
# Add an entry with every new version; only the APP_VERSION one is shown.
CHANGELOG = {
    "1.5.0": {
        "fr": ["Neofetch : nouveau réglage « Outil d'infos système » pour choisir entre Fastfetch et Neofetch. "
               "FastVer utilise de préférence neowofetch, la version maintenue de Neofetch livrée avec hyfetch, "
               "sinon Neofetch lui-même.",
               "Les réglages indiquent quels outils sont installés ; si l'outil choisi manque, FastVer explique "
               "comment l'installer et propose de revenir à Fastfetch en un clic.",
               "Mode console : options --engine fastfetch|neofetch et --neofetch CHEMIN ; la sortie JSON indique "
               "l'outil utilisé (engine, engine_version)."],
        "en": ["Neofetch: new “System info tool” setting to choose between Fastfetch and Neofetch. FastVer prefers "
               "neowofetch, the maintained version of Neofetch shipped with hyfetch, otherwise Neofetch itself.",
               "Settings show which tools are installed; if the chosen tool is missing, FastVer explains how to "
               "install it and offers to switch back to Fastfetch in one click.",
               "Console mode: --engine fastfetch|neofetch and --neofetch PATH options; the JSON output names the "
               "tool used (engine, engine_version)."],
    },
    "1.4.6": {
        "fr": ["macOS : correction de l'erreur CERTIFICATE_VERIFY_FAILED. FastVer ne pouvait pas joindre GitHub sur "
               "un Mac (vérification des mises à jour de FastVer et de Fastfetch) : il utilise maintenant les "
               "certificats de macOS."],
        "en": ["macOS: fixed the CERTIFICATE_VERIFY_FAILED error. FastVer couldn't reach GitHub on a Mac "
               "(update checks for FastVer and Fastfetch): it now uses macOS's certificates."],
    },
    "1.4.5": {
        "fr": ["macOS : nouvelle version pour les Mac Apple Silicon (FastVer-macos-arm64.dmg, macOS 14 ou plus), "
               "avec Fastfetch installé par Homebrew (brew install fastfetch).",
               "macOS : le fond acrylique reprend le fond d'écran sans demander d'autorisation, et FastVer trouve "
               "Fastfetch même lancé depuis le Finder.",
               "macOS : polices du système, sans délai au démarrage."],
        "en": ["macOS: new build for Apple Silicon Macs (FastVer-macos-arm64.dmg, macOS 14 or later), with "
               "Fastfetch installed through Homebrew (brew install fastfetch).",
               "macOS: the acrylic background uses the wallpaper without asking for any permission, and FastVer "
               "finds Fastfetch even when launched from the Finder.",
               "macOS: system fonts, with no startup delay."],
    },
    "1.4.4": {
        "fr": ["Windows sur ARM : versions natives FastVer-arm64.exe et FastVer-cli-arm64.exe. Sur un PC ARM, la "
               "mise à jour installe d'elle-même la version native, y compris depuis l'exe x64.",
               "Linux ARM 64 bits (aarch64) : AppImage, paquet .deb et paquet .rpm (glibc 2.39 ou plus : Ubuntu "
               "24.04, Debian 13, Fedora 40, RHEL 10 et plus récentes).",
               "Paquets .deb (Debian, Ubuntu) et .rpm (Fedora, RHEL, openSUSE) : installation par le gestionnaire "
               "de paquets, avec l'entrée de menu et les commandes fastver et fastver-cli."],
        "en": ["Windows on ARM: native FastVer-arm64.exe and FastVer-cli-arm64.exe. On an ARM PC, the update "
               "installs the native build by itself, including from the x64 exe.",
               "64-bit ARM Linux (aarch64): AppImage, .deb package and .rpm package (glibc 2.39 or later: Ubuntu "
               "24.04, Debian 13, Fedora 40, RHEL 10 and newer).",
               ".deb (Debian, Ubuntu) and .rpm (Fedora, RHEL, openSUSE) packages: installed through the package "
               "manager, with the menu entry and the fastver and fastver-cli commands."],
    },
    "1.4.3": {
        "fr": ["Démarrage plus rapide : Fastfetch est lu pendant que l'interface se charge, et la fenêtre s'affiche "
               "le plus souvent directement avec vos informations.",
               "Fond acrylique calculé jusqu'à 3 fois plus vite, surtout sur les écrans 4K.",
               "Résultats des vérifications et des mises à jour affichés dès qu'ils arrivent.",
               "Windows : la recherche de Fastfetch dans winget n'est plus refaite à chaque démarrage.",
               "Version en ligne de commande plus légère : les modules réseau ne sont chargés que pour --check "
               "et --update."],
        "en": ["Faster startup: Fastfetch is read while the interface loads, and the window usually opens straight "
               "away with your information.",
               "Acrylic background computed up to 3 times faster, especially on 4K screens.",
               "Check and update results shown as soon as they arrive.",
               "Windows: Fastfetch is no longer looked up in winget at every startup.",
               "Lighter command-line version: network modules are only loaded for --check and --update."],
    },
    "1.4.2": {
        "fr": ["Sécurité : les caractères de contrôle sont retirés des informations du système avant l'affichage.",
               "Sécurité : seules les pages github.com sont ouvertes dans le navigateur, et la mise à jour ne peut plus "
               "être détournée vers un autre serveur.",
               "Réparation des dépendances plus légère (PySide6-Essentials), avec des versions testées et un délai maximal.",
               "Fichiers publiés avec une attestation de provenance signée par GitHub, et outils de compilation vérifiés."],
        "en": ["Security: control characters are removed from system information before display.",
               "Security: only github.com pages are opened in the browser, and the update can no longer be "
               "diverted to another server.",
               "Lighter dependency repair (PySide6-Essentials), with tested versions and a time limit.",
               "Released files come with a GitHub-signed provenance attestation, and build tools are verified."],
    },
    "1.4.1": {
        "fr": ["Sécurité : fastfetch, winget, scoop et choco ne sont plus cherchés dans le dossier courant (Windows).",
               "Sécurité : les valeurs de Fastfetch et les messages sont affichés en texte brut, jamais comme du HTML.",
               "Le journal est rangé dans votre dossier personnel sous Linux et macOS (plus dans /tmp).",
               "Une mise à jour interrompue (disque plein) ne laisse plus de fichier partiel.",
               "Le lien github.com/Bulls64/FastVer des Réglages est cliquable."],
        "en": ["Security: fastfetch, winget, scoop and choco are no longer searched for in the current folder (Windows).",
               "Security: Fastfetch values and messages are shown as plain text, never as HTML.",
               "The log now lives in your home folder on Linux and macOS (no longer in /tmp).",
               "An interrupted update (disk full) no longer leaves a partial file behind.",
               "The github.com/Bulls64/FastVer link in Settings is clickable."],
    },
    "1.4.0": {
        "fr": ["Nouvelle fenêtre « Nouveautés » : elle s'ouvre au premier démarrage d'une nouvelle version, "
               "et à tout moment depuis les Réglages.",
               "Réglage pour ne plus l'afficher automatiquement au démarrage.",
               "En-tête de la fenêtre principale aligné à gauche, façon Windows 11 : logo, nom du système "
               "et pastilles mieux espacés."],
        "en": ["New “What's new” window: it opens on the first launch of a new version, "
               "and any time from Settings.",
               "Setting to stop showing it automatically at startup.",
               "Main window header left-aligned, Windows 11 style: logo, system name "
               "and tags better spaced."],
    },
    "1.3.0": {
        "fr": ["Version en ligne de commande : fastver --cli, et FastVer-cli.exe sous Windows.",
               "Sortie en couleurs, sortie JSON (--json), vérification et mise à jour depuis le terminal."],
        "en": ["Command-line version: fastver --cli, and FastVer-cli.exe on Windows.",
               "Colored output, JSON output (--json), checking and updating from the terminal."],
    },
}

UPDATE_REPO = "Bulls64/FastVer"   # dépôt GitHub où publier les nouvelles versions (assets « fastver.py »,
                                  # « FastVer.exe » et leurs empreintes « .sha256 »)
                                  # GitHub repository where new versions are published (assets “fastver.py”,
                                  # “FastVer.exe” and their “.sha256” checksums)
FF_REPO = "fastfetch-cli/fastfetch"
FF_WINGET_ID = "Fastfetch-cli.Fastfetch"
# FASTVER_GITHUB_API ne sert qu'aux tests, avec un faux serveur local : toute autre adresse est ignorée, pour qu'une
# variable d'environnement ne puisse pas détourner la mise à jour automatique vers un autre serveur.
# FASTVER_GITHUB_API is only for tests, with a fake local server: any other address is ignored, so that an
# environment variable can't divert the automatic update to another server.
GITHUB_API = os.environ.get("FASTVER_GITHUB_API", "").rstrip("/")
if not GITHUB_API.startswith("http://127.0.0.1"):
    GITHUB_API = "https://api.github.com"
FASTFETCH_URL = "https://github.com/fastfetch-cli/fastfetch"
LICENSE_URL = FASTFETCH_URL + "/blob/dev/LICENSE"
# Neofetch (archivé en 2024) et neowofetch, sa copie maintenue livrée avec hyfetch : même sortie, même licence MIT.
# Neofetch (archived in 2024) and neowofetch, its maintained copy shipped with hyfetch: same output, same MIT license.
HYFETCH_URL = "https://github.com/hykilpikonna/hyfetch"
NEOFETCH_LICENSE_URL = "https://github.com/dylanaraps/neofetch/blob/master/LICENSE.md"
HYFETCH_LICENSE_URL = HYFETCH_URL + "/blob/master/LICENSE.md"
ENGINES = ("fastfetch", "neofetch")   # outil d'infos système (réglage « engine ») / system info tool (“engine” setting)
JSON_STRUCTURE = "Title:OS:Host:Kernel:Uptime:Packages:Shell:DE:WM:Terminal:CPU:GPU:Memory:Swap:Disk:Locale"
FROZEN = bool(getattr(sys, "frozen", False))  # vrai dans FastVer.exe et l'AppImage (PyInstaller)
                                               # true inside FastVer.exe and the AppImage (PyInstaller)
# Chemin du fichier .AppImage lancé (variable posée par l'AppImage elle-même), sinon None.
# Path of the launched .AppImage file (variable set by the AppImage itself), otherwise None.
APPIMAGE = os.environ.get("APPIMAGE") if FROZEN and sys.platform.startswith("linux") else None
# Forme de FastVer en cours d'exécution : « exe » (Windows), « appimage » (Linux), « script » (fastver.py),
# ou « frozen » (compilé mais pas empaqueté : mises à jour via la page de la version seulement).
# Form of the running FastVer: “exe” (Windows), “appimage” (Linux), “script” (fastver.py),
# or “frozen” (compiled but not packaged: updates through the release page only).
PACKAGE = ("exe" if os.name == "nt" else "appimage" if APPIMAGE else "frozen") if FROZEN else "script"
if PACKAGE == "exe" and "cli" in os.path.basename(sys.executable).lower():
    PACKAGE = "exe-cli"   # FastVer-cli.exe : version console, sans Qt / console version, without Qt


def windows_arm64():
    """Vrai si Windows tourne sur un processeur ARM64, même quand FastVer est l'exe x64 émulé : seul
    IsWow64Process2 donne l'architecture réelle (platform.machine() répond « AMD64 » sous émulation).
    True if Windows runs on an ARM64 processor, even when FastVer is the emulated x64 exe: only
    IsWow64Process2 gives the real architecture (platform.machine() answers “AMD64” under emulation)."""
    if os.name != "nt":
        return False
    try:
        k32 = ctypes.windll.kernel32
        process, native = ctypes.c_ushort(), ctypes.c_ushort()
        if k32.IsWow64Process2(ctypes.c_void_p(k32.GetCurrentProcess()), ctypes.byref(process),
                               ctypes.byref(native)):
            return native.value == 0xAA64   # IMAGE_FILE_MACHINE_ARM64
    except (AttributeError, OSError):       # Windows 10 avant 1709 / Windows 10 before 1709
        pass
    return platform.machine().upper() == "ARM64"


# Fichiers à télécharger lors d'une mise à jour, par ordre de préférence, et nom de la copie gardée de
# l'ancienne version. Sur un PC ARM64, l'exe natif est préféré (l'exe x64 émulé passe ainsi au natif) ;
# l'exe x64 reste le repli pour une release qui n'aurait pas de version ARM64.
# Files to download when updating, in order of preference, and name of the copy kept of the old version.
# On an ARM64 PC the native exe is preferred (the emulated x64 exe thus moves to native); the x64 exe stays
# the fallback for a release without an ARM64 build.
_ARM = ("-arm64",) if PACKAGE in ("exe", "exe-cli") and windows_arm64() else ()
APP_ASSETS, BACKUP_NAME = {
    "exe": (tuple(f"FastVer{a}.exe" for a in _ARM + ("",)), "FastVer-{v}.bak.exe"),
    "exe-cli": (tuple(f"FastVer-cli{a}.exe" for a in _ARM + ("",)), "FastVer-cli-{v}.bak.exe"),
    "appimage": ((f"FastVer-{platform.machine()}.AppImage",), "FastVer-{v}.bak.AppImage"),
    "script": (("fastver.py",), "fastver-{v}.bak.py"),
}.get(PACKAGE, ((), None))
if FROZEN and sys.platform.startswith("linux"):
    # PyInstaller fait pointer LD_LIBRARY_PATH vers ses propres bibliothèques : les programmes lancés par
    # FastVer (fastfetch, navigateur, gsettings…) les chargeraient à la place de celles du système et
    # pourraient planter. On rétablit la valeur d'origine pour eux ; FastVer lui-même n'est pas affecté.
    # PyInstaller points LD_LIBRARY_PATH at its own libraries: programs started by FastVer (fastfetch,
    # browser, gsettings…) would load them instead of the system's and could crash. Restore the original
    # value for them; FastVer itself isn't affected.
    _orig = os.environ.pop("LD_LIBRARY_PATH_ORIG", None)
    if _orig:
        os.environ["LD_LIBRARY_PATH"] = _orig
    else:
        os.environ.pop("LD_LIBRARY_PATH", None)
NO_WINDOW = {"creationflags": 0x08000000} if os.name == "nt" else {}  # CREATE_NO_WINDOW
def _log_dir():
    """Dossier du journal, propre à l'utilisateur : %TEMP% sous Windows, ~/Library/Logs/FastVer sous macOS,
    ~/.cache/FastVer ailleurs (pas /tmp, partagé entre utilisateurs : un autre compte pourrait y créer le fichier).
    Log folder, specific to the user: %TEMP% on Windows, ~/Library/Logs/FastVer on macOS,
    ~/.cache/FastVer elsewhere (not /tmp, shared between users: another account could create the file there)."""
    if os.name == "nt":
        return tempfile.gettempdir()
    if sys.platform == "darwin":
        return os.path.expanduser("~/Library/Logs/FastVer")
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "FastVer")


LOG_PATH = os.path.join(_log_dir(), "fastver.log")
LOG_MAX = 512 * 1024   # au-delà, le journal est renommé en fastver.log.1 (un seul ancien journal gardé)
                       # beyond this, the log is renamed to fastver.log.1 (only one old log kept)
APP_PATH = os.path.abspath(APPIMAGE or (sys.executable if FROZEN else __file__))  # fichier lancé
                                                                                   # launched file


def write_log(text):
    try:
        os.makedirs(os.path.dirname(LOG_PATH), mode=0o700, exist_ok=True)
        if os.path.getsize(LOG_PATH) > LOG_MAX:
            os.replace(LOG_PATH, LOG_PATH + ".1")
    except OSError:
        pass
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(f"\n=== {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ===\n{text}\n")
    except Exception:
        pass


# ════════════════════════════════════════════════════════════════════════════
#  Réglages (fichier JSON dans le dossier de configuration de l'utilisateur)
#  Settings (JSON file in the user's configuration folder)
# ════════════════════════════════════════════════════════════════════════════

def config_dir():
    if os.environ.get("FASTVER_CONFIG_DIR"):
        return os.environ["FASTVER_CONFIG_DIR"]
    if os.name == "nt":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, APP_NAME)


class Settings(dict):
    DEFAULTS = {"language": "auto", "engine": "fastfetch", "fastfetch_auto_update": False,
                "app_auto_update": False, "whats_new_auto": True, "whats_new_seen": ""}

    def __init__(self):
        super().__init__(self.DEFAULTS)
        self.path = os.path.join(config_dir(), "settings.json")
        try:
            with open(self.path, encoding="utf-8") as f:
                saved = json.load(f)
            if isinstance(saved, dict):
                self.update({k: v for k, v in saved.items() if k in self.DEFAULTS})
        except FileNotFoundError:
            pass
        except Exception as e:
            write_log(f"Réglages illisibles ({self.path}) : {e!r} — valeurs par défaut utilisées")
        if self["language"] not in ("auto", "fr", "en"):
            self["language"] = "auto"
        if self["engine"] not in ENGINES:
            self["engine"] = "fastfetch"

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(dict(self), f, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception as e:
            write_log(f"Impossible d'enregistrer les réglages ({self.path}) : {e!r}")


# ════════════════════════════════════════════════════════════════════════════
#  Traduction (français / anglais)
#  Translation (French / English)
# ════════════════════════════════════════════════════════════════════════════

STRINGS = {
    "fr": {
        # Fenêtre principale
        # Main window
        "about_fastfetch": "À propos de Fastfetch",
        "about": "À propos de {name}",
        "loading": "Interrogation de votre système…",
        "ff_missing_title": "Fastfetch est introuvable",
        "ff_missing_msg": "Installez Fastfetch (winget install fastfetch, scoop install fastfetch, "
                          "brew install fastfetch, ou le gestionnaire de paquets de votre distribution), "
                          "puis relancez FastVer. Vous pouvez aussi indiquer son chemin avec --fastfetch.",
        "ff_failed_title": "Fastfetch n'a pas pu répondre",
        "ff_no_data": "Fastfetch n'a renvoyé aucune donnée.",
        "tool_failed_title": "{tool} n'a pas pu répondre",
        "tool_no_data": "{tool} n'a renvoyé aucune donnée.",
        "nf_missing_title": "Neofetch est introuvable",
        "nf_missing_msg": "Installez neowofetch, la version maintenue de Neofetch livrée avec hyfetch "
                          "(pipx install hyfetch, brew install hyfetch, ou le paquet hyfetch de votre distribution ; "
                          "sous Windows, pip install hyfetch avec Git for Windows), ou Neofetch lui-même, puis "
                          "actualisez. Vous pouvez aussi indiquer son chemin avec --neofetch, ou revenir à Fastfetch "
                          "dans les réglages.",
        "get_neowofetch": "Obtenir neowofetch",
        "use_fastfetch": "Utiliser Fastfetch",
        "exit_code": "code de sortie {code}",
        "get_fastfetch": "Obtenir Fastfetch",
        "demo_mode": "Mode démo",
        "close": "Fermer",
        "demo_tag": "Démo",
        "demo_user": "Utilisateur de démonstration",
        "copyright": "© {year} {owner}. Tous droits réservés.",
        "license": "Ce produit est concédé sous licence selon les {link} à :",
        "license_link": "termes de la licence MIT de {tool}",
        "specs_title": "Spécifications de l'appareil",
        "specs_sub": "{n} éléments · cliquez sur une ligne pour la copier",
        "copy": "Copier",
        "copied": "Copié",
        "copied_default": "Copié dans le presse-papiers.",
        "copied_row": "« {key} » copié dans le presse-papiers.",
        "copied_all": "Toutes les spécifications ont été copiées.",
        "status_demo": "Mode démo · données fictives",
        "status_refreshed": "actualisé à {time}",
        "refresh": "Actualiser",
        "ok": "OK",
        "theme_tip": "Thème clair / sombre (T)",
        "settings_tip": "Réglages",
        "click_me": "Cliquez-moi",
        "device_name": "Nom de l'appareil",
        "version_build": "Version {ver} (build {build})",
        "build_only": "Build {build}",
        "version_kernel": "Version {ver} (noyau {kern})",
        "kernel_only": "Noyau {kern}",
        "version": "Version {v}",
        "units": ("octets", "Kio", "Mio", "Gio", "Tio", "Pio"),
        "and": "et",
        "day": "jour", "days": "jours", "hour": "heure", "hours": "heures",
        "minute": "minute", "minutes": "minutes",
        # Réglages
        # Settings
        "settings": "Réglages",
        "settings_window": "Réglages de FastVer",
        "back": "Retour",
        "done": "Terminé",
        "general": "Général",
        "language": "Langue",
        "language_desc": "Langue de l'interface de FastVer",
        "lang_auto": "Langue du système",
        "engine": "Outil d'infos système",
        "engine_desc": "Programme qui lit les informations affichées par FastVer",
        "engine_found": "{tool} : installé",
        "engine_missing": "{tool} : introuvable",
        "group_fastfetch": "Fastfetch",
        "group_app": "Application FastVer",
        "auto_update": "Mise à jour automatique au démarrage",
        "auto_fastfetch_desc": "Installe la dernière version de Fastfetch à chaque lancement de FastVer",
        "auto_app_desc": "Installe la dernière version de FastVer à chaque lancement",
        "on": "Activé", "off": "Désactivé",
        "check": "Rechercher",
        "update": "Mettre à jour",
        "restart": "Redémarrer",
        "open_page": "Ouvrir la page",
        "ff_not_installed": "Fastfetch introuvable",
        "method_winget": "winget", "method_scoop": "Scoop", "method_choco": "Chocolatey",
        "method_brew": "Homebrew", "method_system": "paquet système", "method_manual": "installation manuelle",
        "st_idle": "Pas encore vérifié",
        "st_checking": "Recherche de mises à jour…",
        "st_uptodate": "À jour · dernière version : {latest}",
        "st_available": "Mise à jour disponible : {latest}",
        "st_hint": "Mise à jour disponible : {latest} · à installer avec « {cmd} »",
        "st_page": "Mise à jour disponible : {latest} · à télécharger sur la page de Fastfetch",
        "st_page_app": "Mise à jour disponible : {latest} · à télécharger sur la page de la version",
        "st_missing": "Dernière version : {latest} · Fastfetch n'est pas installé",
        "st_updating": "Mise à jour en cours…",
        "st_updated": "Mis à jour vers la version {latest}",
        "st_updated_restart": "Version {latest} installée · redémarrez FastVer pour l'utiliser",
        "st_dev": "Version plus récente que la dernière publiée ({latest})",
        "st_norelease": "Aucune version publiée sur github.com/{repo}",
        "st_error": "Échec : {msg}",
        "net_error": "GitHub injoignable ({err})",
        "rate_limited": "limite de requêtes GitHub atteinte, réessayez dans une heure",
        "bad_download": "le fichier téléchargé n'est pas une version valide de FastVer",
        "write_error": "impossible d'écrire {path} ({err})",
        "no_command": "aucune commande de mise à jour disponible pour cette installation",
        "toast_update": "Mise à jour",
        "toast_ff_updated": "Fastfetch a été mis à jour vers la version {v}.",
        "toast_ff_available": "Fastfetch {v} est disponible : installez-le depuis les réglages.",
        "toast_app_updated": "FastVer {v} est installé. Redémarrez FastVer pour l'utiliser.",
        "toast_failed": "La mise à jour automatique de {what} a échoué : {msg}",
        "toast_app_available": "FastVer {v} est disponible : téléchargez-le depuis les réglages.",
        "bad_checksum": "l'empreinte SHA-256 du fichier téléchargé ne correspond pas à celle publiée : "
                        "mise à jour refusée",
        "checksum_conflict": "les empreintes SHA-256 publiées pour {name} se contredisent : mise à jour refusée",
        "st_no_checksum": "Mise à jour disponible : {latest} · aucune empreinte SHA-256 publiée, "
                          "à télécharger sur la page de la version",
        "ff_not_yet": "{tool} ne propose pas encore la version {latest} (version installée : {local}). "
                      "Réessayez plus tard ou téléchargez-la sur la page de Fastfetch.",
        "group_backups": "Anciennes versions",
        "group_whats_new": "Nouveautés",
        "whats_new_title": "Nouveautés de la v{version}",
        "whats_new_desc": "Ce qui a changé dans cette version de FastVer",
        "whats_new_show": "Afficher",
        "whats_new_auto": "Afficher au démarrage",
        "whats_new_auto_desc": "Ouvre cette fenêtre au premier lancement de chaque nouvelle version",
        "whats_new_build": "Build {build}",
        "whats_new_none": "Corrections et améliorations diverses.",
        "close": "Fermer",
        "backups_title": "Copies de sauvegarde",
        "backups_desc": "{n} anciennes versions de FastVer gardées après des mises à jour · {size}",
        "backups_desc_1": "Une ancienne version de FastVer gardée après une mise à jour · {size}",
        "backups_delete": "Supprimer",
        "backups_deleted": "{n} copies supprimées.",
        "backups_deleted_1": "Copie supprimée.",
        "already_running": "FastVer est déjà ouvert.",
        # Démarrage, réparation des dépendances
        # Startup, dependency repair
        "fatal_title": "FastVer — erreur",
        "fatal_msg": "FastVer n'a pas pu démarrer.\n\n{tail}\n\nLe détail complet est dans :\n{log}",
        "deps_title": "FastVer — composants manquants",
        "deps_msg": "L'interface WinUI 3 de FastVer a besoin de PySide6 et de QFluentWidgets, qui ne sont "
                    "pas utilisables actuellement :\n\n{err}\n\nLes installer (ou les réparer) maintenant "
                    "avec pip ? (quelques minutes)",
        "deps_installing": "Installation de PySide6 et de QFluentWidgets…",
        "deps_repairing": "Réparation de PySide6 et de QFluentWidgets…",
        "deps_fail_title": "FastVer — échec de l'installation",
        "deps_fail_msg": "pip n'a pas pu installer {pkg}.\n\n{tail}\n\n{hint}\n\nDétails : {log}",
        "deps_locked": "Un fichier de PySide6 est encore utilisé par un autre programme Python. Fermez les "
                       "autres fenêtres FastVer, les terminaux Python et les éditeurs (VS Code, PyCharm…) "
                       "qui l'utilisent, puis cliquez sur Réessayer.",
        "deps_net": "Vérifiez votre connexion Internet et que Python {ver} est pris en charge par PySide6.",
        # Ligne de commande
        # Command line
        "cli_desc": "Fenêtre « À propos » pour Fastfetch, dans le style WinUI 3 de Windows 11.",
        "cli_demo": "utiliser des données de démonstration",
        "cli_theme": "thème : auto, light (clair) ou dark (sombre)",
        "cli_accent": "couleur d'accent : logo, system ou #RRGGBB",
        "cli_expand": "déplier les spécifications au démarrage",
        "cli_backdrop": "fond de la fenêtre : acrylic (défaut) ou solid",
        "cli_wallpaper": "image à flouter pour l'acrylique (défaut : fond d'écran)",
        "cli_fastfetch": "chemin vers l'exécutable fastfetch",
        "cli_engine": "outil d'infos système pour cette session : fastfetch ou neofetch (défaut : le réglage)",
        "cli_neofetch": "chemin vers l'exécutable neofetch ou neowofetch",
        "cli_lang": "langue de l'interface pour cette session : auto, fr ou en",
        "cli_cli": "version en ligne de commande : affiche FastVer dans le terminal, sans fenêtre "
                   "(voir fastver --cli --help)",
        # Version en ligne de commande (--cli)
        # Command-line version (--cli)
        "cli_desc_cli": "FastVer en ligne de commande : la fiche « À propos » de Fastfetch dans le terminal, "
                        "et la mise à jour de Fastfetch et de FastVer.",
        "cli_specs": "afficher aussi les spécifications de l'appareil",
        "cli_json": "sortie JSON, pour les scripts",
        "cli_no_color": "sans couleurs ni liens (aussi : variable NO_COLOR, ou sortie redirigée)",
        "cli_no_logo": "sans le logo",
        "cli_check": "rechercher les mises à jour de Fastfetch et de FastVer",
        "cli_update": "installer les mises à jour : fastfetch, fastver ou all (les deux)",
        "cli_backups": "lister les anciennes versions de FastVer gardées après les mises à jour",
        "cli_delete_backups": "supprimer ces anciennes versions (après confirmation)",
        "cli_yes": "répondre oui aux confirmations",
        "cli_epilog": "Sans --cli, FastVer ouvre sa fenêtre. FastVer-cli.exe (Windows) et un lien nommé "
                      "« fastver-cli » démarrent directement dans ce mode.",
        "cli_specs_count": "{n} éléments",
        "cli_page": "Page : {url}",
        "cli_updating": "Mise à jour de {what}…",
        "cli_no_backups": "Aucune ancienne version gardée.",
        "cli_confirm_delete": "Supprimer ces {n} fichiers ? [o/N] ",
        "cli_confirm_delete_1": "Supprimer ce fichier ? [o/N] ",
        "cli_yes_words": ("o", "oui", "y", "yes"),
        "cli_cancelled": "Annulé.",
        "cli_no_backups_here": "Les anciennes versions ne sont gardées que pour fastver.py, l'exe et l'AppImage.",
    },
    "en": {
        "about_fastfetch": "About Fastfetch",
        "about": "About {name}",
        "loading": "Querying your system…",
        "ff_missing_title": "Fastfetch not found",
        "ff_missing_msg": "Install Fastfetch (winget install fastfetch, scoop install fastfetch, "
                          "brew install fastfetch, or your distribution's package manager), then restart "
                          "FastVer. You can also give its path with --fastfetch.",
        "ff_failed_title": "Fastfetch didn't respond",
        "ff_no_data": "Fastfetch returned no data.",
        "tool_failed_title": "{tool} didn't respond",
        "tool_no_data": "{tool} returned no data.",
        "nf_missing_title": "Neofetch not found",
        "nf_missing_msg": "Install neowofetch, the maintained version of Neofetch shipped with hyfetch "
                          "(pipx install hyfetch, brew install hyfetch, or your distribution's hyfetch package; "
                          "on Windows, pip install hyfetch with Git for Windows), or Neofetch itself, then refresh. "
                          "You can also give its path with --neofetch, or switch back to Fastfetch in Settings.",
        "get_neowofetch": "Get neowofetch",
        "use_fastfetch": "Use Fastfetch",
        "exit_code": "exit code {code}",
        "get_fastfetch": "Get Fastfetch",
        "demo_mode": "Demo mode",
        "close": "Close",
        "demo_tag": "Demo",
        "demo_user": "Demo user",
        "copyright": "© {year} {owner}. All rights reserved.",
        "license": "This product is licensed under the {link} to:",
        "license_link": "{tool} MIT License terms",
        "specs_title": "Device specifications",
        "specs_sub": "{n} items · click a row to copy it",
        "copy": "Copy",
        "copied": "Copied",
        "copied_default": "Copied to the clipboard.",
        "copied_row": "“{key}” copied to the clipboard.",
        "copied_all": "All specifications copied.",
        "status_demo": "Demo mode · sample data",
        "status_refreshed": "refreshed at {time}",
        "refresh": "Refresh",
        "ok": "OK",
        "theme_tip": "Light / dark theme (T)",
        "settings_tip": "Settings",
        "click_me": "Click me",
        "device_name": "Device name",
        "version_build": "Version {ver} (build {build})",
        "build_only": "Build {build}",
        "version_kernel": "Version {ver} (kernel {kern})",
        "kernel_only": "Kernel {kern}",
        "version": "Version {v}",
        "units": ("bytes", "KiB", "MiB", "GiB", "TiB", "PiB"),
        "and": "and",
        "day": "day", "days": "days", "hour": "hour", "hours": "hours",
        "minute": "minute", "minutes": "minutes",
        "settings": "Settings",
        "settings_window": "FastVer settings",
        "back": "Back",
        "done": "Done",
        "general": "General",
        "language": "Language",
        "language_desc": "Language of the FastVer interface",
        "lang_auto": "System language",
        "engine": "System info tool",
        "engine_desc": "Program that reads the information FastVer shows",
        "engine_found": "{tool}: installed",
        "engine_missing": "{tool}: not found",
        "group_fastfetch": "Fastfetch",
        "group_app": "FastVer app",
        "auto_update": "Update automatically at startup",
        "auto_fastfetch_desc": "Installs the latest Fastfetch every time FastVer starts",
        "auto_app_desc": "Installs the latest FastVer every time it starts",
        "on": "On", "off": "Off",
        "check": "Check now",
        "update": "Update",
        "restart": "Restart",
        "open_page": "Open page",
        "ff_not_installed": "Fastfetch not found",
        "method_winget": "winget", "method_scoop": "Scoop", "method_choco": "Chocolatey",
        "method_brew": "Homebrew", "method_system": "system package", "method_manual": "manual install",
        "st_idle": "Not checked yet",
        "st_checking": "Checking for updates…",
        "st_uptodate": "Up to date · latest version: {latest}",
        "st_available": "Update available: {latest}",
        "st_hint": "Update available: {latest} · install it with “{cmd}”",
        "st_page": "Update available: {latest} · download it from the Fastfetch page",
        "st_page_app": "Update available: {latest} · download it from the release page",
        "st_missing": "Latest version: {latest} · Fastfetch isn't installed",
        "st_updating": "Updating…",
        "st_updated": "Updated to version {latest}",
        "st_updated_restart": "Version {latest} installed · restart FastVer to use it",
        "st_dev": "Newer than the latest published version ({latest})",
        "st_norelease": "No release published on github.com/{repo}",
        "st_error": "Failed: {msg}",
        "net_error": "can't reach GitHub ({err})",
        "rate_limited": "GitHub request limit reached, try again in an hour",
        "bad_download": "the downloaded file isn't a valid FastVer version",
        "write_error": "couldn't write {path} ({err})",
        "no_command": "no update command available for this installation",
        "toast_update": "Update",
        "toast_ff_updated": "Fastfetch was updated to version {v}.",
        "toast_ff_available": "Fastfetch {v} is available. Open Settings to install it.",
        "toast_app_updated": "FastVer {v} is installed. Restart to use it.",
        "toast_failed": "Automatic update of {what} failed: {msg}",
        "toast_app_available": "FastVer {v} is available. Open Settings to download it.",
        "bad_checksum": "the downloaded file's SHA-256 checksum doesn't match the published one: update refused",
        "checksum_conflict": "the SHA-256 checksums published for {name} contradict each other: update refused",
        "st_no_checksum": "Update available: {latest} · no SHA-256 checksum published, "
                          "download it from the release page",
        "ff_not_yet": "{tool} doesn't offer version {latest} yet (installed version: {local}). "
                      "Try again later or download it from the Fastfetch page.",
        "group_backups": "Previous versions",
        "group_whats_new": "What's new",
        "whats_new_title": "What's new in v{version}",
        "whats_new_desc": "What changed in this version of FastVer",
        "whats_new_show": "Show",
        "whats_new_auto": "Show at startup",
        "whats_new_auto_desc": "Opens this window on the first launch of each new version",
        "whats_new_build": "Build {build}",
        "whats_new_none": "Various fixes and improvements.",
        "close": "Close",
        "backups_title": "Backup copies",
        "backups_desc": "{n} previous FastVer versions kept after updates · {size}",
        "backups_desc_1": "One previous FastVer version kept after an update · {size}",
        "backups_delete": "Delete",
        "backups_deleted": "{n} copies deleted.",
        "backups_deleted_1": "Copy deleted.",
        "already_running": "FastVer is already open.",
        "fatal_title": "FastVer — error",
        "fatal_msg": "FastVer couldn't start.\n\n{tail}\n\nFull details in:\n{log}",
        "deps_title": "FastVer — missing components",
        "deps_msg": "FastVer's WinUI 3 interface needs PySide6 and QFluentWidgets, which can't be used "
                    "right now:\n\n{err}\n\nInstall (or repair) them now with pip? (a few minutes)",
        "deps_installing": "Installing PySide6 and QFluentWidgets…",
        "deps_repairing": "Repairing PySide6 and QFluentWidgets…",
        "deps_fail_title": "FastVer — installation failed",
        "deps_fail_msg": "pip couldn't install {pkg}.\n\n{tail}\n\n{hint}\n\nDetails: {log}",
        "deps_locked": "A PySide6 file is still in use by another Python program. Close other FastVer "
                       "windows, Python terminals and editors (VS Code, PyCharm…) using it, then click Retry.",
        "deps_net": "Check your Internet connection and that Python {ver} is supported by PySide6.",
        "cli_desc": "An “About” window for Fastfetch, in the WinUI 3 style of Windows 11.",
        "cli_demo": "use sample data",
        "cli_theme": "theme: auto, light or dark",
        "cli_accent": "accent color: logo, system or #RRGGBB",
        "cli_expand": "expand the specifications at startup",
        "cli_backdrop": "window background: acrylic (default) or solid",
        "cli_wallpaper": "image to blur for the acrylic (default: desktop wallpaper)",
        "cli_fastfetch": "path to the fastfetch executable",
        "cli_engine": "system info tool for this session: fastfetch or neofetch (default: the setting)",
        "cli_neofetch": "path to the neofetch or neowofetch executable",
        "cli_lang": "interface language for this session: auto, fr or en",
        "cli_cli": "command-line version: shows FastVer in the terminal, without a window "
                   "(see fastver --cli --help)",
        "cli_desc_cli": "FastVer on the command line: Fastfetch's “About” card in the terminal, "
                        "and updating Fastfetch and FastVer.",
        "cli_specs": "also show the device specifications",
        "cli_json": "JSON output, for scripts",
        "cli_no_color": "no colors or links (also: NO_COLOR variable, or redirected output)",
        "cli_no_logo": "without the logo",
        "cli_check": "check for Fastfetch and FastVer updates",
        "cli_update": "install updates: fastfetch, fastver or all (both)",
        "cli_backups": "list the old FastVer versions kept after updates",
        "cli_delete_backups": "delete those old versions (after confirmation)",
        "cli_yes": "answer yes to confirmations",
        "cli_epilog": "Without --cli, FastVer opens its window. FastVer-cli.exe (Windows) and a link named "
                      "“fastver-cli” start directly in this mode.",
        "cli_specs_count": "{n} items",
        "cli_page": "Page: {url}",
        "cli_updating": "Updating {what}…",
        "cli_no_backups": "No old version kept.",
        "cli_confirm_delete": "Delete these {n} files? [y/N] ",
        "cli_confirm_delete_1": "Delete this file? [y/N] ",
        "cli_yes_words": ("y", "yes"),
        "cli_cancelled": "Cancelled.",
        "cli_no_backups_here": "Old versions are only kept for fastver.py, the exe and the AppImage.",
    },
}
LANG = "fr"


def system_language():
    """'fr' si la langue d'affichage du système est le français, sinon 'en'.
    'fr' if the system display language is French, otherwise 'en'."""
    try:
        if os.name == "nt":
            lcid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
            return "fr" if (lcid & 0x3FF) == 0x0C else "en"  # LANG_FRENCH
        for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
            if os.environ.get(var):
                return "fr" if os.environ[var].lower().startswith("fr") else "en"
        code = locale.getlocale()[0] or ""
        return "fr" if code.lower().startswith("fr") else "en"
    except Exception:
        return "en"


def set_language(choice):
    global LANG
    LANG = system_language() if choice in (None, "auto") else ("fr" if choice == "fr" else "en")


def tr(key, **kw):
    s = STRINGS[LANG].get(key, STRINGS["fr"].get(key, key))
    return s.format(**kw) if kw and isinstance(s, str) else s


SETTINGS = Settings()
set_language(SETTINGS["language"])

# ════════════════════════════════════════════════════════════════════════════
#  Couleurs
#  Colors
# ════════════════════════════════════════════════════════════════════════════

def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb2hex(r, g, b):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(c)))) for c in (r, g, b))


def mix(a, b, t):
    ra, rb = hex2rgb(a), hex2rgb(b)
    return rgb2hex(*(x + (y - x) * t for x, y in zip(ra, rb)))


def luminance(h):
    r, g, b = (c / 255 for c in hex2rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def to_hls(h):
    return colorsys.rgb_to_hls(*(c / 255 for c in hex2rgb(h)))


def from_hls(h, l, s):
    l, s = max(0.0, min(1.0, l)), max(0.0, min(1.0, s))
    return rgb2hex(*(c * 255 for c in colorsys.hls_to_rgb(h % 1.0, l, s)))


# Palette « Campbell » de Windows Terminal pour les 16 couleurs ANSI.
# Windows Terminal's “Campbell” palette for the 16 ANSI colors.
ANSI_BASIC = ["#0C0C0C", "#C50F1F", "#13A10E", "#C19C00", "#0037DA", "#881798", "#3A96DD", "#CCCCCC"]
ANSI_BRIGHT = ["#767676", "#E74856", "#16C60C", "#F9F1A5", "#3B78FF", "#B4009E", "#61D6D6", "#F2F2F2"]


def xterm256(n):
    if n < 8:
        return ANSI_BASIC[n]
    if n < 16:
        return ANSI_BRIGHT[n - 8]
    if n < 232:
        n -= 16
        steps = [0, 95, 135, 175, 215, 255]
        return rgb2hex(steps[n // 36], steps[(n // 6) % 6], steps[n % 6])
    v = 8 + (n - 232) * 10
    return rgb2hex(v, v, v)


# ════════════════════════════════════════════════════════════════════════════
#  Analyse des séquences ANSI (logo coloré de Fastfetch)
#  ANSI sequence parsing (Fastfetch's colored logo)
# ════════════════════════════════════════════════════════════════════════════

OSC_RE = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
CSI_RE = re.compile(r"\x1b\[([0-9;?]*)([ -/]*[@-~])")


CTRL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def strip_controls(value):
    """Retire les caractères de contrôle (Échap, BEL, C1…) d'une valeur, ou récursivement d'une liste ou d'un
    dictionnaire : une valeur venue du système (nom du Wi-Fi, titre d'un morceau…) ne peut plus envoyer de
    commandes au terminal. Tabulation et saut de ligne sont gardés.
    Removes control characters (Escape, BEL, C1…) from a value, or recursively from a list or a dict: a value
    coming from the system (Wi-Fi name, song title…) can no longer send commands to the terminal. Tab and
    newline are kept."""
    if isinstance(value, str):
        return CTRL_RE.sub("", strip_ansi(value))   # séquences complètes d'abord, puis caractères isolés
                                                    # whole sequences first, then lone characters
    if isinstance(value, list):
        return [strip_controls(v) for v in value]
    if isinstance(value, tuple):
        return tuple(strip_controls(v) for v in value)
    if isinstance(value, dict):
        return {k: strip_controls(v) for k, v in value.items()}
    return value


def strip_ansi(s):
    return CSI_RE.sub("", OSC_RE.sub("", s))


def parse_ansi(text):
    """Découpe une sortie ANSI en lignes de segments (texte, couleur|None, gras).
    Splits ANSI output into lines of segments (text, color|None, bold)."""
    text = OSC_RE.sub("", text).replace("\r", "").expandtabs(4)
    lines = [[]]
    state = {"fg": None, "bold": False}

    def emit(chunk):
        for i, part in enumerate(chunk.split("\n")):
            if i:
                lines.append([])
            if part:
                lines[-1].append((part, state["fg"], state["bold"]))

    pos = 0
    for m in CSI_RE.finditer(text):
        emit(text[pos:m.start()])
        pos = m.end()
        if m.group(2) != "m":
            continue
        params = [int(p) if p.isdigit() else 0 for p in m.group(1).split(";")] if m.group(1) else [0]
        i = 0
        while i < len(params):
            p = params[i]
            if p == 0:
                state["fg"], state["bold"] = None, False
            elif p == 1:
                state["bold"] = True
            elif p == 22:
                state["bold"] = False
            elif 30 <= p <= 37:
                state["fg"] = ANSI_BASIC[p - 30]
            elif 90 <= p <= 97:
                state["fg"] = ANSI_BRIGHT[p - 90]
            elif p == 39:
                state["fg"] = None
            elif p == 38 and i + 1 < len(params):
                if params[i + 1] == 5 and i + 2 < len(params):
                    state["fg"] = xterm256(params[i + 2])
                    i += 2
                elif params[i + 1] == 2 and i + 4 < len(params):
                    state["fg"] = rgb2hex(*params[i + 2:i + 5])
                    i += 4
            elif p == 48 and i + 1 < len(params):  # couleurs de fond : ignorées
                                                   # background colors: ignored
                i += 2 if params[i + 1] == 5 else 4
            i += 1
    emit(text[pos:])

    def blank(line):
        return not "".join(s[0] for s in line).strip()

    while lines and blank(lines[-1]):
        lines.pop()
    while lines and blank(lines[0]):
        lines.pop(0)
    return lines


# ════════════════════════════════════════════════════════════════════════════
#  Mise en forme (selon la langue)
#  Formatting (depending on the language)
# ════════════════════════════════════════════════════════════════════════════

def fmt_num(x, d=1):
    s = f"{x:,.{d}f}"
    return s.replace(",", " ").replace(".", ",") if LANG == "fr" else s


def fmt_bytes(n):
    units = tr("units")
    v, i = float(n), 0
    while v >= 1024 and i < len(units) - 1:
        v /= 1024
        i += 1
    if i == 0 or abs(v - round(v)) < 0.05:
        return f"{fmt_num(round(v), 0)} {units[i]}"
    return f"{fmt_num(v, 1 if v >= 10 else 2)} {units[i]}"


def join_list(items):
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    return ", ".join(items[:-1]) + f" {tr('and')} " + items[-1]


def fmt_uptime(ms):
    s = int(ms // 1000)
    d, s = divmod(s, 86400)
    h, s = divmod(s, 3600)
    m = s // 60
    parts = []
    if d:
        parts.append(f"{d} {tr('days') if d > 1 else tr('day')}")
    if h:
        parts.append(f"{h} {tr('hours') if h > 1 else tr('hour')}")
    if (m and d < 2) or not parts:
        parts.append(f"{m} {tr('minutes') if m > 1 else tr('minute')}")
    return join_list(parts)


KEY_FR = {
    "OS": "Système", "Host": "Modèle", "Kernel": "Noyau", "Uptime": "Temps de fonctionnement",
    "Packages": "Paquets", "Shell": "Shell", "Display": "Écran", "DE": "Environnement de bureau",
    "WM": "Gestionnaire de fenêtres", "WM Theme": "Thème du gestionnaire", "Theme": "Thème",
    "Icons": "Icônes", "Font": "Police", "Cursor": "Curseur", "Terminal": "Terminal",
    "Terminal Font": "Police du terminal", "CPU": "Processeur", "GPU": "Carte graphique",
    "Memory": "Mémoire", "Physical Memory": "Mémoire physique", "Swap": "Mémoire d'échange",
    "Disk": "Disque", "Physical Disk": "Disque physique", "Local IP": "IP locale",
    "Public IP": "IP publique", "Battery": "Batterie", "Power Adapter": "Alimentation",
    "Locale": "Langue", "Board": "Carte mère", "BIOS": "BIOS", "Bios": "BIOS",
    "Chassis": "Châssis", "Bootmgr": "Gestionnaire de démarrage", "Media": "Média",
    "Player": "Lecteur", "Wifi": "Wi-Fi", "Sound": "Son", "Camera": "Caméra",
    "Gamepad": "Manette", "Bluetooth": "Bluetooth", "Processes": "Processus",
    "Users": "Utilisateurs", "Date & Time": "Date et heure", "Brightness": "Luminosité",
    "Monitor": "Moniteur", "Weather": "Météo", "Editor": "Éditeur", "Init System": "Système d'init",
    "Login Manager": "Gestionnaire de session", "Loadavg": "Charge moyenne", "Version": "Version",
}
# Fastfetch nomme ses rubriques en anglais ; on en détaille quelques abréviations.
# Fastfetch names its sections in English; a few abbreviations are spelled out.
KEY_EN = {"OS": "Operating system", "DE": "Desktop environment", "WM": "Window manager",
          "WM Theme": "Window manager theme", "CPU": "Processor", "GPU": "Graphics", "Host": "Model",
          "Bios": "BIOS", "Loadavg": "Load average"}
GAUGE_KEYS = ("Memory", "Swap", "Disk", "Battery", "Physical Memory")
# Clés triées une fois pour toutes, de la plus longue à la plus courte (« WM Theme » avant « WM »).
# Keys sorted once and for all, longest first (“WM Theme” before “WM”).
KEY_TABLES = {lang: (t, sorted(t, key=len, reverse=True)) for lang, t in (("fr", KEY_FR), ("en", KEY_EN))}


def translate_key(k):
    table, order = KEY_TABLES[LANG]
    for orig in order:
        if k == orig or k.startswith(orig + " "):
            return table[orig] + k[len(orig):]
    return k


VERSION_RE = re.compile(r"(\d+\.\d+(?:\.\d+)?)")


def extract_version(text):
    """Premier numéro de version trouvé dans `text` (« fastfetch 2.70.0 (x86_64) » → « 2.70.0 »).
    First version number found in `text` (“fastfetch 2.70.0 (x86_64)” → “2.70.0”)."""
    m = VERSION_RE.search(text or "")
    return m.group(1) if m else ""


# ════════════════════════════════════════════════════════════════════════════
#  Collecte des données Fastfetch
#  Fastfetch data collection
# ════════════════════════════════════════════════════════════════════════════

class FFData:
    def __init__(self):
        self.engine = "Fastfetch"   # nom affiché de l'outil qui a fourni les données / tool that provided the data
        self.version = ""
        self.modules = {}
        self.rows = []
        self.title = ""
        self.logo = []
        self.errors = []
        self.demo = False
        self.when = datetime.datetime.now()


class Job:
    """Fonction exécutée dans son propre fil, dont on attend ou récupère le résultat plus tard. Plus léger
    que concurrent.futures (qui charge aussi logging), et un fil « démon » ne retarde pas la fermeture.
    Function run in its own thread, whose result is waited for or picked up later. Lighter than
    concurrent.futures (which also loads logging), and a “daemon” thread doesn't delay closing."""

    def __init__(self, fn, *args, daemon=True):
        self._event, self._lock, self._callbacks = threading.Event(), threading.Lock(), []
        self._result = self._error = None
        threading.Thread(target=self._run, args=(fn, args), daemon=daemon).start()

    def _run(self, fn, args):
        try:
            self._result = fn(*args)
        except BaseException as e:   # comme concurrent.futures : renvoyée par result()
            self._error = e          # like concurrent.futures: raised again by result()
        with self._lock:
            self._event.set()
            callbacks, self._callbacks = self._callbacks, []
        for cb in callbacks:
            cb(self)

    def done(self):
        return self._event.is_set()

    def result(self):
        self._event.wait()
        if self._error is not None:
            raise self._error
        return self._result

    def add_done_callback(self, cb):
        """cb(job) une fois la tâche finie (tout de suite si elle l'est déjà), dans le fil qui la termine.
        cb(job) once the job is finished (right away if it already is), in the thread that finishes it."""
        with self._lock:
            if not self._event.is_set():
                self._callbacks.append(cb)
                return
        cb(self)


def find_program(name):
    """Comme shutil.which, mais sans jamais regarder le dossier courant : sous Windows, shutil.which le
    fouille en premier, et un « fastfetch.exe » ou « winget.exe » déposé dans le dossier d'où FastVer est
    lancé (souvent Téléchargements) serait exécuté à la place du vrai. Seuls les dossiers absolus du PATH comptent.
    Like shutil.which, but never looks in the current folder: on Windows, shutil.which searches it first,
    and a “fastfetch.exe” or “winget.exe” dropped in the folder FastVer is launched from (often Downloads)
    would run instead of the real one. Only absolute PATH folders count."""
    if os.path.dirname(name):
        return shutil.which(name)   # chemin explicite / explicit path
    for d in (os.environ.get("PATH") or "").split(os.pathsep):
        d = d.strip().strip('"')
        if d and os.path.isabs(d):
            found = shutil.which(os.path.join(d, name))   # avec un dossier, which ne regarde que celui-ci
            if found:                                     # with a folder, which looks only there
                return found
    return None


def find_fastfetch(custom=None):
    if custom:
        return custom if (os.path.isfile(custom) or find_program(custom)) else None
    exe = find_program("fastfetch")
    if exe:
        return exe
    if os.name == "nt":
        cands = [r"%LOCALAPPDATA%\Microsoft\WinGet\Links\fastfetch.exe",
                 r"%USERPROFILE%\scoop\shims\fastfetch.exe",
                 r"%ProgramData%\chocolatey\bin\fastfetch.exe",
                 r"%ProgramFiles%\fastfetch\fastfetch.exe"]
        cands = [os.path.expandvars(c) for c in cands]
    else:
        cands = ["/opt/homebrew/bin/fastfetch", "/usr/local/bin/fastfetch", "/usr/bin/fastfetch",
                 os.path.expanduser("~/.local/bin/fastfetch")]
    return next((c for c in cands if os.path.isfile(c)), None)


def find_neofetch(custom=None):
    """neowofetch (maintenu, livré avec hyfetch) en priorité, sinon neofetch.
    neowofetch (maintained, shipped with hyfetch) first, otherwise neofetch."""
    if custom:
        return custom if (os.path.isfile(custom) or find_program(custom)) else None
    for name in ("neowofetch", "neofetch"):
        exe = find_program(name)
        if exe:
            return exe
    if os.name == "nt":
        return None
    cands = [f"{d}/{n}" for n in ("neowofetch", "neofetch")
             for d in ("/opt/homebrew/bin", "/usr/local/bin", "/usr/bin", os.path.expanduser("~/.local/bin"))]
    return next((c for c in cands if os.path.isfile(c)), None)


def find_tool(engine, custom=None):
    """Chemin de l'outil d'infos système choisi (« fastfetch » ou « neofetch »), ou None.
    Path of the chosen system info tool (“fastfetch” or “neofetch”), or None."""
    return find_neofetch(custom) if engine == "neofetch" else find_fastfetch(custom)


def load_tool(engine, exe):
    return load_neofetch(exe) if engine == "neofetch" else load_fastfetch(exe)


def tool_name(engine, exe=None):
    """Nom affiché : « Fastfetch », « Neofetch » ou « neowofetch ». / Displayed name."""
    if engine != "neofetch":
        return "Fastfetch"
    return "neowofetch" if exe and os.path.basename(exe).lower().startswith("neowofetch") else "Neofetch"


def run_ff(exe, args, timeout=25):
    p = subprocess.run([exe] + list(args), stdin=subprocess.DEVNULL, capture_output=True,
                       timeout=timeout, **NO_WINDOW)
    out = p.stdout.decode("utf-8", errors="replace")
    if p.returncode != 0 and not out.strip():
        err = p.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(err or tr("exit_code", code=p.returncode))
    return out


def parse_rows(txt):
    title, rows = "", []
    for ln in strip_ansi(txt).replace("\r", "").split("\n"):
        s = ln.strip()
        if not s or set(s) <= set("-─═"):
            continue
        if ": " in s:
            k, v = s.split(": ", 1)
            rows.append((k.strip(), v.strip()))
        elif not rows and not title and "@" in s:
            title = s
    return title, rows


def own_pids():
    """PID de FastVer : le processus Python et, dans l'exe ou l'AppImage, le lanceur PyInstaller qui l'a créé.
    FastVer's PIDs: the Python process and, in the exe or the AppImage, the PyInstaller launcher that started it."""
    pids = {os.getpid()}
    if FROZEN:
        try:
            pids.add(os.getppid())
        except (AttributeError, OSError):
            pass
    return pids


def login_shell():
    """Shell de connexion de l'utilisateur (Linux, macOS) avec sa version, ex. « bash 5.2.21 », ou None.
    The user's login shell (Linux, macOS) with its version, e.g. “bash 5.2.21”, or None."""
    if os.name == "nt":
        return None
    path = os.environ.get("SHELL") or ""
    if not path:
        try:
            path = pwd.getpwuid(os.getuid()).pw_shell
        except (KeyError, OSError):
            return None
    name = os.path.basename(path)
    if not name or name in ("nologin", "false"):
        return None
    try:
        out = subprocess.run([path, "--version"], stdin=subprocess.DEVNULL, capture_output=True,
                             timeout=3).stdout.decode("utf-8", "replace")
        m = re.search(r"\d+(?:\.\d+)+", out)
    except (OSError, subprocess.SubprocessError):
        m = None
    return f"{name} {m.group(0)}" if m else name


def fix_self_detection(d):
    """Fastfetch prend pour shell (ou pour terminal) le premier processus parent qu'il trouve : lancé par FastVer,
    c'est FastVer lui-même (« FastVer », « python3 »…). Ces lignes sont corrigées : le shell devient le shell de
    connexion de l'utilisateur (Linux, macOS), sinon la ligne est retirée ; le terminal est retiré.
    Fastfetch takes the first parent process it finds for the shell (or the terminal): launched by FastVer, that is
    FastVer itself (“FastVer”, “python3”…). These rows are fixed: the shell becomes the user's login shell
    (Linux, macOS), otherwise the row is removed; the terminal is removed."""
    mine = own_pids()
    names = {os.path.basename(p).lower() for p in (sys.executable, APP_PATH or "", APPIMAGE or "") if p}

    def is_self(mod):
        r = d.modules.get(mod)
        if not isinstance(r, dict):
            return False
        if r.get("pid") in mine:
            return True
        exe = os.path.basename(str(r.get("exePath") or r.get("exe") or "")).lower()
        return bool(exe) and exe in names

    rows = []
    for k, v in d.rows:
        if k == "Shell" and is_self("shell"):
            sh = login_shell()
            if not sh:
                continue
            v = sh
            d.modules["shell"] = dict(d.modules["shell"], prettyName=sh, pid=None)
        elif k == "Terminal" and is_self("terminal"):
            continue
        rows.append((k, v))
    d.rows = rows


def load_fastfetch(exe):
    d = FFData()
    # Les quatre lectures tournent en parallèle : la durée totale est celle de la plus longue.
    # The four reads run in parallel: the total time is that of the longest one.
    f_json = Job(run_ff, exe, ["--format", "json", "--logo", "none", "-s", JSON_STRUCTURE])
    f_txt = Job(run_ff, exe, ["--logo", "none", "--pipe", "true"])
    f_logo = Job(run_ff, exe, ["--logo-position", "top", "-s", "break", "--pipe", "false"])
    f_ver = Job(run_ff, exe, ["--version"])

    try:
        d.version = extract_version(f_ver.result())
    except Exception as e:
        d.errors.append(f"version : {e}")
    try:
        raw = f_logo.result()
    except Exception:  # anciennes versions : pas de --logo-position
                       # old versions: no --logo-position
        try:
            raw = run_ff(exe, ["-s", "break", "--pipe", "false"])
        except Exception as e:
            raw = ""
            d.errors.append(f"logo : {e}")
    if "\x1bP" in raw or "\x1b_G" in raw:  # logo image (sixel / kitty) → logo ASCII intégré
                                           # image logo (sixel / kitty) → built-in ASCII logo
        try:
            raw = run_ff(exe, ["--logo-type", "builtin", "--logo-position", "top", "-s", "break",
                               "--pipe", "false"])
        except Exception:
            raw = ""
    d.logo = parse_ansi(raw)   # analysé pendant que les lectures complètes se terminent
                               # parsed while the full reads are finishing
    try:
        for mod in json.loads(f_json.result()):
            if isinstance(mod, dict) and "result" in mod:
                d.modules[str(mod.get("type", "")).lower()] = mod["result"]
    except Exception as e:
        d.errors.append(f"JSON : {e}")
    try:
        d.title, d.rows = parse_rows(f_txt.result())
    except Exception as e:
        d.errors.append(f"texte : {e}")

    if not d.rows and not d.modules:
        raise RuntimeError(tr("ff_no_data") + "\n" + "\n".join(d.errors))
    # Les séquences de couleur sont déjà décodées : ce qui reste de contrôle n'a rien à faire à l'écran.
    # Color sequences are already decoded: whatever control remains has no business on screen.
    d.title, d.version = strip_controls(d.title), strip_controls(d.version)
    d.rows, d.modules, d.logo = strip_controls(d.rows), strip_controls(d.modules), strip_controls(d.logo)
    fix_self_detection(d)
    if not d.title:
        t = d.modules.get("title") or {}
        if t.get("userName") and t.get("hostName"):
            d.title = f"{t['userName']}@{t['hostName']}"
    return d


UNIT_BYTES = {"B": 1, "KIB": 1024, "MIB": 1024 ** 2, "GIB": 1024 ** 3, "TIB": 1024 ** 4,
              "KB": 1000, "MB": 1000 ** 2, "GB": 1000 ** 3, "TB": 1000 ** 4}
SIZE_PAIR_RE = re.compile(r"([\d.,]+)\s*([KMGT]?i?B)\s*/\s*([\d.,]+)\s*([KMGT]?i?B)", re.I)


def to_bytes(num, unit):
    try:
        return int(float(num.replace(",", ".")) * UNIT_BYTES[unit.upper()])
    except (KeyError, ValueError):
        return None


def windows_build():
    """(« 10.0.26100.2033 », « 24H2 ») lus dans le registre, ou (version de platform, "").
    (“10.0.26100.2033”, “24H2”) read from the registry, or (platform's version, "")."""
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion") as k:
            def get(name):
                try:
                    return str(winreg.QueryValueEx(k, name)[0])
                except OSError:
                    return ""
            build, ubr, disp = get("CurrentBuild"), get("UBR"), get("DisplayVersion")
            ver = platform.version().split(".")
            if build:
                return ".".join(ver[:2] + [build] + ([ubr] if ubr else [])), disp
    except OSError:
        pass
    return platform.version(), ""


def neofetch_modules(d):
    """Données structurées reconstituées à partir des lignes de Neofetch (qui n'a pas de sortie JSON), pour la
    fiche « À propos » : utilisateur, système, noyau, mémoire.
    Structured data rebuilt from Neofetch's rows (which has no JSON output), for the “About” card: user,
    system, kernel, memory."""
    m = {}
    if "@" in d.title:
        user, host = d.title.split("@", 1)
        m["title"] = {"userName": user.strip(), "hostName": host.strip()}
    pretty = ARCH_RE.sub("", row_value(d, "OS")).strip()
    o = {"prettyName": pretty} if pretty else {}
    if sys.platform.startswith("linux"):
        try:
            rel = platform.freedesktop_os_release()
        except OSError:
            rel = {}
        o.update({k: v for k, v in (("name", rel.get("NAME")), ("id", rel.get("ID")),
                                     ("versionID", rel.get("VERSION_ID")),
                                     ("codename", rel.get("VERSION_CODENAME"))) if v})
    elif sys.platform == "darwin":
        o.update(name="macOS", id="macos", versionID=platform.mac_ver()[0])
    elif os.name == "nt":
        o.update(name="Windows", id="windows")
    if o:
        m["os"] = o
    if os.name == "nt":   # neowofetch n'a pas de ligne Kernel sous Windows / no Kernel row on Windows
        release, disp = windows_build()
        m["kernel"] = {"name": "WIN32_NT", "release": release, "displayVersion": disp,
                       "architecture": platform.machine()}
    else:
        kern = row_value(d, "Kernel")
        m["kernel"] = {"name": platform.system(), "release": kern.split(" ")[-1] if kern else "",
                       "architecture": platform.machine()}
    mem = SIZE_PAIR_RE.search(row_value(d, "Memory"))
    if mem:
        used, total = to_bytes(*mem.group(1, 2)), to_bytes(*mem.group(3, 4))
        if used is not None and total:
            m["memory"] = {"used": used, "total": total}
    return m


def load_neofetch(exe):
    """Données de Neofetch ou neowofetch : « --stdout » donne les lignes « Clé: valeur », « --stdout=off -L » le
    logo seul en couleurs (neowofetch n'affiche le logo que s'il croit écrire dans un terminal).
    Neofetch or neowofetch data: “--stdout” gives the “Key: value” rows, “--stdout=off -L” the colored logo
    alone (neowofetch only prints the logo if it thinks it writes to a terminal)."""
    d = FFData()
    d.engine = tool_name("neofetch", exe)
    f_txt = Job(run_ff, exe, ["--stdout"], 40)
    f_logo = Job(run_ff, exe, ["--stdout=off", "-L"], 40)
    f_ver = Job(run_ff, exe, ["--version"])
    try:
        d.version = extract_version(f_ver.result())
    except Exception as e:
        d.errors.append(f"version : {e}")
    try:
        d.logo = parse_ansi(f_logo.result())
    except Exception as e:
        d.errors.append(f"logo : {e}")
    try:
        d.title, d.rows = parse_rows(f_txt.result())
    except Exception as e:
        d.errors.append(f"texte : {e}")
    if not d.rows:
        raise RuntimeError(tr("tool_no_data", tool=d.engine) + "\n" + "\n".join(d.errors))
    d.title, d.version = strip_controls(d.title), strip_controls(d.version)
    d.rows, d.logo = strip_controls(d.rows), strip_controls(d.logo)
    # Neofetch prend pour terminal le premier processus parent : lancé par FastVer, c'est FastVer lui-même.
    # Neofetch takes the first parent process for the terminal: launched by FastVer, that is FastVer itself.
    mine = {os.path.basename(p).lower() for p in (sys.executable, APP_PATH or "", APPIMAGE or "") if p}
    rows = []
    for k, v in d.rows:
        low = v.lower()
        if k == "Terminal" and (low in mine or low.startswith(("python", "fastver"))):
            continue
        if low.strip("()[] ") in ("", "unknown"):   # valeur vide (« () » pour un GPU non lu) / empty value
            continue
        if os.name == "nt" and k == "Shell":   # le bash de Git qui exécute Neofetch, pas celui de l'utilisateur
            continue                           # Git's bash running Neofetch, not the user's shell
        if os.name == "nt" and k == "OS":      # architecture vue par ce bash (i686, x86_64) → la vraie
            v = ARCH_RE.sub("", v).strip() + f" {platform.machine()}"   # architecture seen by that bash → real one
        if k == "Memory" and "%" not in v:   # Neofetch 7.1 : pas de pourcentage, ajouté pour la jauge
            mm = SIZE_PAIR_RE.search(v)      # Neofetch 7.1: no percentage, added for the gauge
            used, total = (to_bytes(*mm.group(1, 2)), to_bytes(*mm.group(3, 4))) if mm else (None, None)
            if used is not None and total:
                v = f"{v} ({round(100 * used / total)}%)"
        rows.append((k, v))
    d.rows = rows
    d.modules = neofetch_modules(d)
    return d


def demo_data():
    def sgr(h):
        return "\x1b[38;2;%d;%d;%dm" % hex2rgb(h)

    tiles = [("#1E90FF", "#41A6FF"), ("#0067C0", "#1C84DC")]
    logo = []
    for half, (a, b) in enumerate(tiles):
        logo += [f"{sgr(a)}{'█' * 10}  {sgr(b)}{'█' * 10}\x1b[0m"] * 5
        if half == 0:
            logo.append("")

    d = FFData()
    d.demo = True
    d.version = "2.70.0"
    d.title = "demo@PC-DEMO"
    d.logo = parse_ansi("\n".join(logo))
    gib = 1024 ** 3
    d.modules = {
        "title": {"userName": "demo", "fullUserName": tr("demo_user"), "hostName": "PC-DEMO"},
        "os": {"name": "Windows", "prettyName": "Windows 11 Pro", "id": "windows", "version": "24H2"},
        "host": {"name": "MS-7D75", "vendor": "Micro-Star International Co., Ltd."},
        "kernel": {"name": "WIN32_NT", "release": "10.0.26100.2033", "version": "24H2", "architecture": "x86_64"},
        "uptime": {"uptime": (2 * 86400 + 4 * 3600 + 17 * 60) * 1000},
        "packages": {"all": 160},
        "de": {"prettyName": "Fluent"},
        "cpu": {"cpu": "AMD Ryzen 7 7800X3D", "cores": {"physical": 8, "logical": 16}},
        "gpu": [{"name": "NVIDIA GeForce RTX 4070 SUPER", "type": "Discrete"}],
        "memory": {"total": int(31.15 * gib), "used": int(12.41 * gib)},
        "disk": [{"mountpoint": "C:\\", "bytes": {"total": int(931.51 * gib), "free": int(319.13 * gib)}},
                 {"mountpoint": "D:\\", "bytes": {"total": int(1863 * gib), "free": int(112 * gib)}}],
    }
    d.rows = [
        ("OS", "Windows 11 Pro x86_64"),
        ("Host", "MS-7D75 (Micro-Star International Co., Ltd.)"),
        ("Kernel", "WIN32_NT 10.0.26100.2033 (24H2)"),
        ("Uptime", "2 days, 4 hours, 17 mins"),
        ("Packages", "112 (scoop), 48 (winget)"),
        ("Shell", "PowerShell 7.4.6"),
        ("Display (LG ULTRAGEAR)", "2560x1440 @ 165 Hz in 27\" [External] *"),
        ("DE", "Fluent"),
        ("WM", "Desktop Window Manager 10.0.26100.1"),
        ("WM Theme", "Custom - Blue (System: Dark, Apps: Dark)"),
        ("Font", "Segoe UI (12pt) [Caption / Menu / Message / Status]"),
        ("Cursor", "Windows Default (32px)"),
        ("Terminal", "Windows Terminal 1.21.2911.0"),
        ("Terminal Font", "Cascadia Mono (12pt)"),
        ("CPU", "AMD Ryzen 7 7800X3D (16) @ 5.05 GHz"),
        ("GPU", "NVIDIA GeForce RTX 4070 SUPER (11.72 GiB) [Discrete]"),
        ("Memory", "12.41 GiB / 31.15 GiB (40%)"),
        ("Swap", "1.02 GiB / 4.75 GiB (21%)"),
        ("Disk (C:\\)", "612.38 GiB / 931.51 GiB (66%) - NTFS"),
        ("Disk (D:\\)", "1.71 TiB / 1.82 TiB (94%) - NTFS"),
        ("Local IP (Ethernet)", "192.168.1.42/24"),
        ("Locale", "fr-FR"),
    ]
    return d


# ════════════════════════════════════════════════════════════════════════════
#  Lecture des réglages système (thème, couleur d'accent)
#  Reading system settings (theme, accent color)
# ════════════════════════════════════════════════════════════════════════════

def command_output(cmd, timeout=2):
    """Sortie texte d'une commande, ou "" si elle est absente, échoue ou dépasse le délai.
    Text output of a command, or "" if it's missing, fails or times out."""
    try:
        return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout,
                              stdin=subprocess.DEVNULL, **NO_WINDOW).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


@functools.lru_cache(maxsize=None)
def gsettings_schema(schema):
    """Tous les réglages d'un schéma GNOME en un seul appel (lus une fois par lancement).
    All the settings of a GNOME schema in a single call (read once per launch)."""
    values = {}
    for line in command_output(["gsettings", "list-recursively", schema]).splitlines():
        parts = line.split(" ", 2)
        if len(parts) == 3 and parts[0] == schema:
            values[parts[1]] = parts[2].strip()
    return values


def gsettings(schema, key):
    """Valeur d'un réglage GNOME, sans les guillemets (« 'zoom' » → « zoom »).
    Value of a GNOME setting, without the quotes (“'zoom'” → “zoom”)."""
    return gsettings_schema(schema).get(key, "").strip("'")


def system_is_dark():
    try:
        if os.name == "nt":
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
                return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
        if sys.platform == "darwin":
            return "dark" in command_output(["defaults", "read", "-g", "AppleInterfaceStyle"]).lower()
        return any("dark" in gsettings("org.gnome.desktop.interface", key).lower()
                   for key in ("color-scheme", "gtk-theme"))
    except Exception:
        pass
    return False


def system_accent():
    if os.name != "nt":
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as k:
            v = winreg.QueryValueEx(k, "AccentColor")[0]  # format ABGR
                                                          # ABGR format
        return rgb2hex(v & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF)
    except Exception:
        return None



# ════════════════════════════════════════════════════════════════════════════
#  Mises à jour (Fastfetch et FastVer) — sans Qt, appelées depuis un fil d'arrière-plan
#  Updates (Fastfetch and FastVer) — without Qt, called from a background thread
# ════════════════════════════════════════════════════════════════════════════

WINGET_NO_UPDATE = 0x8A15002B  # winget : « aucune mise à jour applicable »
                               # winget: “no applicable update”
WINGET_NOT_FOUND = 0x8A150014  # winget : « aucun paquet installé ne correspond »
                               # winget: “no installed package found”


class UpdateError(Exception):
    pass


class NoRelease(UpdateError):
    pass


def parse_version(s):
    """(nombres de la version, rang de préversion) : « 1.2.0-rc1 » < « 1.2.0 » < « 1.2.1 ».
    (version numbers, pre-release rank): “1.2.0-rc1” < “1.2.0” < “1.2.1”."""
    m = re.search(r"\d+(?:\.\d+){0,3}", s or "")
    if not m:
        return ()
    nums = tuple(int(n) for n in m.group(0).split("."))
    rest = (s[m.end():] or "").strip().lstrip("-+._ ").lower()
    if not rest or rest.startswith(("final", "release", "stable")) or rest[0] == "(":
        return nums, (1,)              # version finale / final release
    pre = re.match(r"(dev|a|alpha|b|beta|pre|preview|rc|c)\.?(\d*)", rest)
    if not pre:
        return nums, (1,)              # suffixe inconnu (« x86_64 »…) : traité comme final
                                       # unknown suffix (“x86_64”…): treated as final
    order = {"dev": 0, "a": 1, "alpha": 1, "b": 2, "beta": 2, "pre": 3, "preview": 3, "c": 4, "rc": 4}
    return nums, (0, order[pre.group(1)], int(pre.group(2) or 0))


def is_newer(a, b):
    """Vrai si la version a est strictement plus récente que b.
    True if version a is strictly newer than b."""
    va, vb = parse_version(a), parse_version(b)
    if not va or not vb:
        return False
    n = max(len(va[0]), len(vb[0]))
    pad = lambda v: v[0] + (0,) * (n - len(v[0]))
    return (pad(va), va[1]) > (pad(vb), vb[1])


_SSL_CONTEXT = None


def ssl_context():
    """Contexte TLS des connexions à GitHub. Sous macOS, l'OpenSSL embarqué cherche ses certificats racine dans
    le dossier de la machine de compilation, absent ailleurs : ceux de macOS (/etc/ssl/cert.pem) sont ajoutés.
    TLS context for GitHub connections. On macOS, the bundled OpenSSL looks for its root certificates in the
    build machine's folder, missing elsewhere: macOS's own (/etc/ssl/cert.pem) are added."""
    global _SSL_CONTEXT
    if _SSL_CONTEXT is None:
        ctx = ssl.create_default_context()
        if sys.platform == "darwin" and os.path.isfile("/etc/ssl/cert.pem"):
            ctx.load_verify_locations(cafile="/etc/ssl/cert.pem")
        _SSL_CONTEXT = ctx
    return _SSL_CONTEXT


def _open_url(url, accept, timeout, extra_headers=None):
    local_test = GITHUB_API.startswith("http://127.0.0.1") and url.startswith("http://127.0.0.1")
    if not (url.startswith("https://") or local_test):
        raise UpdateError(f"URL refusée : {url}")
    headers = {"Accept": accept, "User-Agent": f"{APP_NAME}/{APP_VERSION}"}
    headers.update(extra_headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout,
                                  context=ssl_context() if url.startswith("https://") else None)


def _http_error(e, url):
    if e.code == 404:
        return NoRelease(url)
    if e.code == 429 or (e.code == 403 and (e.headers or {}).get("X-RateLimit-Remaining") == "0"):
        return UpdateError(tr("rate_limited"))
    return UpdateError(f"HTTP {e.code}")


def _fetch(url, accept, timeout, limit, extra_headers=None):
    """GET `url` → (contenu, en-têtes), ou (None, en-têtes) si GitHub répond « 304 Non modifiée ».
    GET `url` → (body, headers), or (None, headers) when GitHub replies “304 Not Modified”."""
    try:
        with _open_url(url, accept, timeout, extra_headers) as r:
            data, headers = r.read(limit + 1), r.headers
    except urllib.error.HTTPError as e:
        if e.code == 304 and extra_headers:
            return None, e.headers
        raise _http_error(e, url) from e
    except (urllib.error.URLError, OSError) as e:
        raise UpdateError(tr("net_error", err=getattr(e, "reason", e))) from e
    if len(data) > limit:
        raise UpdateError("réponse trop volumineuse")
    return data, headers


def http_get(url, accept="application/vnd.github+json", timeout=20, limit=8 * 1024 * 1024):
    return _fetch(url, accept, timeout, limit)[0]


def _cache_path():
    return os.path.join(config_dir(), "github_cache.json")


# Les vérifications de Fastfetch et de FastVer tournent en même temps : le verrou évite qu'elles écrivent le
# fichier de cache à la fois (fichier abîmé) ou que l'une efface l'entrée que l'autre vient d'ajouter.
# The Fastfetch and FastVer checks run at the same time: the lock stops them from writing the cache file at
# once (damaged file) or one from wiping out the entry the other just added.
_CACHE_LOCK = threading.Lock()


def _cache_read():
    try:
        with open(_cache_path(), encoding="utf-8") as f:
            cache = json.load(f)
        return cache if isinstance(cache, dict) else {}
    except Exception:
        return {}


def cache_get(key):
    with _CACHE_LOCK:
        entry = _cache_read().get(key)
    return entry if isinstance(entry, dict) else None


def cache_put(key, entry):
    with _CACHE_LOCK:
        cache = _cache_read()   # relu sous le verrou : les entrées des autres sont gardées
        cache[key] = entry      # re-read under the lock: the others' entries are kept
        try:
            os.makedirs(config_dir(), exist_ok=True)
            tmp = _cache_path() + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cache, f)
            os.replace(tmp, _cache_path())
        except OSError as e:
            write_log(f"Cache non enregistré : {e!r}")


def github_json(url):
    """Requête à l'API GitHub avec cache ETag : une réponse « 304 Non modifiée » ne compte pas dans la
    limite de 60 requêtes par heure, ce qui permet de vérifier à chaque démarrage sans l'atteindre.
    GitHub API request with an ETag cache: a “304 Not Modified” reply doesn't count against the
    60-requests-per-hour limit, so checking at every startup doesn't hit it."""
    entry = cache_get(url)
    extra = {"If-None-Match": entry["etag"]} if entry and entry.get("etag") and "body" in entry else None
    body, headers = _fetch(url, "application/vnd.github+json", 20, 8 * 1024 * 1024, extra)
    if body is None:
        return entry["body"]     # inchangé depuis la dernière fois / unchanged since last time
    data = json.loads(body.decode("utf-8"))
    etag = headers.get("ETag")
    if etag:
        cache_put(url, {"etag": etag, "body": data})
    return data


def latest_release(repo):
    rel = github_json(f"{GITHUB_API}/repos/{repo}/releases/latest")
    if not isinstance(rel, dict):
        raise UpdateError("réponse GitHub inattendue")
    return rel


def _last_line(text):
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    return lines[-1][:200] if lines else ""


# ── Fastfetch ─────────────────────────────────────────────────────────────

def ff_local_version(exe):
    try:
        return extract_version(run_ff(exe, ["--version"]))
    except Exception:
        return ""


def winget_exe():
    """winget est un alias d'application Windows que shutil.which ne trouve pas toujours.
    winget is a Windows app alias that shutil.which doesn't always find."""
    found = find_program("winget")
    if found or os.name != "nt":
        return found
    alias = os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WindowsApps\winget.exe")
    return alias if os.path.lexists(alias) else None


def ff_install_method(exe):
    """Comment Fastfetch a été installé, d'après son emplacement : winget, scoop, choco, brew, system, manual.
    How Fastfetch was installed, based on its location: winget, scoop, choco, brew, system, manual."""
    p = os.path.realpath(exe).replace("\\", "/").lower()
    if os.name == "nt":
        if "/winget/" in p:
            return "winget"
        if "/scoop/" in p:
            return "scoop"
        if "chocolatey" in p:
            return "choco"
        winget = winget_exe()
        if not winget:
            return "manual"
        # « winget list » prend plusieurs secondes : sa réponse est gardée tant que fastfetch.exe ne change pas
        # (même chemin, taille et date), et au plus une semaine.
        # “winget list” takes several seconds: its answer is kept as long as fastfetch.exe doesn't change
        # (same path, size and date), and for a week at most.
        try:
            st = os.stat(exe)
            sig = f"{p}|{st.st_size}|{int(st.st_mtime)}"
        except OSError:
            sig = None
        cached = cache_get("winget_list") if sig else None
        if cached and cached.get("sig") == sig and time.time() - float(cached.get("when") or 0) < 7 * 86400 \
                and cached.get("method") in ("winget", "manual"):
            return cached["method"]
        method = "manual"
        try:
            out = subprocess.run([winget, "list", "--id", FF_WINGET_ID, "-e", "--accept-source-agreements"],
                                 capture_output=True, text=True, errors="replace", timeout=60,
                                 stdin=subprocess.DEVNULL, **NO_WINDOW)
            if out.returncode == 0 and FF_WINGET_ID.lower() in out.stdout.lower():
                method = "winget"
            elif out.returncode != 0 and (out.returncode & 0xFFFFFFFF) != WINGET_NOT_FOUND:
                return method   # autre erreur (winget occupé, sources…) : réponse non gardée
                                # other error (winget busy, sources…): answer not kept
        except Exception:
            return method
        if sig:
            cache_put("winget_list", {"sig": sig, "when": time.time(), "method": method})
        return method
    if any(k in p for k in ("/homebrew/", "/cellar/", "linuxbrew")):
        return "brew"
    if p.startswith(("/usr/", "/bin/", "/nix/", "/run/current-system/", "/snap/")):
        return "system"
    return "manual"


FF_UPDATE_ARGS = {
    "winget": ["upgrade", "--id", FF_WINGET_ID, "-e", "--silent",
               "--accept-source-agreements", "--accept-package-agreements"],
    "scoop": ["update", "fastfetch"],
    "choco": ["upgrade", "fastfetch", "-y"],
    "brew": ["upgrade", "fastfetch"],
}


def ff_update_command(method):
    if method not in FF_UPDATE_ARGS:
        return None
    tool = winget_exe() if method == "winget" else find_program(method)
    return [tool] + FF_UPDATE_ARGS[method] if tool else None


def system_update_hint():
    """Commande à lancer soi-même quand Fastfetch vient d'un paquet système (il faut les droits admin).
    Command to run yourself when Fastfetch comes from a system package (admin rights required)."""
    for tool, cmd in (("apt", "sudo apt install --only-upgrade fastfetch"), ("pacman", "sudo pacman -S fastfetch"),
                      ("dnf", "sudo dnf upgrade fastfetch"), ("zypper", "sudo zypper update fastfetch"),
                      ("apk", "sudo apk upgrade fastfetch"), ("xbps-install", "sudo xbps-install -Su fastfetch"),
                      ("emerge", "sudo emerge -u app-misc/fastfetch")):
        if find_program(tool):
            return cmd
    return None


def safe_page(url, default):
    """Adresse de page à ouvrir dans le navigateur : seulement https://github.com/…, sinon `default`.
    Page address to open in the browser: only https://github.com/…, otherwise `default`."""
    return url if isinstance(url, str) and url.startswith("https://github.com/") and " " not in url else default


def ff_check(exe):
    rel = latest_release(FF_REPO)
    info = dict(latest=str(rel.get("tag_name", "")).lstrip("vV"),
                url=safe_page(rel.get("html_url"), FASTFETCH_URL + "/releases/latest"),
                local=ff_local_version(exe) if exe else "", method=None, action=None, hint=None)
    info["action"] = "page"
    if exe:
        info["method"] = ff_install_method(exe)
        hint = system_update_hint() if info["method"] == "system" else None
        if ff_update_command(info["method"]):
            info["action"] = "update"
        elif hint:
            info["action"], info["hint"] = "hint", hint
    return info


def ff_update(exe, method, latest=None):
    cmd = ff_update_command(method)
    if not cmd:
        raise UpdateError(tr("no_command"))
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=900,
                           stdin=subprocess.DEVNULL, **NO_WINDOW)
    except subprocess.TimeoutExpired:
        raise UpdateError(tr("exit_code", code="timeout"))
    out = (p.stdout or "") + (p.stderr or "")
    write_log("Mise à jour de Fastfetch : " + " ".join(cmd) + f"\ncode {p.returncode}\n" + out[-4000:])
    if p.returncode != 0 and (p.returncode & 0xFFFFFFFF) != WINGET_NO_UPDATE:
        raise UpdateError(_last_line(out) or tr("exit_code", code=p.returncode))
    local = ff_local_version(exe)
    # winget, Scoop… publient souvent une nouvelle version quelques jours après GitHub : la commande
    # réussit alors sans rien installer. On le signale au lieu d'annoncer une mise à jour qui n'a pas eu lieu.
    # winget, Scoop… often publish a new version a few days after GitHub: the command then succeeds
    # without installing anything. Report it instead of announcing an update that didn't happen.
    if latest and local and is_newer(latest, local):
        raise UpdateError(tr("ff_not_yet", tool=tr(f"method_{method}"), latest=latest, local=local))
    return local


# ── FastVer ───────────────────────────────────────────────────────────────

SHA_RE = re.compile(r"\b([0-9a-fA-F]{64})\b")
SUMS_FILES = ("sha256sums", "sha256sums.txt", "checksums.txt", "checksums.sha256")


def release_sha256(rel, name):
    """Empreinte SHA-256 publiée pour l'asset `name` de la release, ou None si aucune n'est publiée.

    Trois sources sont lues : le fichier « <asset>.sha256 » joint par le workflow de compilation, un fichier
    d'empreintes groupées (SHA256SUMS…) et l'empreinte que GitHub calcule lui-même pour chaque asset.
    Si deux sources se contredisent, l'asset a été remplacé après sa publication : on refuse.

    SHA-256 checksum published for the release's `name` asset, or None if none is published.

    Three sources are read: the “<asset>.sha256” file attached by the build workflow, a grouped checksum
    file (SHA256SUMS…) and the checksum GitHub computes itself for every asset.
    If two sources contradict each other, the asset was replaced after publication: refuse.
    """
    assets = {str(a.get("name", "")).lower(): a for a in rel.get("assets") or [] if isinstance(a, dict)}
    found = set()
    side = assets.get(name.lower() + ".sha256")
    if side and side.get("browser_download_url"):
        m = SHA_RE.search(http_get(side["browser_download_url"], accept="application/octet-stream",
                                   limit=4096).decode("ascii", "replace"))
        if m:
            found.add(m.group(1).lower())
    for sums in SUMS_FILES:
        a = assets.get(sums)
        if a and a.get("browser_download_url"):
            text = http_get(a["browser_download_url"], accept="application/octet-stream",
                            limit=64 * 1024).decode("utf-8", "replace")
            for line in text.splitlines():
                parts = line.strip().split()
                if len(parts) >= 2 and parts[-1].lstrip("*").lower() == name.lower() and SHA_RE.fullmatch(parts[0]):
                    found.add(parts[0].lower())
            break
    digest = str((assets.get(name.lower()) or {}).get("digest") or "")
    if digest.lower().startswith("sha256:") and SHA_RE.fullmatch(digest[7:]):
        found.add(digest[7:].lower())
    if len(found) > 1:
        raise UpdateError(tr("checksum_conflict", name=name))
    return found.pop() if found else None


def app_check():
    try:
        rel = latest_release(UPDATE_REPO)
    except NoRelease:
        return dict(latest=None, url=None, action=None, sha256=None)
    tag = str(rel.get("tag_name", ""))
    page = safe_page(rel.get("html_url"), f"https://github.com/{UPDATE_REPO}/releases/latest")
    by_name = {str(a.get("name", "")).lower(): a for a in rel.get("assets") or []}
    name = next((n for n in APP_ASSETS if n.lower() in by_name), None)   # aucun (« frozen ») → page
                                                                          # none (“frozen”) → page
    asset = by_name[name.lower()].get("browser_download_url") if name else None
    sha = release_sha256(rel, name) if asset else None
    if not asset or not sha:
        # Sans le fichier attendu ou sans empreinte pour le vérifier, aucune installation automatique :
        # on propose seulement d'ouvrir la page de la version.
        # Without the expected file, or without a checksum to verify it, no automatic install:
        # only offer to open the release page.
        return dict(latest=tag.lstrip("vV"), url=page, action="page", sha256=None, no_checksum=bool(asset))
    return dict(latest=tag.lstrip("vV"), url=asset, action="update", sha256=sha, no_checksum=False)


def _download_verified(url, sha256, limit):
    """Télécharge `url` et vérifie son empreinte SHA-256 avant de l'utiliser.
    Downloads `url` and checks its SHA-256 checksum before using it."""
    if not sha256 or not SHA_RE.fullmatch(sha256):
        raise UpdateError(tr("bad_checksum"))
    data = http_get(url, accept="application/octet-stream", timeout=120, limit=limit)
    if not hmac.compare_digest(hashlib.sha256(data).hexdigest(), sha256.lower()):
        write_log(f"Empreinte refusée pour {url} : attendu {sha256}, obtenu {hashlib.sha256(data).hexdigest()}")
        raise UpdateError(tr("bad_checksum"))
    return data


def _looks_genuine(data):
    """Contrôle de forme en plus de l'empreinte : un vrai FastVer.exe commence par « MZ » et porte le nom du
    produit dans ses infos de version (UTF-16) ; une AppImage est un exécutable ELF marqué « AI\\x02 ».
    Shape check on top of the checksum: a genuine FastVer.exe starts with “MZ” and carries the product name in
    its version info (UTF-16); an AppImage is an ELF executable marked “AI\\x02”."""
    if len(data) < (2 if PACKAGE == "exe-cli" else 5) * 1024 * 1024:   # la version console est plus légère
        return False                                                     # the console version is lighter
    if PACKAGE in ("exe", "exe-cli"):
        return data[:2] == b"MZ" and "FastVer".encode("utf-16-le") in data
    return data[:4] == b"\x7fELF" and data[8:11] == b"AI\x02"


def app_install_binary(url, sha256):
    """Remplace FastVer.exe ou l'AppImage. Un programme en cours d'exécution ne peut pas être écrasé, mais il
    peut être renommé (Windows comme Linux) : l'ancien fichier devient la copie de sauvegarde.
    Replaces FastVer.exe or the AppImage. A running program can't be overwritten, but it can be renamed
    (on Windows as on Linux): the old file becomes the backup copy."""
    data = _download_verified(url, sha256, 300 * 1024 * 1024)
    if not _looks_genuine(data):
        raise UpdateError(tr("bad_download"))
    target = APP_PATH
    backup = os.path.join(os.path.dirname(target), BACKUP_NAME.format(v=APP_VERSION))
    new = target + ".new"
    try:
        with open(new, "wb") as f:
            f.write(data)
        if os.name != "nt":
            os.chmod(new, 0o755)   # l'AppImage doit rester exécutable / the AppImage must stay executable
    except OSError as e:
        _silent_remove(new)        # pas de fichier partiel laissé à côté du programme (disque plein…)
                                   # no partial file left next to the program (disk full…)
        raise UpdateError(tr("write_error", path=new, err=e))
    try:
        os.replace(target, backup)   # renommer l'exe en cours d'exécution est autorisé
                                     # renaming the running exe is allowed
    except OSError as e:
        _silent_remove(new)
        raise UpdateError(tr("write_error", path=target, err=e))
    try:
        os.replace(new, target)
    except OSError as e:
        # Le nouvel exe n'a pas pu prendre la place : on remet l'ancien, pour ne jamais rester sans FastVer.
        # The new exe couldn't take its place: put the old one back, so FastVer is never left missing.
        try:
            os.replace(backup, target)
        except OSError as e2:
            write_log(f"Restauration impossible de {backup} vers {target} : {e2!r}")
        _silent_remove(new)
        raise UpdateError(tr("write_error", path=target, err=e))
    write_log(f"{os.path.basename(target)} mis à jour : {APP_VERSION} → nouvelle version, SHA-256 {sha256} "
              f"(copie de l'ancienne : {backup})")
    return None


def _silent_remove(path):
    try:
        os.remove(path)
    except OSError:
        pass


def app_install(url, sha256):
    """Télécharge la nouvelle version, vérifie son empreinte, garde une copie de l'actuelle puis la remplace.
    Downloads the new version, checks its checksum, keeps a copy of the current one, then replaces it."""
    if PACKAGE in ("exe", "exe-cli", "appimage"):
        return app_install_binary(url, sha256)
    if PACKAGE != "script":
        raise UpdateError(tr("no_command"))
    try:
        text = _download_verified(url, sha256, 8 * 1024 * 1024).decode("utf-8")
    except UnicodeDecodeError:
        raise UpdateError(tr("bad_download"))
    m = re.search(r'^APP_VERSION = "([^"]+)"', text, re.M)
    if 'APP_NAME = "FastVer"' not in text or not m:
        raise UpdateError(tr("bad_download"))
    try:
        compile(text, "fastver.py", "exec")
    except (SyntaxError, ValueError):
        raise UpdateError(tr("bad_download"))
    target = APP_PATH
    backup = os.path.join(os.path.dirname(target), BACKUP_NAME.format(v=APP_VERSION))
    tmp = target + ".new"
    try:
        shutil.copy2(target, backup)
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, target)
    except OSError as e:
        _silent_remove(tmp)
        raise UpdateError(tr("write_error", path=target, err=e))
    write_log(f"FastVer mis à jour : {APP_VERSION} → {m.group(1)}, SHA-256 {sha256} "
              f"(copie de l'ancienne version : {backup})")
    return m.group(1)


def list_backups():
    """Copies gardées après les mises à jour, à côté du programme (jamais d'autres fichiers).
    Copies kept after updates, next to the program (never any other files)."""
    if not BACKUP_NAME:
        return []
    pattern = os.path.join(os.path.dirname(APP_PATH), BACKUP_NAME.format(v="*"))
    return sorted(p for p in glob.glob(pattern)
                  if os.path.isfile(p) and os.path.abspath(p) != APP_PATH)


def delete_backups(paths):
    done = 0
    for p in paths:
        try:
            os.remove(p)
            done += 1
        except OSError as e:
            write_log(f"Copie non supprimée ({p}) : {e!r}")
    return done


# ════════════════════════════════════════════════════════════════════════════
#  Préparation des informations à afficher
#  Preparing the information to display
# ════════════════════════════════════════════════════════════════════════════

def row_value(data, key):
    for k, v in data.rows:
        if k == key:
            return v
    return ""


ARCH_RE = re.compile(r"\s+(x86_64|x86|amd64|x64|aarch64|arm64|armv7l|i[3-6]86|riscv64)$", re.I)


def os_info(data):
    m = data.modules
    o, k, ti = m.get("os") or {}, m.get("kernel") or {}, m.get("title") or {}
    pretty = ARCH_RE.sub("", o.get("prettyName") or o.get("name") or row_value(data, "OS")
                         or platform.system()).strip()
    name = (o.get("name") or pretty.split(" ")[0]).strip()
    if pretty.startswith(name) and pretty != name:
        first, rest = name, pretty[len(name):].strip()
    else:
        parts = pretty.split(" ", 1)
        first, rest = parts[0], (parts[1] if len(parts) > 1 else "")
    os_id = (o.get("id") or name).lower()
    is_win = "windows" in os_id or "win32" in (k.get("name") or "").lower()
    is_mac = "mac" in os_id or "darwin" in (k.get("name") or "").lower()

    if is_win:
        full = "Microsoft Windows"
    elif is_mac:
        full = "Apple macOS"
    elif k.get("name") == "Linux" and "linux" not in name.lower() and "android" not in os_id:
        full = f"{name} GNU/Linux"
    else:
        full = name

    ver = o.get("versionID") or o.get("version") or ""
    if is_win:
        pool = " ".join(str(x) for x in (o.get("version"), o.get("prettyName"), k.get("version"),
                                          k.get("displayVersion"), row_value(data, "Kernel")) if x)
        mm = re.search(r"\b\d\d[Hh]\d\b", pool)
        ver = mm.group(0).upper() if mm else ver
        rel = (k.get("release") or "").split(".")
        build = ".".join(rel[2:]) if len(rel) >= 3 else (k.get("release") or "")
        line2 = tr("version_build", ver=ver, build=build) if ver else tr("build_only", build=build)
    else:
        kern = " ".join(x for x in (k.get("name"), k.get("release")) if x) or row_value(data, "Kernel")
        line2 = tr("version_kernel", ver=ver, kern=kern) if ver else tr("kernel_only", kern=kern)

    user = ti.get("userName") or (data.title.split("@")[0] if "@" in data.title else "") or getpass.getuser()
    owner = ti.get("fullUserName") or user
    host = ti.get("hostName") or (data.title.split("@", 1)[1] if "@" in data.title else platform.node())
    tags = [str(o.get("codename") or "").strip().title(), k.get("architecture") or platform.machine()]
    return dict(pretty=pretty, first=first, rest=rest, full=full, line2=line2, owner=owner,
                user=user, host=host, tags=[t for t in tags if t])


def spec_rows(data, inf):
    rows = []
    if inf["host"]:
        rows.append((tr("device_name"), "", inf["host"], None))
    up = (data.modules.get("uptime") or {}).get("uptime")
    for k, v in data.rows:
        pct = None
        base = k.split(" (")[0]
        if base == "Uptime":
            v = fmt_uptime(up) if up else v if LANG != "fr" else re.sub(
                r"\b(days?|hours?|mins?|secs?)\b",
                lambda mm: {"day": "jour", "days": "jours", "hour": "heure", "hours": "heures",
                            "min": "min", "mins": "min", "sec": "s", "secs": "s"}[mm.group(1)], v)
        if base in GAUGE_KEYS:
            mm = re.search(r"(\d{1,3}(?:[.,]\d+)?)\s?%", v)
            if mm:
                pct = min(100.0, float(mm.group(1).replace(",", ".")))
        rows.append((translate_key(k), k, v, pct))
    if data.version:
        rows.append((data.engine, "", tr("version", v=data.version), None))
    return rows


def license_url(data):
    """Licence de l'outil qui a fourni les données (toutes MIT). / License of the tool that provided the data."""
    eng = getattr(data, "engine", "Fastfetch")
    return HYFETCH_LICENSE_URL if eng == "neowofetch" else NEOFETCH_LICENSE_URL if eng == "Neofetch" else LICENSE_URL


def logo_accent(data):
    """Couleur dominante (saturée) du logo, pour teinter toute l'interface.
    Dominant (saturated) logo color, used to tint the whole interface."""
    weights = {}
    for line in (data.logo if data else []):
        for txt, fg, _ in line:
            if not fg:
                continue
            h, l, s = to_hls(fg)
            if s >= 0.3 and 0.08 < luminance(fg) < 0.95:
                weights[fg] = weights.get(fg, 0) + len(txt.strip())
    return max(weights, key=weights.get) if weights else None


def tame_accent(base):
    """Ramène l'accent dans la plage de luminosité des couleurs d'accent Windows.
    Brings the accent into the brightness range of Windows accent colors."""
    h, l, s = to_hls(base)
    return from_hls(h, min(max(l, 0.36), 0.48), max(s, 0.6))


# ════════════════════════════════════════════════════════════════════════════
#  Interface WinUI 3 (Fluent Design) — PySide6 + QFluentWidgets
#  WinUI 3 interface (Fluent Design) — PySide6 + QFluentWidgets
# ════════════════════════════════════════════════════════════════════════════

PIP_PACKAGE = "PySide6-Fluent-Widgets"
# Réparation : mêmes paquets que la compilation (PySide6-Essentials, sans le PySide6 complet de plusieurs centaines
# de Mo), bornés à la version majeure testée pour ne pas installer une version incompatible.
# Repair: same packages as the build (PySide6-Essentials, without the full PySide6 of several hundred MB),
# capped at the tested major version so an incompatible release isn't installed.
PIP_DEPS = ["PySide6-Essentials>=6.8,<7", "PySideSix-Frameless-Window>=0.7,<1", "darkdetect>=0.8"]
PIP_NODEPS = ["PySide6-Fluent-Widgets>=1.11,<2"]
PIP_TIMEOUT = 900   # secondes par commande pip / seconds per pip command


def _fix_streams():
    """Évite les plantages d'affichage : pythonw (pas de console) ou console non UTF-8.
    Prevents output crashes: pythonw (no console) or a non-UTF-8 console."""
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name)
        if stream is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
        else:
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def tk_message(title, message, ask=False):
    """Boîte de dialogue de secours (Tkinter, fourni avec Python sous Windows).
    Fallback dialog box (Tkinter, bundled with Python on Windows)."""
    if os.name == "nt":
        # Sous Windows, la boîte native suffit (et FastVer.exe n'embarque pas Tkinter).
        # On Windows the native box is enough (and FastVer.exe doesn't bundle Tkinter).
        try:
            flags = 0x24 if ask else 0x10  # MB_YESNO | MB_ICONQUESTION, ou MB_ICONERROR
                                           # MB_YESNO | MB_ICONQUESTION, or MB_ICONERROR
            return ctypes.windll.user32.MessageBoxW(None, str(message), str(title), flags | 0x10000) == 6  # IDYES
        except Exception:
            pass
    if "PySide6.QtWidgets" in sys.modules:
        # Qt déjà chargé (cas de l'AppImage, qui n'embarque pas Tkinter) : boîte de dialogue Qt.
        # Qt already loaded (the AppImage's case, which doesn't bundle Tkinter): Qt dialog box.
        try:
            qtw = sys.modules["PySide6.QtWidgets"]
            if qtw.QApplication.instance() is None:
                tk_message.app = qtw.QApplication([])   # gardée en vie le temps de la boîte / kept alive for the box
            box = qtw.QMessageBox
            if ask:
                return box.question(None, str(title), str(message)) == box.StandardButton.Yes
            box.critical(None, str(title), str(message))
            return False
        except Exception:
            pass
    try:
        import tkinter
        from tkinter import messagebox
        root = tkinter.Tk()
        root.withdraw()
        res = (messagebox.askyesno if ask else messagebox.showerror)(title, message, parent=root)
        root.destroy()
        return res
    except Exception:
        print(f"{title}\n{message}", file=sys.stderr)
        return False


def fatal_error(exc_text):
    write_log(exc_text)
    tail = "\n".join(exc_text.strip().splitlines()[-6:])
    tk_message(tr("fatal_title"), tr("fatal_msg", tail=tail, log=LOG_PATH))


REPAIR_FLAG = "--repair-deps"
WAIT_ENV = "FASTVER_WAIT_PID"   # PID de l'instance précédente à attendre (redémarrage après mise à jour)
                                # PID of the previous instance to wait for (restart after an update)


def console_python():
    """python.exe plutôt que pythonw.exe : pip a besoin d'une vraie console.
    python.exe rather than pythonw.exe: pip needs a real console."""
    py = sys.executable
    if py.lower().endswith("pythonw.exe"):
        alt = py[:-len("pythonw.exe")] + "python.exe"
        if os.path.isfile(alt):
            return alt
    return py


def offer_repair(err):
    """Qt n'a pas pu être chargé : propose la réparation, puis quitte AVANT d'appeler pip.

    Une tentative d'import de PySide6 peut laisser Qt6Core.dll chargée dans ce processus ;
    Windows la verrouille alors, et pip échoue avec « [WinError 5] Accès refusé ».
    La réparation tourne donc dans un nouveau processus, une fois celui-ci fermé.

    Qt couldn't be loaded: offers the repair, then quits BEFORE calling pip.

    An attempt to import PySide6 can leave Qt6Core.dll loaded in this process;
    Windows then locks it, and pip fails with “[WinError 5] Access is denied”.
    The repair therefore runs in a new process, once this one has closed.
    """
    write_log(f"Import de l'interface impossible : {err!r}")
    if not tk_message(tr("deps_title"), tr("deps_msg", err=err), ask=True):
        sys.exit(1)
    args = [a for a in sys.argv[1:] if a != REPAIR_FLAG]
    subprocess.Popen([console_python(), os.path.abspath(__file__), REPAIR_FLAG, str(os.getpid())] + args,
                     close_fds=True, **NO_WINDOW)
    sys.exit(0)


def _wait_for_exit(pid, timeout=15.0):
    """Attend la fin du processus FastVer précédent (pour libérer ses DLL).
    Waits for the previous FastVer process to end (to release its DLLs)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            if os.name == "nt":
                h = ctypes.windll.kernel32.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
                if not h:
                    return
                ctypes.windll.kernel32.WaitForSingleObject(h, int((deadline - time.time()) * 1000))
                ctypes.windll.kernel32.CloseHandle(h)
                return
            os.kill(pid, 0)
        except (OSError, ValueError):
            return
        time.sleep(0.2)


def run_repair(argv):
    """Mode réparation : n'importe jamais Qt, installe les paquets puis relance FastVer.
    Repair mode: never imports Qt, installs the packages, then restarts FastVer."""
    import tkinter  # mode réparation : Qt n'est jamais chargé, l'import tardif est sans risque
                    # repair mode: Qt is never loaded, so a late import is safe
    from tkinter import messagebox, ttk

    rest = list(argv)
    if rest and rest[0].isdigit():
        _wait_for_exit(int(rest.pop(0)))

    # Paquet déjà présent mais inutilisable → installation abîmée : on force la réinstallation.
    # Package already present but unusable → broken install: force a reinstall.
    broken = any(importlib.util.find_spec(m) is not None
                 for m in ("PySide6", "qfluentwidgets", "qframelesswindow"))
    cmd = [console_python(), "-m", "pip", "install", "--disable-pip-version-check"]
    if sys.prefix == sys.base_prefix:  # hors environnement virtuel
                                       # outside a virtual environment
        cmd.append("--user")
        # Python « géré par le système » (Debian, Ubuntu, Fedora…) : pip refuse d'installer sans cette option,
        # même avec --user. Elle n'agit que dans le dossier de l'utilisateur.
        # “Externally managed” Python (Debian, Ubuntu, Fedora…): pip refuses to install without this option,
        # even with --user. It only affects the user's own folder.
        if os.path.isfile(os.path.join(sysconfig.get_path("stdlib") or "", "EXTERNALLY-MANAGED")):
            cmd.append("--break-system-packages")
    if broken:
        cmd.append("--force-reinstall")
    cmds = [cmd + PIP_DEPS, cmd + ["--no-deps"] + PIP_NODEPS]

    while True:
        root = tkinter.Tk()
        root.title("FastVer")
        root.resizable(False, False)
        msg = tr("deps_repairing") if broken else tr("deps_installing")
        ttk.Label(root, text=msg, padding=(24, 20, 24, 8)).pack()
        bar = ttk.Progressbar(root, mode="indeterminate", length=320)
        bar.pack(padx=24, pady=(0, 24))
        bar.start(12)
        root.update_idletasks()
        root.geometry(f"+{(root.winfo_screenwidth() - root.winfo_reqwidth()) // 2}"
                      f"+{(root.winfo_screenheight() - root.winfo_reqheight()) // 3}")
        result = {}

        def work():
            out = ""
            try:
                for c in cmds:
                    write_log("Commande : " + " ".join(c))
                    try:
                        p = subprocess.run(c, capture_output=True, text=True, errors="replace",
                                           timeout=PIP_TIMEOUT, stdin=subprocess.DEVNULL, **NO_WINDOW)
                    except subprocess.TimeoutExpired:
                        # réseau figé : on rend la main au lieu de bloquer la fenêtre indéfiniment
                        # stalled network: give control back instead of blocking the window forever
                        result.update(code=-1, out=out + f"pip : délai dépassé ({PIP_TIMEOUT} s) / timed out")
                        return
                    out += (p.stdout or "") + (p.stderr or "")
                    if p.returncode != 0:
                        result.update(code=p.returncode, out=out)
                        return
                result.update(code=0, out=out)
            finally:
                root.after(0, root.destroy)

        threading.Thread(target=work, daemon=True).start()
        root.mainloop()
        out = result.get("out", "")
        write_log(out)
        if result.get("code") == 0:
            break

        tail = "\n".join(out.strip().splitlines()[-4:])
        locked = "WinError 5" in out or "Accès refusé" in out or "Access is denied" in out
        hint = tr("deps_locked") if locked else tr("deps_net", ver=platform.python_version())
        r = tkinter.Tk()
        r.withdraw()
        again = messagebox.askretrycancel(tr("deps_fail_title"),
                                          tr("deps_fail_msg", pkg=PIP_PACKAGE, tail=tail, hint=hint, log=LOG_PATH),
                                          parent=r)
        r.destroy()
        if not again:
            sys.exit(1)

    # Relance FastVer dans un processus neuf, qui chargera les modules fraîchement installés.
    # Restart FastVer in a fresh process, which will load the newly installed modules.
    subprocess.Popen([sys.executable, os.path.abspath(__file__)] + rest, close_fds=True)
    sys.exit(0)


_fix_streams()

if __name__ == "__main__" and not FROZEN and len(sys.argv) > 1 and sys.argv[1] == REPAIR_FLAG:
    run_repair(sys.argv[2:])  # ne revient jamais
                              # never returns

# ════════════════════════════════════════════════════════════════════════════
#  Version en ligne de commande (--cli) : n'utilise ni Qt ni QFluentWidgets
#  Command-line version (--cli): uses neither Qt nor QFluentWidgets
# ════════════════════════════════════════════════════════════════════════════

def cli_requested(argv):
    """Vrai pour « fastver --cli … », FastVer-cli.exe ou un lien nommé « fastver-cli ».
    True for “fastver --cli …”, FastVer-cli.exe or a link named “fastver-cli”."""
    if "--cli" in argv[1:] or PACKAGE == "exe-cli":
        return True
    name = os.environ.get("ARGV0") if APPIMAGE else argv[0]   # nom sous lequel l'AppImage a été lancée
    name = os.path.basename(name or "").lower()               # name the AppImage was launched under
    return name.startswith("fastver") and "cli" in name


def parse_cli_args(argv):
    p = argparse.ArgumentParser(prog="fastver --cli", description=tr("cli_desc_cli"), epilog=tr("cli_epilog"))
    p.add_argument("--cli", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("-s", "--specs", action="store_true", help=tr("cli_specs"))
    p.add_argument("--json", action="store_true", help=tr("cli_json"))
    p.add_argument("--no-color", action="store_true", help=tr("cli_no_color"))
    p.add_argument("--no-logo", action="store_true", help=tr("cli_no_logo"))
    p.add_argument("--check", action="store_true", help=tr("cli_check"))
    p.add_argument("--update", choices=("fastfetch", "fastver", "all"), help=tr("cli_update"))
    p.add_argument("--backups", action="store_true", help=tr("cli_backups"))
    p.add_argument("--delete-backups", action="store_true", help=tr("cli_delete_backups"))
    p.add_argument("-y", "--yes", action="store_true", help=tr("cli_yes"))
    p.add_argument("--demo", action="store_true", help=tr("cli_demo"))
    p.add_argument("--fastfetch", metavar="PATH", help=tr("cli_fastfetch"))
    p.add_argument("--engine", choices=ENGINES, default=None, help=tr("cli_engine"))
    p.add_argument("--neofetch", metavar="PATH", help=tr("cli_neofetch"))
    p.add_argument("--lang", choices=("auto", "fr", "en"), default=None, help=tr("cli_lang"))
    p.add_argument("--version", action="version", version=f"FastVer {APP_VERSION} (build {BUILD})")
    return p.parse_args(argv)


def chosen_tool(args):
    """(outil choisi, chemin explicite) : l'option --engine passe avant le réglage enregistré.
    (chosen tool, explicit path): the --engine option comes before the saved setting."""
    engine = getattr(args, "engine", None) or SETTINGS["engine"]
    return engine, (args.neofetch if engine == "neofetch" else args.fastfetch)


def attach_parent_console():
    """FastVer.exe n'a pas de console : « FastVer.exe --cli » écrit alors dans celle de l'invite qui l'a lancé.
    FastVer.exe has no console: “FastVer.exe --cli” then writes to the console of the prompt that started it."""
    if os.name != "nt" or PACKAGE != "exe":
        return
    try:
        if ctypes.windll.kernel32.AttachConsole(-1):   # ATTACH_PARENT_PROCESS
            sys.stdout = open("CONOUT$", "w", encoding="utf-8", errors="replace")
            sys.stderr = open("CONOUT$", "w", encoding="utf-8", errors="replace")
            sys.stdin = open("CONIN$", "r", encoding="utf-8", errors="replace")
    except Exception:
        pass


def enable_vt():
    """Active les séquences ANSI dans la console Windows. Vrai si elles sont utilisables.
    Turns on ANSI sequences in the Windows console. True if they can be used."""
    if os.name != "nt":
        return True
    try:
        k = ctypes.windll.kernel32
        h = k.GetStdHandle(-11)   # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if not k.GetConsoleMode(h, ctypes.byref(mode)):
            return False
        return bool(k.SetConsoleMode(h, mode.value | 0x0004))   # ENABLE_VIRTUAL_TERMINAL_PROCESSING
    except Exception:
        return False


class Painter:
    """Mise en couleur pour le terminal : couleurs 24 bits si le terminal les annonce, sinon 256 couleurs.
    Terminal coloring: 24-bit colors if the terminal announces them, otherwise 256 colors."""

    def __init__(self, enabled):
        self.on = enabled
        ct = os.environ.get("COLORTERM", "").lower()
        self.truecolor = "truecolor" in ct or "24bit" in ct or bool(os.environ.get("WT_SESSION")) \
            or os.environ.get("TERM_PROGRAM") in ("vscode", "iTerm.app", "WezTerm")

    @staticmethod
    def _xterm(r, g, b):
        def cube(v):
            return 0 if v < 48 else 1 if v < 115 else (v - 35) // 40
        ci = 16 + 36 * cube(r) + 6 * cube(g) + cube(b)
        cr, cg, cb = [(0, 95, 135, 175, 215, 255)[cube(v)] for v in (r, g, b)]
        gray = round(((r + g + b) / 3 - 8) / 10)
        gi, gv = 232 + max(0, min(23, gray)), 8 + 10 * max(0, min(23, gray))
        dc = (cr - r) ** 2 + (cg - g) ** 2 + (cb - b) ** 2
        dg = (gv - r) ** 2 + (gv - g) ** 2 + (gv - b) ** 2
        return gi if dg < dc else ci

    def __call__(self, text, color=None, bold=False, dim=False, link=None):
        if not self.on or not text or (not text.strip() and not link):
            return text
        codes = []
        if bold:
            codes.append("1")
        if dim:
            codes.append("2")
        if color:
            r, g, b = hex2rgb(color)
            codes.append(f"38;2;{r};{g};{b}" if self.truecolor else f"38;5;{self._xterm(r, g, b)}")
        out = f"\x1b[{';'.join(codes)}m{text}\x1b[0m" if codes else text
        if link:
            out = f"\x1b]8;;{link}\x1b\\{out}\x1b]8;;\x1b\\"   # lien cliquable (OSC 8) / clickable link
        return out


def cli_width():
    return max(40, min(shutil.get_terminal_size((100, 24)).columns, 120))


def wrap_plain(text, width, indent=""):
    import textwrap
    return textwrap.wrap(text, width=max(10, width), subsequent_indent=indent,
                         break_long_words=True, break_on_hyphens=False) or [""]


def card_lines(d, inf, paint, accent, width):
    """Lignes de la fiche « À propos » : (texte affiché, longueur visible).
    Lines of the “About” card: (displayed text, visible length)."""
    out = []

    def add(plain, styled=None):
        out.append((styled if styled is not None else plain, len(plain)))

    def para(text, **style):
        for ln in wrap_plain(text, width):
            add(ln, paint(ln, **style))

    head = f"{inf['first']} {inf['rest']}".strip()
    if len(head) <= width:
        add(head, paint(inf["first"], accent, bold=True) + (" " + paint(inf["rest"], accent) if inf["rest"] else ""))
    else:
        para(head, color=accent, bold=True)
    tags = list(inf["tags"]) + ([f"{d.engine} {d.version}"] if d.version else []) + \
        ([tr("demo_tag")] if d.demo else [])
    if tags:
        para(" · ".join(tags), dim=True)
    add("")
    para(inf["full"], bold=True)
    para(inf["line2"])
    para(tr("copyright", year=d.when.year, owner=inf["owner"]))
    add("")
    link_text = tr("license_link", tool=d.engine)
    lic = tr("license", link="\x00")
    plain = lic.replace("\x00", link_text)
    if len(plain) <= width:
        add(plain, lic.replace("\x00", paint(link_text, accent, link=license_url(d))))
    else:
        para(plain)
    for ln in wrap_plain(inf["owner"], width - 4):
        add("    " + ln, "    " + paint(ln, bold=True))
    if inf["host"]:
        add("    " + inf["host"], "    " + paint(inf["host"], dim=True))
    return out


def print_card(d, args, paint, accent):
    inf = os_info(d)
    width = cli_width()
    logo = [] if args.no_logo else [("".join(paint(t, fg, bold=b) for t, fg, b in line),
                                     sum(len(t) for t, _, _ in line)) for line in d.logo]
    logo_w = max((n for _, n in logo), default=0)
    side = bool(logo) and width - logo_w - 4 >= 44   # logo à gauche si la place le permet
    text = card_lines(d, inf, paint, accent, (width - logo_w - 4) if side else width - 2)
    print()
    if side:
        pad_top = max(0, (len(logo) - len(text)) // 2) if len(logo) > len(text) + 2 else 0
        text = [("", 0)] * pad_top + text
        for i in range(max(len(logo), len(text))):
            ls, ln = logo[i] if i < len(logo) else ("", 0)
            ts, _ = text[i] if i < len(text) else ("", 0)
            print("  " + ls + " " * (logo_w - ln) + "   " + ts if ts else "  " + ls)
    else:
        for ls, _ in logo:
            print("  " + ls)
        if logo:
            print()
        for ts, _ in text:
            print("  " + ts)
    print()
    return inf


def print_specs(d, inf, paint, accent):
    rows = spec_rows(d, inf)
    width = cli_width()
    title = tr("specs_title")
    print("  " + paint(title, accent, bold=True) + "  " + paint(tr("cli_specs_count", n=len(rows)), dim=True))
    key_w = min(max((len(k) for k, *_ in rows), default=10), 26)
    val_w = max(20, width - 2 - key_w - 3 - 2)
    for key, _raw, val, pct in rows:
        keys = wrap_plain(key, key_w)
        vals = wrap_plain(val, val_w)
        if pct is not None:
            bar_w = 12
            n = round(pct / 100 * bar_w)
            if paint.on:
                bar = paint("━" * n, accent) + paint("━" * (bar_w - n), dim=True)
            else:   # sans couleurs, la jauge se lit à la forme des caractères / without colors, read by shape
                bar = "█" * n + "░" * (bar_w - n)
            if len(vals[-1]) + 2 + bar_w <= val_w:
                vals[-1] = vals[-1] + "\x00" + bar
            else:
                vals.append("\x00" + bar)
        for i in range(max(len(keys), len(vals))):
            k = keys[i] if i < len(keys) else ""
            v = vals[i] if i < len(vals) else ""
            v = v.replace("\x00", "  ") if "\x00" in v else v
            print("  " + paint(k.ljust(key_w), dim=True) + "   " + v)
    print()


def update_state(kind, res):
    latest = res.get("latest")
    local = res.get("local") if kind == "fastfetch" else APP_VERSION
    if kind == "fastfetch" and not local:
        return "missing"
    if latest is None:
        return "norelease"
    if is_newer(latest, local):
        return "available"
    return "dev" if is_newer(local, latest) else "uptodate"


def update_text(kind, st, u):
    """Phrase d'état d'une mise à jour (Réglages et CLI), ou "" pour un état sans texte (« idle »…).
    Status sentence of an update (Settings and CLI), or "" for a state without text (“idle”…)."""
    key = {"updated": "st_updated_restart" if kind == "app" else "st_updated"}.get(st, f"st_{st}")
    if st == "available" and u.get("action") == "hint":
        key = "st_hint"
    elif st == "available" and u.get("action") == "page":
        key = "st_no_checksum" if kind == "app" and u.get("no_checksum") else \
            ("st_page" if kind == "fastfetch" else "st_page_app")
    if key not in STRINGS["fr"]:
        return ""
    return tr(key, latest=u.get("latest") or "", repo=UPDATE_REPO, msg=u.get("msg", ""), cmd=u.get("hint"))


def cli_updates(args, paint, accent):
    """--check et --update : même logique que la page Réglages de la fenêtre.
    --check and --update: same logic as the window's Settings page."""
    load_network()   # mode CLI : Qt n'est jamais chargé, l'import tardif est sans risque
                     # CLI mode: Qt is never loaded, so a late import is safe
    kinds = ["fastfetch", "app"]
    if args.update == "fastfetch":
        kinds = ["fastfetch"]
    elif args.update == "fastver":
        kinds = ["app"]
    results, code = {}, 0
    exe = find_fastfetch(args.fastfetch)
    for kind in kinds:
        what = "Fastfetch" if kind == "fastfetch" else APP_NAME
        u = {}
        try:
            u.update(ff_check(exe) if kind == "fastfetch" else app_check())
            st = update_state(kind, u)
        except Exception as e:
            st, code = "error", 1
            u["msg"] = str(e) or e.__class__.__name__
        if args.update and st in ("available", "missing") and u.get("action") == "update":
            if not args.json:
                print("  " + paint(tr("cli_updating", what=what), dim=True), flush=True)
            try:
                if kind == "fastfetch":
                    local = ff_update(exe, u.get("method"), u.get("latest"))
                    u.update(local=local or u.get("latest"), latest=local or u.get("latest"))
                else:
                    u["latest"] = app_install(u.get("url"), u.get("sha256")) or u.get("latest")
                st = "updated"
            except Exception as e:
                st, code = "error", 1
                u["msg"] = str(e) or e.__class__.__name__
        if kind == "fastfetch":
            if exe and not u.get("local"):
                try:
                    u["local"] = ff_local_version(exe)   # GitHub injoignable : la version locale reste utile
                except Exception:                        # GitHub unreachable: the local version is still useful
                    pass
            local = u.get("local") or ""
            title = (f"Fastfetch {local}".strip() + (" · " + tr(f"method_{u['method']}") if u.get("method") else "")) \
                if exe else tr("ff_not_installed")
        else:
            title = f"{APP_NAME} {APP_VERSION}"
        text = update_text(kind, st, u)
        results["fastfetch" if kind == "fastfetch" else "fastver"] = dict(
            state=st, installed=(u.get("local") or None) if kind == "fastfetch" else APP_VERSION,
            latest=u.get("latest"), action=u.get("action") if st in ("available", "missing") else None,
            url=u.get("url") if u.get("action") == "page" else None,
            message=text)
        if not args.json:
            color = {"available": accent, "error": "#E74856", "updated": "#16C60C", "uptodate": None}.get(st)
            print("  " + paint(title, bold=True))
            print("  " + paint(text, color))
            if st == "available" and u.get("action") == "page" and u.get("url"):
                print("  " + paint(tr("cli_page", url=u["url"]), dim=True, link=u["url"]))
            print()
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return code


def cli_backups(args, paint):
    if not BACKUP_NAME:
        print("  " + tr("cli_no_backups_here"))
        return 0
    found = list_backups()
    if not found:
        print("  " + tr("cli_no_backups"))
        return 0
    total = sum(os.path.getsize(p) for p in found)
    print("  " + paint(tr("backups_title"), bold=True) + "  " + paint(fmt_bytes(total), dim=True))
    for p in found:
        print("  " + p + "  " + paint(fmt_bytes(os.path.getsize(p)), dim=True))
    if not args.delete_backups:
        return 0
    if not args.yes:
        ask = tr("cli_confirm_delete_1") if len(found) == 1 else tr("cli_confirm_delete", n=len(found))
        try:
            answer = input("  " + ask).strip().lower()
        except EOFError:
            answer = ""
            print()
        if answer not in tr("cli_yes_words"):
            print("  " + tr("cli_cancelled"))
            return 1
    n = delete_backups(found)
    print("  " + tr("backups_deleted_1" if n == 1 else "backups_deleted", n=n))
    return 0 if n == len(found) else 1


def cli_json(d, args):
    inf = os_info(d)
    print(json.dumps(dict(
        fastver=APP_VERSION, engine=d.engine, engine_version=d.version or None,
        fastfetch=(d.version or None) if d.engine == "Fastfetch" else None, demo=d.demo,
        os=dict(name=inf["pretty"], family=inf["full"], version=inf["line2"], owner=inf["owner"],
                user=inf["user"], host=inf["host"], tags=inf["tags"]),
        specs=[dict(key=k, id=raw or None, value=v, percent=pct) for k, raw, v, pct in spec_rows(d, inf)],
    ), ensure_ascii=False, indent=2))


def cli_main(argv):
    attach_parent_console()
    args = parse_cli_args(argv)
    if args.lang:
        set_language(args.lang)
    color = not args.no_color and not args.json and not os.environ.get("NO_COLOR") \
        and sys.stdout.isatty() and enable_vt()
    paint = Painter(color)
    write_log(f"FastVer {APP_VERSION} build {BUILD} (CLI) — {APP_PATH} — Python {platform.python_version()}")

    if args.backups or args.delete_backups:
        return cli_backups(args, paint)
    if args.check or args.update:
        return cli_updates(args, paint, "#3A96DD")

    if args.demo:
        d = demo_data()
    else:
        engine, custom = chosen_tool(args)
        exe = find_tool(engine, custom)
        if not exe:
            k = "nf" if engine == "neofetch" else "ff"
            print(tr(f"{k}_missing_title") + "\n" + tr(f"{k}_missing_msg"), file=sys.stderr)
            return 1
        try:
            d = load_tool(engine, exe)
        except Exception as e:
            print(tr("tool_failed_title", tool=tool_name(engine, exe)) + "\n" + str(e), file=sys.stderr)
            return 1
    if args.json:
        cli_json(d, args)
        return 0
    accent = tame_accent(logo_accent(d) or "#0067C0")
    # L'accent est éclairci pour rester lisible sur un terminal sombre comme clair.
    # The accent is lightened to stay readable on a dark terminal as well as a light one.
    h, l, s_ = to_hls(accent)
    accent = from_hls(h, 0.6, max(s_, 0.6))
    inf = print_card(d, args, paint, accent)
    if args.specs:
        print_specs(d, inf, paint, accent)
    return 0


if __name__ == "__main__" and cli_requested(sys.argv):
    try:
        sys.exit(cli_main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except SystemExit:
        raise
    except BaseException:
        write_log("Erreur en mode CLI :\n" + traceback.format_exc())
        traceback.print_exc()
        sys.exit(1)


def parse_args(argv=None):
    p = argparse.ArgumentParser(prog="fastver", description=tr("cli_desc"))
    p.add_argument("--demo", action="store_true", help=tr("cli_demo"))
    p.add_argument("--theme", choices=("auto", "light", "dark"), default="auto", help=tr("cli_theme"))
    p.add_argument("--accent", default="logo", help=tr("cli_accent"))
    p.add_argument("--version", action="version", version=f"FastVer {APP_VERSION} (build {BUILD})")
    p.add_argument("--expand", action="store_true", help=tr("cli_expand"))
    p.add_argument("--backdrop", choices=("acrylic", "solid"), default=None, help=tr("cli_backdrop"))
    p.add_argument("--mica", dest="backdrop", action="store_const", const="acrylic", help=argparse.SUPPRESS)
    p.add_argument("--wallpaper", metavar="IMAGE", help=tr("cli_wallpaper"))
    p.add_argument("--fastfetch", metavar="PATH", help=tr("cli_fastfetch"))
    p.add_argument("--engine", choices=ENGINES, default=None, help=tr("cli_engine"))
    p.add_argument("--neofetch", metavar="PATH", help=tr("cli_neofetch"))
    p.add_argument("--lang", choices=("auto", "fr", "en"), default=None, help=tr("cli_lang"))
    p.add_argument("--cli", action="store_true", help=tr("cli_cli"))   # traité avant Qt / handled before Qt
    p.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS)  # contrôle automatique (CI)
                                                                              # automatic check (CI)
    args = p.parse_args(argv)
    if args.selftest:
        args.demo = True
    return args


def early_start(argv=None):
    """Lancement de la fenêtre, avant même le chargement de Qt : lit les options (--help et --version répondent
    sans attendre Qt) et lance la lecture de Fastfetch, qui se fait ainsi pendant que Qt se charge et que la
    fenêtre se construit. Renvoie (options, (chemin de Fastfetch, tâche) ou None).
    Window launch, before Qt is even loaded: reads the options (--help and --version answer without waiting
    for Qt) and starts reading Fastfetch, which thus happens while Qt loads and the window is built.
    Returns (options, (Fastfetch path, job) or None)."""
    args = parse_args(argv)
    if args.lang:
        set_language(args.lang)  # pour cette session seulement (non enregistré)
                                 # for this session only (not saved)
    engine, custom = chosen_tool(args)
    exe = None if args.demo else find_tool(engine, custom)
    return args, ((exe, Job(load_tool, engine, exe)) if exe else None)


EARLY = early_start() if __name__ == "__main__" else None
load_network()   # avant Qt (cf. Python 3.15) / before Qt (see Python 3.15)

try:
    # QFluentWidgets essaie de charger numpy, scipy, Pillow et colorthief pour son AcrylicLabel, inutile ici
    # (FastVer dessine son propre acrylique) : sans cette ligne, numpy seul coûte ~70 ms au démarrage s'il est
    # installé. Le module est marqué absent ; QFluentWidgets prévoit ce cas et continue sans lui.
    # QFluentWidgets tries to load numpy, scipy, Pillow and colorthief for its AcrylicLabel, useless here
    # (FastVer draws its own acrylic): without this line, numpy alone costs ~70 ms at startup if installed.
    # The module is marked as missing; QFluentWidgets handles that case and carries on without it.
    sys.modules.setdefault("qfluentwidgets.common.image_utils", None)
    from PySide6.QtCore import (QEvent, QLockFile, QObject, QPoint, QPointF, QRect, QRectF, QSize, Qt, QTimer,
                                QUrl, Signal, Slot)
    from PySide6.QtGui import (QBrush, QColor, QDesktopServices, QFont, QFontMetricsF, QGuiApplication,
                               QIcon, QImage, QImageReader, QKeySequence, QPainter, QPainterPath, QPixmap,
                               QRadialGradient, QShortcut)
    from PySide6.QtWidgets import (QApplication, QFrame, QGraphicsBlurEffect, QGraphicsPixmapItem,
                                   QGraphicsScene, QGridLayout, QHBoxLayout, QLabel,
                                   QVBoxLayout, QWidget)
    from qfluentwidgets import (BodyLabel, CaptionLabel, ComboBox, ExpandGroupSettingCard, FluentIcon as FIF,
                                FluentTitleBar, IconWidget, IndeterminateProgressRing, IndicatorPosition,
                                InfoBar, InfoBarPosition, MessageBoxBase, PrimaryPushButton, ProgressBar, PushButton,
                                SettingCard, SimpleCardWidget, SmoothScrollArea,
                                StrongBodyLabel, SubtitleLabel, SwitchButton, Theme, TitleLabel,
                                ToolTipFilter, TransparentToolButton, isDarkTheme, setFontFamilies, setTheme,
                                setThemeColor, themeColor)
    from shiboken6 import isValid
    from qframelesswindow import FramelessWindow
except Exception as _e:  # pragma: no cover — absent, DLL manquante, version incompatible…
                         # missing, DLL not found, incompatible version…
    if __name__ == "__main__" and not FROZEN:  # dans l'exe, Qt est toujours embarqué
                                               # inside the exe, Qt is always bundled
        offer_repair(_e)  # ne revient jamais
                          # never returns
    raise


UI_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "SF Pro Text", ".AppleSystemUIFont", "Inter", "Cantarell",
               "Ubuntu", "Noto Sans", "DejaVu Sans"]
TITLE_FAMILIES = ["Cascadia Mono", "Cascadia Code", "Consolas", "DejaVu Sans Mono", "Menlo", "Courier New"]
# Police de l'intitulé de l'OS (« Windows 11 Pro ») : Cascadia Mono, avec repli sur d'autres polices à chasse fixe.
# Font of the OS heading (“Windows 11 Pro”): Cascadia Mono, falling back to other monospaced fonts.
MONO_FAMILIES = ["Cascadia Mono", "Cascadia Code", "Consolas", "JetBrains Mono", "Fira Code",
                 "DejaVu Sans Mono", "Menlo", "Liberation Mono", "Courier New"]
if sys.platform == "darwin":
    # Polices du Mac en tête : chaque famille absente placée avant oblige Qt à parcourir toutes les polices
    # (plus de 400 ms au démarrage), et Segoe UI, Cascadia ou Consolas n'existent pas sous macOS.
    # Mac fonts first: every missing family listed before makes Qt scan all fonts (over 400 ms at startup),
    # and Segoe UI, Cascadia or Consolas don't exist on macOS.
    UI_FAMILIES = [".AppleSystemUIFont", "Helvetica Neue"]
    TITLE_FAMILIES = MONO_FAMILIES = ["Menlo", "Monaco", "Courier New"]


def qfont(families, px, weight=QFont.Weight.Normal):
    f = QFont()
    f.setFamilies(families)
    f.setPixelSize(int(px))
    f.setWeight(weight)
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def wallpaper_path():
    """Chemin du fond d'écran du bureau, ou None s'il est introuvable (couleur unie, etc.).
    Path of the desktop wallpaper, or None if it can't be found (solid color, etc.)."""
    try:
        if os.name == "nt":
            buf = ctypes.create_unicode_buffer(1024)
            if ctypes.windll.user32.SystemParametersInfoW(0x0073, 1024, buf, 0) and os.path.isfile(buf.value):
                return buf.value  # SPI_GETDESKWALLPAPER
            cached = os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Themes\TranscodedWallpaper")
            return cached if os.path.isfile(cached) else None
        if sys.platform == "darwin":
            return mac_wallpaper()
        # GNOME : image du thème en cours (sombre ou clair) d'abord.
        # GNOME: the current theme's image (dark or light) first.
        keys = ("picture-uri-dark", "picture-uri") if system_is_dark() else ("picture-uri", "picture-uri-dark")
        for key in keys:
            out = gsettings("org.gnome.desktop.background", key)
            if out.startswith("file://"):
                path = urllib.parse.unquote(out[7:])
                if os.path.isfile(path):
                    return path
        return kde_wallpaper()
    except Exception:
        pass
    return None


def mac_wallpaper():
    """Fond d'écran de macOS, lu dans ses réglages (sans AppleScript, qui demanderait une autorisation) :
    Store/Index.plist depuis macOS 14, desktoppicture.db avant. None pour un fond dynamique sans fichier.
    macOS wallpaper, read from its settings (without AppleScript, which would ask for a permission):
    Store/Index.plist since macOS 14, desktoppicture.db before. None for a dynamic wallpaper without a file."""
    support = os.path.expanduser("~/Library/Application Support")
    try:
        with open(os.path.join(support, "com.apple.wallpaper", "Store", "Index.plist"), "rb") as f:
            store = plistlib.load(f)
    except (OSError, plistlib.InvalidFileException, ValueError):
        store = None
    if isinstance(store, dict):
        def files(node):   # chaque « Files » : [{"relative": "file:///…"}] / every “Files”: [{"relative": …}]
            if isinstance(node, dict):
                for item in node.get("Files") or []:
                    if isinstance(item, dict) and str(item.get("relative", "")).startswith("file://"):
                        yield urllib.parse.unquote(str(item["relative"])[7:])
                for v in node.values():
                    yield from files(v)
            elif isinstance(node, list):
                for v in node:
                    yield from files(v)
        for key in ("AllSpacesAndDisplays", "Displays", "Spaces", "SystemDefault"):
            path = next((p for p in files(store.get(key)) if os.path.isfile(p)), None)
            if path:
                return path
        return None
    try:
        db = sqlite3.connect(f"file:{os.path.join(support, 'Dock', 'desktoppicture.db')}?mode=ro", uri=True)
        try:
            rows = [str(r[0]) for r in db.execute("SELECT value FROM data ORDER BY rowid DESC")]
        finally:
            db.close()
    except sqlite3.Error:
        return None
    return next((os.path.expanduser(r) for r in rows if os.path.isfile(os.path.expanduser(r))), None)


def kde_wallpaper():
    """Fond d'écran de KDE Plasma, lu dans sa configuration (un fichier image ou un paquet de fonds d'écran).
    KDE Plasma wallpaper, read from its configuration (an image file or a wallpaper package)."""
    cfg = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"),
                       "plasma-org.kde.plasma.desktop-appletsrc")
    try:
        with open(cfg, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return None
    for m in re.finditer(r"^Image=(.+)$", text, re.M):
        path = m.group(1).strip()
        if path.startswith("file://"):
            path = urllib.parse.unquote(path[7:])
        if os.path.isdir(path):   # paquet : contents/images/<largeur>x<hauteur>.png… → la plus grande image
                                  # package: contents/images/<width>x<height>.png… → the largest image
            images = glob.glob(os.path.join(path, "contents", "images", "*.*"))
            path = max(images, key=os.path.getsize, default="")
        if os.path.isfile(path):
            return path
    return None


def wallpaper_layout():
    """Disposition du fond d'écran : (« fill » | « fit » | « stretch » | « center » | « tile » | « span »,
    couleur de fond « #RRGGBB » ou None), pour flouter exactement ce que montre le bureau.
    Wallpaper layout: (“fill” | “fit” | “stretch” | “center” | “tile” | “span”,
    background color “#RRGGBB” or None), so the blur matches what the desktop shows."""
    style, color = "fill", None
    try:
        if os.name == "nt":
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Desktop") as k:
                    ws = str(winreg.QueryValueEx(k, "WallpaperStyle")[0]).strip()
                    try:
                        tile = str(winreg.QueryValueEx(k, "TileWallpaper")[0]).strip()
                    except OSError:
                        tile = "0"
            except OSError:   # valeur absente : Windows remplit l'écran par défaut
                ws, tile = "10", "0"   # value missing: Windows fills the screen by default
            style = {"10": "fill", "6": "fit", "2": "stretch", "22": "span"}.get(
                ws, ("tile" if tile == "1" else "center") if ws == "0" else "fill")
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Colors") as k:
                    rgb = [int(v) for v in str(winreg.QueryValueEx(k, "Background")[0]).split()[:3]]
                color = rgb2hex(*rgb) if len(rgb) == 3 else None
            except (OSError, ValueError):
                pass
        elif sys.platform != "darwin" and shutil.which("gsettings"):
            style = {"zoom": "fill", "scaled": "fit", "stretched": "stretch", "centered": "center",
                     "wallpaper": "tile", "spanned": "span"}.get(
                gsettings("org.gnome.desktop.background", "picture-options"), "fill")
            c = gsettings("org.gnome.desktop.background", "primary-color")
            color = c if re.fullmatch(r"#[0-9a-fA-F]{6}", c) else None
    except Exception as e:
        write_log(f"Disposition du fond d'écran illisible : {e!r}")
    return style, color


class AcrylicMaterial:
    """Matériau acrylique façon WinUI, dessiné par FastVer lui-même.

    Recette : le fond d'écran (ou, à défaut, une capture du bureau prise avant l'ouverture)
    est flouté, en partie désaturé, recouvert d'une teinte claire ou sombre puis d'un grain fin.
    La fenêtre reste une fenêtre normale et opaque : aucun effet système n'est utilisé,
    donc pas de fenêtre transparente, noire ou qui rame quand on la déplace.

    WinUI-style acrylic material, drawn by FastVer itself.

    Recipe: the wallpaper (or, failing that, a desktop capture taken before opening)
    is blurred, partly desaturated, covered with a light or dark tint, then a fine grain.
    The window stays a normal, opaque window: no system effect is used,
    so no transparent or black window, and no lag when moving it.
    """

    LIGHT = ("#FCFCFC", 0.60)   # teinte et opacité en mode clair
              # tint and opacity in light mode
    DARK = ("#202020", 0.70)    # teinte et opacité en mode sombre
             # tint and opacity in dark mode
    SATURATION = 0.55           # part de la saturation d'origine conservée
                                # share of the original saturation kept
    BLUR_RADIUS = 28            # rayon du flou, en pixels de l'image réduite au quart
                                # blur radius, in pixels of the quarter-size image
    GRAIN = 7                   # opacité du grain (0-255)
                                # grain opacity (0-255)

    SCALE = 4                   # tout le matériau est calculé au quart de la résolution de l'écran (il est flou),
                                # puis agrandi une seule fois ; seul le grain est posé à pleine résolution
                                # the whole material is computed at a quarter of the screen resolution (it is
                                # blurred), then enlarged once; only the grain is laid at full resolution

    def __init__(self, wallpaper=None):
        self.cache, self.captures = {}, {}
        # Une image donnée avec --wallpaper remplit l'écran ; sinon, on reprend la disposition du bureau.
        # An image given with --wallpaper fills the screen; otherwise, use the desktop's layout.
        self.layout = ("fill", None) if wallpaper else wallpaper_layout()
        path = wallpaper or wallpaper_path()
        img = self._load_reduced(path) if path else QImage()
        self.wallpaper = None if img.isNull() else img   # au quart de sa taille / at a quarter of its size
        # Sous macOS, une capture du bureau demanderait l'autorisation d'enregistrer l'écran : fond uni à la place.
        # On macOS, a desktop capture would ask for screen recording permission: solid background instead.
        if self.wallpaper is None and sys.platform != "darwin":
            for scr in QGuiApplication.screens():  # avant l'affichage : FastVer n'est pas encore visible
                                                   # before showing: FastVer isn't visible yet
                shot = scr.grabWindow(0).toImage()
                if not shot.isNull():
                    self.captures[scr.name()] = shot
        self.source = path if self.wallpaper is not None else "capture"
        self.grain = self._grain_tile()

    def ok(self):
        return self.wallpaper is not None or bool(self.captures)

    @classmethod
    def _load_reduced(cls, path):
        """Le fond d'écran décodé directement au quart de sa taille : un JPEG est alors lu 4 à 8 fois plus vite,
        et les dispositions « centrer » et « mosaïque » restent exactes à cette échelle.
        The wallpaper decoded straight at a quarter of its size: a JPEG is then read 4 to 8 times faster,
        and the “center” and “tile” layouts stay exact at that scale."""
        reader = QImageReader(path)
        size = reader.size()
        if size.isValid() and size.width() >= cls.SCALE and size.height() >= cls.SCALE:
            reader.setScaledSize(QSize(max(1, round(size.width() / cls.SCALE)),
                                       max(1, round(size.height() / cls.SCALE))))
        img = reader.read()
        if img.isNull() and size.isValid():   # décodage réduit refusé par ce format : lecture complète
            img = QImage(path)                # reduced decoding refused by this format: full read
            if not img.isNull():
                img = img.scaled(max(1, img.width() // cls.SCALE), max(1, img.height() // cls.SCALE),
                                 Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        return img

    def _grain_tile(self, n=96):
        # Pixels gris aléatoires (toujours les mêmes), construits d'un bloc plutôt que pixel par pixel.
        # Random grey pixels (always the same ones), built in one go rather than pixel by pixel.
        noise = random.Random(64).randbytes(n * n)
        buf = bytearray(n * n * 4)                          # BGRA
        buf[0::4] = buf[1::4] = buf[2::4] = noise
        buf[3::4] = bytes((self.GRAIN,)) * (n * n)
        tile = QImage(bytes(buf), n, n, n * 4, QImage.Format.Format_ARGB32).copy()  # copie : buf est temporaire
                                                                                   # copy: buf is temporary
        return QPixmap.fromImage(tile)

    def _blur(self, small):
        """Flou de l'image (déjà au quart de la taille de l'écran). / Blur of the image (already quarter-size)."""
        w, h = small.width(), small.height()
        r = self.BLUR_RADIUS
        m = r * 2
        canvas = QImage(w + 2 * m, h + 2 * m, QImage.Format.Format_ARGB32_Premultiplied)
        p = QPainter(canvas)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.drawImage(QRectF(0, 0, canvas.width(), canvas.height()), small)  # bords prolongés : pas de halo sombre
                                                                           # extended edges: no dark halo
        p.drawImage(m, m, small)
        p.end()
        scene = QGraphicsScene()
        item = QGraphicsPixmapItem(QPixmap.fromImage(canvas))
        effect = QGraphicsBlurEffect()
        effect.setBlurRadius(r)
        effect.setBlurHints(QGraphicsBlurEffect.BlurHint.QualityHint)
        item.setGraphicsEffect(effect)
        scene.addItem(item)
        out = QImage(canvas.size(), QImage.Format.Format_ARGB32_Premultiplied)
        out.fill(Qt.GlobalColor.transparent)
        p = QPainter(out)
        scene.render(p, QRectF(out.rect()), QRectF(0, 0, canvas.width(), canvas.height()))
        p.end()
        return out.copy(m, m, w, h)

    @staticmethod
    def _place(src, W, H, style, color):
        """L'image telle que le bureau la dispose sur un écran de W × H pixels physiques.
        The image as the desktop lays it out on a W × H physical-pixel screen."""
        out = QImage(W, H, QImage.Format.Format_RGB32)
        out.fill(QColor(color or "#000000"))
        smooth = Qt.TransformationMode.SmoothTransformation
        p = QPainter(out)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        if style == "tile":
            p.fillRect(out.rect(), QBrush(QPixmap.fromImage(src)))
        elif style == "center":
            p.drawImage((W - src.width()) // 2, (H - src.height()) // 2, src)
        elif style == "stretch":
            p.drawImage(0, 0, src.scaled(W, H, Qt.AspectRatioMode.IgnoreAspectRatio, smooth))
        elif style == "fit":
            img = src.scaled(W, H, Qt.AspectRatioMode.KeepAspectRatio, smooth)
            p.drawImage((W - img.width()) // 2, (H - img.height()) // 2, img)
        else:  # fill
            img = src.scaled(W, H, Qt.AspectRatioMode.KeepAspectRatioByExpanding, smooth)
            p.drawImage(0, 0, img, (img.width() - W) // 2, (img.height() - H) // 2, W, H)
        p.end()
        return out

    def _desktop_image(self, screen, w, h):
        """Fond d'écran disposé comme sur le bureau, au quart de la taille de l'écran (w × h).
        Wallpaper laid out as on the desktop, at a quarter of the screen size (w × h)."""
        style, color = self.layout
        if style != "span":
            return self._place(self.wallpaper, w, h, style, color)
        # « Étendre » : une seule image couvre tous les écrans ; on en découpe la part de cet écran.
        # “Span”: a single image covers every screen; cut out this screen's share.
        f = screen.devicePixelRatio() / self.SCALE
        virt = screen.virtualGeometry()
        full = self._place(self.wallpaper, max(1, round(virt.width() * f)), max(1, round(virt.height() * f)),
                           "fill", color)
        geo = screen.geometry()
        return full.copy(round((geo.x() - virt.x()) * f), round((geo.y() - virt.y()) * f), w, h)

    def pixmap(self, screen, dark):
        """Matériau pour tout l'écran `screen` (mis en cache par écran et par thème).
        Material for the whole `screen` (cached per screen and per theme)."""
        geo, dpr = screen.geometry(), screen.devicePixelRatio()
        key = (screen.name(), geo.width(), geo.height(), dpr, dark)
        if key in self.cache:
            return self.cache[key]
        W, H = max(1, round(geo.width() * dpr)), max(1, round(geo.height() * dpr))
        w, h = max(1, W // self.SCALE), max(1, H // self.SCALE)
        if self.wallpaper is None:
            src = self.captures.get(screen.name()) or next(iter(self.captures.values()))
            img = self._place(src, w, h, "fill", None)
        else:
            img = self._desktop_image(screen, w, h)
        blurred = self._blur(img)

        # Désaturation et teinte au quart de la taille (le résultat est le même : tout est flou), puis un seul
        # agrandissement ; le grain fin est ajouté à pleine résolution.
        # Desaturation and tint at a quarter of the size (same result: everything is blurred), then a single
        # enlargement; the fine grain is added at full resolution.
        small = QImage(w, h, QImage.Format.Format_RGB32)
        p = QPainter(small)
        p.drawImage(0, 0, blurred)
        p.setOpacity(1.0 - self.SATURATION)
        p.drawImage(0, 0, blurred.convertToFormat(QImage.Format.Format_Grayscale8))
        p.setOpacity(1.0)
        color, alpha = self.DARK if dark else self.LIGHT
        tint = QColor(color)
        tint.setAlphaF(alpha)
        p.fillRect(small.rect(), tint)
        p.end()
        out = small.scaled(W, H, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)
        p = QPainter(out)
        p.fillRect(out.rect(), QBrush(self.grain))
        p.end()
        pm = QPixmap.fromImage(out)
        self.cache[key] = pm
        return pm


class Relay(QObject):
    """Passe une fonction au fil de l'interface depuis n'importe quel fil : la fin d'une tâche est traitée dès
    qu'elle arrive, au lieu d'être guettée toutes les 60 à 100 ms.
    Hands a function over to the UI thread from any thread: a finished job is handled as soon as it arrives,
    instead of being polled for every 60 to 100 ms."""
    call = Signal(object)

    def __init__(self, parent):
        super().__init__(parent)
        self.call.connect(self._run, Qt.ConnectionType.QueuedConnection)  # toujours différé, même depuis l'interface
                                                                          # always deferred, even from the UI thread

    @Slot(object)
    def _run(self, fn):
        fn()

    def post(self, fn):
        try:
            self.call.emit(fn)
        except RuntimeError:   # fenêtre déjà détruite / window already destroyed
            pass


class ResizeWatcher(QObject):
    """Appelle `fn` quand le widget observé change de taille (sans filtrer tous les évènements de la fenêtre).
    Calls `fn` when the watched widget is resized (without filtering every event of the window)."""

    def __init__(self, widget, fn):
        super().__init__(widget)
        self.fn = fn
        widget.installEventFilter(self)

    def eventFilter(self, obj, e):
        if e.type() == QEvent.Type.Resize:
            self.fn()
        return False


class SpecsCard(ExpandGroupSettingCard):
    """Expander des spécifications, dont les lignes sont ajoutées d'un bloc : la carte d'origine remesure toutes
    ses lignes à chaque ajout (une vingtaine de lignes → plus de 300 mesures au lieu d'une vingtaine).
    Specifications expander whose rows are added in one go: the original card re-measures all its rows on every
    add (a score of rows → over 300 measurements instead of a score)."""

    def add_rows(self, widgets):
        self._adjustViewSize = lambda: None   # une seule mesure, à la fin / a single measurement, at the end
        try:
            for w in widgets:
                self.addGroupWidget(w)
        finally:
            del self._adjustViewSize
        self._adjustViewSize()


def text_color(alpha=1.0):
    c = QColor(255, 255, 255) if isDarkTheme() else QColor(0, 0, 0)
    c.setAlphaF(alpha * (1.0 if isDarkTheme() else 0.9))
    return c


class WhatsNewDialog(MessageBoxBase):
    """Fenêtre « Nouveautés de la v… » (boîte Fluent posée sur la fenêtre, fond assombri).
    “What's new in v…” window (Fluent box laid over the window, dimmed background)."""

    def __init__(self, parent):
        super().__init__(parent)
        items = CHANGELOG.get(APP_VERSION, {}).get(LANG) or [tr("whats_new_none")]
        head = QHBoxLayout()
        head.setSpacing(12)
        icon = IconWidget(FIF.MEGAPHONE, self.widget)
        icon.setFixedSize(24, 24)
        head.addWidget(icon, 0, Qt.AlignmentFlag.AlignVCenter)
        titles = QVBoxLayout()
        titles.setSpacing(0)
        titles.addWidget(SubtitleLabel(tr("whats_new_title", version=APP_VERSION), self.widget))
        build = CaptionLabel(tr("whats_new_build", build=BUILD), self.widget)
        build.setTextColor(QColor(0, 0, 0, 140), QColor(255, 255, 255, 140))
        titles.addWidget(build)
        head.addLayout(titles, 1)
        self.viewLayout.addLayout(head)
        self.viewLayout.addSpacing(8)
        for text in items:
            row = QHBoxLayout()
            row.setSpacing(10)
            dot = BodyLabel("•", self.widget)
            dot.setTextColor(themeColor(), themeColor())
            row.addWidget(dot, 0, Qt.AlignmentFlag.AlignTop)
            lbl = BodyLabel(text, self.widget)
            lbl.setWordWrap(True)
            row.addWidget(lbl, 1)
            self.viewLayout.addLayout(row)
        self.viewLayout.setSpacing(8)
        self.yesButton.setText(tr("close"))
        self.cancelButton.hide()
        self.buttonLayout.insertStretch(0, 1)   # bouton « Fermer » à droite / “Close” button on the right
        self.buttonLayout.setStretchFactor(self.yesButton, 0)
        self.yesButton.setMinimumWidth(140)
        self.widget.setFixedWidth(min(460, max(320, parent.width() - 64)))


class LogoWidget(QWidget):
    """Logo ASCII coloré de Fastfetch, posé sur un halo teinté par l'accent.
    Fastfetch's colored ASCII logo, on a halo tinted with the accent color."""

    BOX_W, BOX_H = 180, 160

    def __init__(self, lines, parent=None, pad=18):
        super().__init__(parent)
        self.rows = len(lines)
        self.cols = max((sum(len(s[0]) for s in ln) for ln in lines), default=0)
        size = min(self.BOX_H / max(1, self.rows * 1.2), self.BOX_W / max(1, self.cols * 0.6), 15)
        self.font_ = QFont()
        self.font_.setFamilies(MONO_FAMILIES)
        self.font_.setStyleHint(QFont.StyleHint.Monospace)
        self.font_.setPixelSize(max(5, int(size)))
        self.bold_ = QFont(self.font_)
        self.bold_.setBold(True)
        fm = QFontMetricsF(self.font_)
        self.cw, self.lh, self.ascent = fm.horizontalAdvance("M"), fm.height(), fm.ascent()
        self.logo_w, self.logo_h = self.cols * self.cw, self.rows * self.lh
        self.setFixedSize(int(self.logo_w + pad * 2), int(self.logo_h + pad * 2))
        self.pad = pad
        self.phase, self.fade = 0.0, 0.0
        # Découpage du logo calculé une seule fois : (colonne, longueur, bloc « █▀▄ » ou texte, couleur, gras).
        # Logo split computed only once: (column, length, “█▀▄” block or text, color, bold).
        self.pieces = []
        for li, ln in enumerate(lines):
            col = 0
            for txt, fg, bold in ln:
                for piece in re.findall(r"█+|▀+|▄+|[^█▀▄]+", txt):
                    if piece[0] in "█▀▄" or piece.strip():
                        self.pieces.append((li, col, piece, fg, bold))
                    col += len(piece)
        self._colors = {}   # (couleur Fastfetch, sombre) → couleur affichée / (Fastfetch color, dark) → shown color
        self.timer = QTimer(self, interval=16, timeout=self._tick)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(tr("click_me"))
        self.installEventFilter(ToolTipFilter(self, 400))

    # Petit easter egg : une vague arc-en-ciel traverse le logo.
    # Little easter egg: a rainbow wave sweeps across the logo.
    def mousePressEvent(self, e):
        if not self.timer.isActive():
            self.frame = 0
            self.timer.start()

    def _tick(self):
        self.frame += 1
        total = 75
        self.phase = self.frame / total * 1.5
        self.fade = min(1.0, self.frame / 12, (total - self.frame) / 12)
        if self.frame >= total:
            self.timer.stop()
            self.fade = 0.0
        self.update()

    @staticmethod
    def _base_color(fg, dark):
        """Couleur lisible sur le thème : un blanc sur fond clair est assombri, un noir sur fond sombre éclairci.
        Color readable on the theme: white on a light background is darkened, black on a dark one lightened."""
        if not fg:
            return "#FFFFFF" if dark else "#1A1A1A"
        lum = luminance(fg)
        if not dark and lum > 0.75:
            return mix(fg, "#1A1A1A", 0.6)
        if dark and lum < 0.12:
            return mix(fg, "#FFFFFF", 0.55)
        return fg

    def color_for(self, fg, xpos, dark):
        key = (fg, dark)
        cached = self._colors.get(key)
        if cached is None:   # (couleur, QColor prête, teinte) calculées une fois / computed once
            base = self._base_color(fg, dark)
            cached = self._colors[key] = (base, QColor(base), to_hls(base)[0])
        base, qcolor, hue = cached
        if self.fade <= 0:
            return qcolor
        wave = from_hls(hue + self.phase + xpos * 0.6, 0.66 if dark else 0.45, 0.85)
        return QColor(mix(base, wave, self.fade))

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        # Halo
        c = QPointF(self.width() / 2, self.height() / 2)
        g = QRadialGradient(c, max(self.width(), self.height()) / 2)
        acc = QColor(themeColor())
        acc.setAlphaF(0.20 if isDarkTheme() else 0.13)
        g.setColorAt(0.0, acc)
        acc.setAlphaF(0.0)
        g.setColorAt(1.0, acc)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(g)
        p.drawEllipse(self.rect())
        # Logo
        dark, cols, half = isDarkTheme(), max(1, self.cols), self.lh / 2
        for li, col, piece, fg, bold in self.pieces:
            x, y = self.pad + col * self.cw, self.pad + li * self.lh
            color = self.color_for(fg, col / cols, dark)
            block = piece[0]
            if block in "█▀▄":
                y1, h = (y, self.lh) if block == "█" else (y, half) if block == "▀" else (y + half, half)
                p.fillRect(QRectF(x, y1, len(piece) * self.cw + 0.5, h + 0.5), color)
            else:
                p.setFont(self.bold_ if bold else self.font_)
                p.setPen(color)
                p.drawText(QPointF(x, y + self.ascent), piece)


def argb(c):
    """Couleur Qt au format « #AARRGGBB » des feuilles de style.
    Qt color in the style sheets' “#AARRGGBB” format."""
    return c.name(QColor.NameFormat.HexArgb)


class Tag(QLabel):
    """Pastille d'information discrète (architecture, nom de code, version…).
    Discreet information pill (architecture, codename, version…)."""

    def __init__(self, text, parent=None, accent=False):
        super().__init__(text, parent)
        self.accent = accent
        self.setFont(qfont(UI_FAMILIES, 12))
        self.setContentsMargins(9, 2, 9, 3)
        self.restyle()

    def restyle(self):
        if self.accent:
            c = QColor(themeColor())
            bg = QColor(c)
            bg.setAlphaF(0.16 if isDarkTheme() else 0.10)
            fg = c.lighter(150) if isDarkTheme() else c
            border = QColor(c)
            border.setAlphaF(0.35)
        else:
            bg = text_color(0.06)
            fg = text_color(0.72)
            border = text_color(0.08)
        self.setStyleSheet(f"QLabel{{background:{argb(bg)};color:{argb(fg)};border:1px solid {argb(border)};"
                           f"border-radius:11px;}}")


class SpecRow(QWidget):
    """Ligne de la liste des spécifications : clic = copie, survol = surlignage.
    Row of the specifications list: click = copy, hover = highlight."""

    def __init__(self, key, value, pct, gauge_kind, on_copy, parent=None):
        super().__init__(parent)
        self.key, self.value, self.on_copy, self.hover = key, value, on_copy, False
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        grid = QGridLayout(self)
        grid.setContentsMargins(56, 11, 52, 11)
        grid.setHorizontalSpacing(16)
        grid.setVerticalSpacing(6)
        grid.setColumnMinimumWidth(0, 160)
        grid.setColumnStretch(1, 1)
        k = CaptionLabel(key, self)
        k.setWordWrap(True)
        k.setTextColor(QColor(0, 0, 0, 155), QColor(255, 255, 255, 170))
        k.setFont(qfont(UI_FAMILIES, 14))
        k.setFixedWidth(160)
        v = BodyLabel(value, self)
        v.setWordWrap(True)
        v.setTextInteractionFlags(Qt.TextInteractionFlag.NoTextInteraction)
        grid.addWidget(k, 0, 0, Qt.AlignmentFlag.AlignTop)
        grid.addWidget(v, 0, 1, Qt.AlignmentFlag.AlignTop)
        if pct is not None:
            bar = ProgressBar(self, useAni=False)
            bar.setFixedWidth(220)
            bar.setValue(int(round(pct)))
            if gauge_kind == "battery":
                level = "error" if pct < 15 else ("pause" if pct < 30 else None)
            else:
                level = "error" if pct >= 90 else ("pause" if pct >= 75 else None)
            if level:
                getattr(bar, level)()
            grid.addWidget(bar, 1, 1, Qt.AlignmentFlag.AlignLeft)
        self.copy_icon = IconWidget(FIF.COPY, self)
        self.copy_icon.setFixedSize(14, 14)
        self.copy_icon.hide()

    def resizeEvent(self, e):
        self.copy_icon.move(self.width() - 34, (min(self.height(), 44) - 14) // 2)

    def enterEvent(self, e):
        self.hover = True
        self.copy_icon.show()
        self.update()

    def leaveEvent(self, e):
        self.hover = False
        self.copy_icon.hide()
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.on_copy(self.value, tr("copied_row", key=self.key))

    def paintEvent(self, e):
        if self.hover:
            p = QPainter(self)
            p.fillRect(self.rect(), text_color(0.035))


class Footer(QFrame):
    """Barre de commandes du bas, comme le pied d'un ContentDialog WinUI.
    Bottom command bar, like the footer of a WinUI ContentDialog."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(80)
        self.hbox = QHBoxLayout(self)
        self.hbox.setContentsMargins(24, 0, 24, 0)
        self.hbox.setSpacing(8)

    def paintEvent(self, e):
        p = QPainter(self)
        translucent = self.window().backdrop != "solid"
        if isDarkTheme():
            bg, line = QColor(32, 32, 32, 150 if translucent else 200), QColor(255, 255, 255, 18)
        else:
            bg, line = QColor(243, 243, 243, 130 if translucent else 200), QColor(0, 0, 0, 15)
        p.fillRect(self.rect(), bg)
        p.fillRect(0, 0, self.width(), 1, line)


def restart_app():
    """Relance FastVer (pour charger une nouvelle version), puis ferme celle-ci.
    Restarts FastVer (to load a new version), then closes this one."""
    cmd = ([APP_PATH] if FROZEN else [sys.executable, APP_PATH]) + sys.argv[1:]   # exe, AppImage ou script
                                                                                  # exe, AppImage or script
    env = dict(os.environ)
    # Sans cette variable, l'exe relancé réutiliserait le dossier temporaire de celui-ci (l'ancienne
    # version), supprimé dès sa fermeture : la nouvelle version planterait au démarrage.
    # Without this variable, the restarted exe would reuse this one's temporary folder (the old
    # version), deleted as soon as it closes: the new version would crash at startup.
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    env[WAIT_ENV] = str(os.getpid())  # la nouvelle instance attend la fin de celle-ci (instance unique)
                                      # the new instance waits for this one to end (single instance)
    subprocess.Popen(cmd, close_fds=True, env=env)
    QApplication.quit()


class FastVerWindow(FramelessWindow):
    WIDTH = 620
    # Qt (via FramelessWindow) envoie des évènements pendant super().__init__() : ces valeurs
    # doivent donc exister avant que notre propre __init__ ne s'exécute.
    # Qt (via FramelessWindow) sends events during super().__init__(): these values
    # must therefore exist before our own __init__ runs.
    backdrop, material = "solid", None
    card = content = footer = None
    page = "main"
    engine = "fastfetch"
    _fit_pending = False
    _engine_changed = False

    def __init__(self, args, prefetch=None):
        super().__init__()
        self.args = args
        self.data, self.error, self.expanded = None, None, args.expand
        self._relay = Relay(self)
        # Lecture de Fastfetch lancée avant Qt (early_start) : (chemin, tâche), reprise par le premier refresh().
        # Fastfetch read started before Qt (early_start): (path, job), picked up by the first refresh().
        self._prefetch = prefetch
        self._future, self._centered, self._auto_started = None, False, False
        self.ff_exe = None   # chemin de Fastfetch, relu à chaque actualisation / Fastfetch path, re-read on refresh
        self.upd = {"fastfetch": {"state": "idle"}, "app": {"state": "idle"}}
        self.ui = {}
        self.backdrop, self.material = args.backdrop or "acrylic", None
        if self.backdrop == "acrylic":
            try:  # à créer AVANT l'affichage (capture du bureau en secours)
                  # must be created BEFORE showing (desktop capture as a fallback)
                self.material = AcrylicMaterial(args.wallpaper)
                if not self.material.ok():
                    raise RuntimeError("ni fond d'écran ni capture disponible")
                write_log(f"Acrylique : source = {self.material.source}")
            except Exception as e:
                write_log(f"Acrylique indisponible, fond uni : {e!r}")
                self.backdrop, self.material = "solid", None

        if args.theme == "dark":
            self.theme = Theme.DARK
        elif args.theme == "light":
            self.theme = Theme.LIGHT
        else:
            self.theme = Theme.DARK if system_is_dark() else Theme.LIGHT
        setTheme(self.theme)

        self.setTitleBar(FluentTitleBar(self))
        self.titleBar.maxBtn.hide()
        self.titleBar.minBtn.hide()
        self.titleBar.setDoubleClickEnabled(False)
        self.titleBar.raise_()
        self.setResizeEnabled(False)
        self.setFixedWidth(self.WIDTH)
        self.setWindowTitle(tr("about_fastfetch"))

        self.vbox = QVBoxLayout(self)
        self.vbox.setContentsMargins(0, self.titleBar.height(), 0, 0)
        self.vbox.setSpacing(0)

        for keys, fn in (("Escape", self.on_escape), ("Return", self.on_escape), ("Enter", self.on_escape),
                         ("F5", self.refresh), ("Ctrl+Shift+C", self.copy_all),
                         ("D", self.toggle_specs), ("T", self.toggle_theme)):
            QShortcut(QKeySequence(keys), self, activated=fn)

        self.apply_theme()
        self.refresh()

    # ── Thème, accent, fond ───────────────────────────────────────────────
    # ── Theme, accent, background ─────────────────────────────────────────
    def apply_theme(self):
        choice = (self.args.accent or "logo").lower()
        base = None
        if choice == "system":
            base = system_accent()
        elif re.fullmatch(r"#[0-9a-f]{6}", choice):
            base = choice
        else:
            base = logo_accent(self.data) or system_accent()
        setThemeColor(QColor(tame_accent(base) if base else "#005FB8"))

        close = self.titleBar.closeBtn
        close.setNormalColor(QColor(255, 255, 255) if isDarkTheme() else QColor(0, 0, 0))
        close.setHoverColor(QColor(255, 255, 255))
        close.setPressedColor(QColor(255, 255, 255))
        self._set_icon()
        self.update()

    def _set_icon(self):
        pm = QPixmap(64, 64)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c = QColor(themeColor())
        shades = [c, c.lighter(125), c.darker(115), c.lighter(110)]
        for i, (x, y) in enumerate([(4, 4), (34, 4), (4, 34), (34, 34)]):
            path = QPainterPath()
            path.addRoundedRect(QRectF(x, y, 26, 26), 3, 3)
            p.fillPath(path, shades[i])
        p.end()
        self.setWindowIcon(QIcon(pm))

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(32, 32, 32) if isDarkTheme() else QColor(243, 243, 243))
        if not self.material:
            return
        # Chaque écran que la fenêtre recouvre fournit sa part du matériau : rien ne déborde si la fenêtre
        # est à cheval sur deux écrans ou poussée en partie hors de l'écran.
        # Every screen the window overlaps supplies its share of the material: nothing spills over when the
        # window straddles two screens or is pushed partly off-screen.
        win = QRect(self.mapToGlobal(QPoint(0, 0)), self.size())
        for scr in QGuiApplication.screens():
            geo = scr.geometry()
            part = win.intersected(geo)
            if part.isEmpty():
                continue
            pm = self.material.pixmap(scr, isDarkTheme())
            dpr = scr.devicePixelRatio()
            src = QRectF((part.x() - geo.x()) * dpr, (part.y() - geo.y()) * dpr,
                         part.width() * dpr, part.height() * dpr)
            p.drawPixmap(QRectF(part.translated(-win.topLeft())), pm, src)

    def moveEvent(self, e):
        super().moveEvent(e)
        if self.material:
            self.update()  # le matériau suit la position de la fenêtre sur le fond d'écran
                           # the material follows the window's position on the wallpaper

    def toggle_theme(self):
        self.theme = Theme.LIGHT if isDarkTheme() else Theme.DARK
        setTheme(self.theme)
        self.apply_theme()
        if self.data or self.error or self.page == "settings":
            self.render()

    # ── Cycle de vie ──────────────────────────────────────────────────────
    # ── Lifecycle ─────────────────────────────────────────────────────────
    def on_escape(self):
        if self.page == "settings":
            self.close_settings()
        else:
            self.close()

    def clear(self):
        while self.vbox.count():
            item = self.vbox.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.card, self.ui = None, {}

    def refresh(self):
        if self._future and not self._future.done():
            return
        self.page = "main"
        self.show_loading()
        self.ff_exe = find_fastfetch(self.args.fastfetch)   # pour les mises à jour / for updates
        self.engine, custom = chosen_tool(self.args)
        exe = self.ff_exe if self.engine == "fastfetch" and not custom else find_tool(self.engine, custom)
        early, self._prefetch = self._prefetch, None
        if self.args.demo:
            job = Job(demo_data)
        elif not exe:
            self.data, self.error = None, ("nf_missing" if self.engine == "neofetch" else "ff_missing", "")
            QTimer.singleShot(350, self._loaded)
            return
        else:
            job = early[1] if early and early[0] == exe else Job(load_tool, self.engine, exe)
        self._future = job
        job.add_done_callback(lambda j: self._relay.post(lambda: self._on_data(j)))

    def _on_data(self, job):
        if job is not self._future or not isValid(self):
            return
        try:
            self.data, self.error = job.result(), None
        except Exception as e:
            self.data, self.error = None, ("tool_failed", str(e).strip() or e.__class__.__name__)
        self._loaded()

    def _loaded(self):
        self.apply_theme()  # l'accent dépend du logo
                            # the accent depends on the logo
        self.render()
        if not self._auto_started:
            self._auto_started = True
            QTimer.singleShot(1200, self.start_auto_updates)
            if not self.args.selftest:
                QTimer.singleShot(500, self.maybe_show_whats_new)

    def render(self):
        self.clear()
        if self.page == "settings":
            self.build_settings()
        elif self.error and not self.data:
            self.show_error(*self.error)
        elif self.data:
            self.build()
        force_plain_text(self)   # valeurs et messages affichés tels quels, jamais comme du HTML
                                 # values and messages shown as-is, never as HTML
        QTimer.singleShot(0, self.fit_height)

    # ── Taille et position ────────────────────────────────────────────────
    # ── Size and position ─────────────────────────────────────────────────
    def fit_height(self):
        if not self.content:
            return
        self._fit_pending = False
        try:
            hint = self.content.sizeHint().height()
            lay = self.content.layout()
            if lay is not None and lay.hasHeightForWidth():
                width = self.content.width() if self.content.width() > 100 else self.WIDTH
                hint = max(hint, lay.totalHeightForWidth(width))
        except RuntimeError:
            return
        screen = self.screen().availableGeometry()
        want = self.titleBar.height() + hint + (self.footer.height() if self.footer else 0)
        h = min(want, screen.height() - 24)
        if h != self.height():
            self.setFixedHeight(h)
        if not self._centered:
            self.move(screen.x() + (screen.width() - self.width()) // 2,
                      screen.y() + max(0, (screen.height() - h) // 3))
            self._centered = True
        elif self.y() + h > screen.bottom():
            self.move(self.x(), max(screen.y(), screen.bottom() - h))

    def _card_resized(self):
        if not self._fit_pending:
            self._fit_pending = True
            QTimer.singleShot(0, self.fit_height)

    # ── Briques de mise en page ───────────────────────────────────────────
    # ── Layout building blocks ────────────────────────────────────────────
    def _scroll_page(self):
        scroll = SmoothScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea{background:transparent;border:none}")
        content = QWidget()
        content.setObjectName("content")
        content.setStyleSheet("#content{background:transparent}")
        scroll.setWidget(content)
        scroll.viewport().setStyleSheet("background:transparent")
        lay = QVBoxLayout(content)
        lay.setContentsMargins(32, 8, 32, 28)
        lay.setSpacing(0)
        self.vbox.addWidget(scroll, 1)
        self.content = content
        return lay

    def _tool(self, icon, tip, fn, parent):
        b = TransparentToolButton(icon, parent)
        b.setToolTip(tip)
        b.installEventFilter(ToolTipFilter(b, 300))
        b.clicked.connect(fn)
        return b

    def _footer(self, status, buttons, tools=False):
        self.footer = Footer(self)
        hb = self.footer.hbox
        self.status = CaptionLabel(status, self.footer)
        self.status.setTextColor(QColor(0, 0, 0, 140), QColor(255, 255, 255, 140))
        hb.addWidget(self.status, 1)
        if tools:  # roue dentée juste à gauche du bouton de thème
                   # gear button just left of the theme button
            self.settings_btn = self._tool(FIF.SETTING, tr("settings_tip"), self.open_settings, self.footer)
            hb.addWidget(self.settings_btn)
            hb.addWidget(self._tool(FIF.CONSTRACT, tr("theme_tip"), self.toggle_theme, self.footer))
        for text, icon, fn, primary in buttons:
            b = (PrimaryPushButton if primary else PushButton)(text, self.footer)
            if icon:
                b.setIcon(icon)
            if primary:
                b.setMinimumWidth(120)
            b.clicked.connect(fn)
            hb.addWidget(b)
        self.vbox.addWidget(self.footer)

    @staticmethod
    def _icon(icon, size, parent):
        w = IconWidget(icon, parent)
        w.setFixedSize(size, size)
        return w

    def body(self, text, parent, secondary=False, size=14):
        lbl = BodyLabel(text, parent)
        lbl.setWordWrap(True)
        lbl.setFont(qfont(UI_FAMILIES, size))
        if secondary:
            lbl.setTextColor(QColor(0, 0, 0, 150), QColor(255, 255, 255, 160))
        return lbl

    # ── Écrans de chargement et d'erreur ──────────────────────────────────
    # ── Loading and error screens ─────────────────────────────────────────
    def show_loading(self):
        self.clear()
        self.footer = None
        page = QWidget(self)
        lay = QVBoxLayout(page)
        lay.setContentsMargins(32, 64, 32, 96)
        lay.setSpacing(16)
        ring = IndeterminateProgressRing(page)
        ring.setFixedSize(48, 48)
        ring.setStrokeWidth(4)
        lay.addWidget(ring, 0, Qt.AlignmentFlag.AlignHCenter)
        t = SubtitleLabel(tool_name(getattr(self, "engine", "fastfetch")), page)
        lay.addWidget(t, 0, Qt.AlignmentFlag.AlignHCenter)
        lay.addWidget(self.body(tr("loading"), page, True), 0, Qt.AlignmentFlag.AlignHCenter)
        self.vbox.addWidget(page)
        self.content = page
        QTimer.singleShot(0, self.fit_height)

    def show_error(self, kind, detail):
        neo = getattr(self, "engine", "fastfetch") == "neofetch"
        if kind in ("ff_missing", "nf_missing"):
            title, message = tr(f"{kind[:2]}_missing_title"), tr(f"{kind[:2]}_missing_msg")
        else:
            title, message = tr("tool_failed_title", tool=tool_name(self.engine)), detail
        self.setWindowTitle(APP_NAME)
        lay = self._scroll_page()
        lay.setContentsMargins(32, 16, 32, 32)
        row = QHBoxLayout()
        row.setSpacing(16)
        row.addWidget(self._icon(FIF.INFO, 28, self.content), 0, Qt.AlignmentFlag.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(8)
        col.addWidget(SubtitleLabel(title, self.content))
        col.addWidget(self.body(message, self.content, True))
        row.addLayout(col, 1)
        lay.addLayout(row)
        buttons = [(tr("get_neowofetch"), FIF.LINK, lambda: QDesktopServices.openUrl(QUrl(HYFETCH_URL)), False)
                   if neo else
                   (tr("get_fastfetch"), FIF.LINK, lambda: QDesktopServices.openUrl(QUrl(FASTFETCH_URL)), False)]
        # Retour à Fastfetch en un clic s'il est installé (à la place du mode démo : trois boutons au plus).
        # Back to Fastfetch in one click if it's installed (instead of demo mode: three buttons at most).
        if neo and find_fastfetch(self.args.fastfetch):
            buttons.append((tr("use_fastfetch"), FIF.SYNC, lambda: self.set_engine("fastfetch", reload=True), False))
        else:
            buttons.append((tr("demo_mode"), FIF.PLAY, self._go_demo, False))
        buttons.append((tr("close"), None, self.close, True))
        self._footer("", buttons, tools=True)

    def _go_demo(self):
        self.args.demo, self.error = True, None
        self.refresh()

    # ── Fenêtre principale ────────────────────────────────────────────────
    # ── Main window ───────────────────────────────────────────────────────
    def build(self):
        d = self.data
        inf = os_info(d)
        self.setWindowTitle(tr("about", name=inf["pretty"]))
        lay = self._scroll_page()
        c = self.content

        # Bandeau : logo + mot-symbole
        # Banner: logo + wordmark
        # Aligné à gauche comme la maquette WinUI 3 : le bord visible du logo est à 8 px du bord des cartes
        # (halo du widget réduit à 8 px), 32 px entre le logo et le texte, texte centré verticalement sur le logo.
        # Left-aligned like the WinUI 3 mockup: the logo's visible edge sits 8 px from the cards' edge
        # (widget halo reduced to 8 px), 32 px between logo and text, text vertically centered on the logo.
        hero = QHBoxLayout()
        logo = LogoWidget(d.logo, c, pad=8) if d.logo else None
        halo = logo.pad if logo else 0
        hero.setContentsMargins(0, 0, 0, 0)
        hero.setSpacing(max(0, 32 - halo))
        if logo:
            hero.addWidget(logo, 0, Qt.AlignmentFlag.AlignVCenter)
        words = QVBoxLayout()
        words.setSpacing(12)
        words.addStretch(1)
        logo_w = logo.width() if logo else 0
        avail = self.WIDTH - 64 - logo_w - hero.spacing() - 8

        def wordmark_width(px):
            bold = QFontMetricsF(qfont(TITLE_FAMILIES, px, QFont.Weight.DemiBold))
            light = QFontMetricsF(qfont(TITLE_FAMILIES, px, QFont.Weight.Light))
            return bold.horizontalAdvance(inf["first"]) + light.horizontalAdvance(" " + inf["rest"])

        # Plus grande taille (34 → 20 px) qui tient sur une ligne ; sinon le nom passe sur deux lignes. La largeur
        # est presque proportionnelle à la taille : on part de l'estimation au lieu d'essayer chaque taille.
        # Largest size (34 → 20 px) that fits on one line; otherwise the name wraps onto two lines. The width is
        # nearly proportional to the size: start from the estimate instead of trying every size.
        w34 = wordmark_width(34)
        start = 34 if w34 <= avail else min(33, int(34 * avail / max(1.0, w34)) + 1)
        size = next((px for px in range(start, 20, -1) if wordmark_width(px) <= avail), 20)
        split = wordmark_width(size) > avail
        fam = ",".join(f"'{f}'" for f in TITLE_FAMILIES)
        mark = QLabel(c)
        mark.setTextFormat(Qt.TextFormat.RichText)
        mark.setWordWrap(False)
        mark.setContentsMargins(0, 0, 0, 0)
        mark.setText(f"<span style=\"font-family:{fam}; font-size:{size}px; font-weight:600\">"
                     f"{html_escape(inf['first'])}</span>"
                     f"{'<br>' if split else ' '}"
                     f"<span style=\"font-family:{fam}; font-size:{size}px; font-weight:300\">"
                     f"{html_escape(inf['rest'])}</span>")
        mark.setStyleSheet(f"color:{argb(text_color())}; background:transparent")
        words.addWidget(mark)
        tags = QHBoxLayout()
        tags.setSpacing(6)
        for t in inf["tags"]:
            tags.addWidget(Tag(t, c))
        if d.version:
            tags.addWidget(Tag(f"{d.engine} {d.version}", c, accent=True))
        if d.demo:
            tags.addWidget(Tag(tr("demo_tag"), c, accent=True))
        tags.addStretch(1)
        words.addLayout(tags)
        words.addStretch(1)
        hero.addLayout(words, 1)
        lay.addLayout(hero)
        lay.addSpacing(20)

        # Carte « Winver » : version, droits, licence
        # “Winver” card: version, rights, license
        card = SimpleCardWidget(c)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(20, 16, 20, 18)
        cl.setSpacing(2)
        head = QHBoxLayout()
        head.setSpacing(12)
        head.addWidget(self._icon(FIF.INFO, 20, card), 0, Qt.AlignmentFlag.AlignTop)
        tcol = QVBoxLayout()
        tcol.setSpacing(2)
        tcol.addWidget(StrongBodyLabel(inf["full"], card))
        tcol.addWidget(self.body(inf["line2"], card, True))
        tcol.addWidget(self.body(tr("copyright", year=d.when.year, owner=inf["owner"]), card, True))
        head.addLayout(tcol, 1)
        cl.addLayout(head)

        sep = QFrame(card)
        sep.setFixedHeight(1)
        sep.setStyleSheet(f"background:{argb(text_color(0.08))}")
        cl.addSpacing(14)
        cl.addWidget(sep)
        cl.addSpacing(14)

        lic = QHBoxLayout()
        lic.setSpacing(12)
        lic.addWidget(self._icon(FIF.CERTIFICATE, 20, card), 0, Qt.AlignmentFlag.AlignTop)
        lcol = QVBoxLayout()
        lcol.setSpacing(6)
        link = QColor(themeColor())
        if isDarkTheme():
            link = link.lighter(150)
        lt = self.body("", card)
        lt.setTextFormat(Qt.TextFormat.RichText)
        lt.setOpenExternalLinks(True)
        anchor = (f"<a href=\"{license_url(d)}\" style=\"color:{link.name()}; text-decoration:none\">"
                  f"{html_escape(tr('license_link', tool=d.engine))}</a>")
        lt.setText(html_escape(tr("license", link="\x00")).replace("\x00", anchor))
        lcol.addWidget(lt)
        who = QHBoxLayout()
        who.setSpacing(10)
        who.setContentsMargins(0, 4, 0, 0)
        who.addWidget(self._icon(FIF.PEOPLE, 16, card), 0, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        wcol = QVBoxLayout()
        wcol.setSpacing(0)
        wcol.addWidget(StrongBodyLabel(inf["owner"], card))
        wcol.addWidget(self.body(inf["host"], card, True, 13))
        who.addLayout(wcol, 1)
        lcol.addLayout(who)
        lic.addLayout(lcol, 1)
        cl.addLayout(lic)
        lay.addWidget(card)
        lay.addSpacing(8)

        # Expander « Spécifications de l'appareil »
        # “Device specifications” expander
        rows = self.rows = spec_rows(d, inf)
        card = self.card = SpecsCard(FIF.DEVELOPER_TOOLS, tr("specs_title"), tr("specs_sub", n=len(rows)), c)
        copy_btn = PushButton(tr("copy"), card)
        copy_btn.setIcon(FIF.COPY)
        copy_btn.clicked.connect(self.copy_all)
        card.addWidget(copy_btn)
        card.add_rows([SpecRow(key, value, pct, "battery" if orig.startswith("Battery") else "usage",
                               self.copy, card.view) for key, orig, value, pct in rows])
        ResizeWatcher(card, self._card_resized)
        lay.addWidget(card)
        lay.addStretch(1)
        if self.expanded:
            self.card.setExpand(True)

        status = tr("status_demo") if d.demo else \
            (f"{d.engine} {d.version} · " if d.version else "") + tr("status_refreshed", time=f"{d.when:%H:%M}")
        self._footer(status, [(tr("refresh"), FIF.SYNC, self.refresh, False), (tr("ok"), None, self.close, True)],
                     tools=True)

    def toggle_specs(self):
        if self.card:
            self.card.setExpand(not self.card.isExpand)
            self.expanded = self.card.isExpand

    # ── Réglages ──────────────────────────────────────────────────────────
    # ── Settings ──────────────────────────────────────────────────────────
    def open_settings(self):
        self.page = "settings"
        self.render()

    def close_settings(self):
        self.page = "main"
        if self._engine_changed:   # nouvel outil choisi : nouvelle lecture / new tool chosen: new read
            self._engine_changed = False
            self.refresh()
            return
        self.render()

    def set_engine(self, engine, reload=False):
        SETTINGS["engine"] = engine
        SETTINGS.save()
        self.args.engine = None   # le réglage remplace l'option --engine / the setting replaces --engine
        if reload:
            self.error = None
            self.refresh()
        else:
            self._engine_changed = True

    def _switch(self, parent, checked, on_change):
        sw = SwitchButton(parent, IndicatorPosition.RIGHT)
        sw.setOnText(tr("on"))
        sw.setOffText(tr("off"))
        sw.setChecked(bool(checked))
        sw.checkedChanged.connect(on_change)
        return sw

    def _fluid_card(self, icon, title, content, parent):
        """SettingCard dont la hauteur suit le texte (l'originale est figée à 70 px et le texte se chevauche).
        SettingCard whose height follows its text (the original is fixed at 70 px and the text overlaps)."""
        card = SettingCard(icon, title, content, parent)
        card.setMinimumHeight(70)
        card.setMaximumHeight(16777215)
        hb = card.hBoxLayout
        hb.setContentsMargins(16, 12, 0, 12)
        for i in reversed(range(hb.count())):  # le ressort d'origine empêchait le texte de s'élargir
                                               # the original spacer stopped the text from widening
            sp = hb.itemAt(i).spacerItem()
            if sp and sp.expandingDirections() & Qt.Orientation.Horizontal:
                hb.removeItem(sp)
        hb.setStretchFactor(card.vBoxLayout, 1)
        for lbl in (card.titleLabel, card.contentLabel):
            lbl.setWordWrap(True)
            card.vBoxLayout.setAlignment(lbl, Qt.AlignmentFlag(0))
        # Un alignement sur la mise en page la fige à la hauteur d'une seule ligne : on centre par des ressorts.
        # A layout-level alignment locks it to the height of a single line: center it with spacers instead.
        hb.setAlignment(Qt.AlignmentFlag(0))
        card.vBoxLayout.setAlignment(Qt.AlignmentFlag(0))
        card.vBoxLayout.insertStretch(0, 1)
        card.vBoxLayout.addStretch(1)
        card.vBoxLayout.setSpacing(2)
        return card

    @staticmethod
    def _card_controls(card, *widgets):
        """Place les commandes (boutons, interrupteur…) à droite d'une carte de réglage.
        Places the controls (buttons, switch…) on the right of a setting card."""
        hb = card.hBoxLayout
        hb.addSpacing(12)
        for i, w in enumerate(widgets):
            if i:
                hb.addSpacing(8)
            hb.addWidget(w, 0, Qt.AlignmentFlag.AlignRight)
        hb.addSpacing(16)

    def _section(self, title, lay, parent):
        lay.addWidget(StrongBodyLabel(title, parent))
        lay.addSpacing(8)

    def build_settings(self):
        self.setWindowTitle(tr("settings_window"))
        lay = self._scroll_page()
        c = self.content

        head = QHBoxLayout()
        head.setSpacing(8)
        head.addWidget(self._tool(FIF.RETURN, tr("back"), self.close_settings, c), 0, Qt.AlignmentFlag.AlignVCenter)
        head.addWidget(TitleLabel(tr("settings"), c), 0, Qt.AlignmentFlag.AlignVCenter)
        head.addStretch(1)
        lay.addLayout(head)
        lay.addSpacing(16)

        # Général : langue
        # General: language
        self._section(tr("general"), lay, c)
        lang = self._fluid_card(FIF.LANGUAGE, tr("language"), tr("language_desc"), c)
        combo = ComboBox(lang)
        codes = ["auto", "fr", "en"]
        for code, label in zip(codes, (tr("lang_auto"), "Français", "English")):
            combo.addItem(label, userData=code)
        combo.setCurrentIndex(codes.index(SETTINGS["language"]))
        combo.setMinimumWidth(180)
        combo.currentIndexChanged.connect(lambda i: self.set_lang(codes[i]))
        self._card_controls(lang, combo)
        lay.addWidget(lang)
        lay.addSpacing(3)

        # Outil d'infos système : Fastfetch ou Neofetch (neowofetch) ; la description dit ce qui est installé.
        # System info tool: Fastfetch or Neofetch (neowofetch); the description says what is installed.
        found = {e: find_tool(e, self.args.neofetch if e == "neofetch" else self.args.fastfetch) for e in ENGINES}
        state = [tr("engine_found", tool=tool_name(e, x)) if x else tr("engine_missing", tool=tool_name(e))
                 for e, x in found.items()]
        eng = self._fluid_card(FIF.COMMAND_PROMPT, tr("engine"), tr("engine_desc") + "\n" + " · ".join(state), c)
        ecombo = ComboBox(eng)
        for e in ENGINES:
            ecombo.addItem(tool_name(e, found[e]) if e == "neofetch" and found[e] else tool_name(e), userData=e)
        ecombo.setCurrentIndex(ENGINES.index(self.engine))   # outil réellement utilisé (--engine compris)
                                                              # tool actually in use (--engine included)
        ecombo.setMinimumWidth(180)
        ecombo.currentIndexChanged.connect(lambda i: self.set_engine(ENGINES[i]))
        self._card_controls(eng, ecombo)
        lay.addWidget(eng)
        lay.addSpacing(24)

        for kind in ("fastfetch", "app"):
            self._section(tr(f"group_{kind}"), lay, c)
            card = self._fluid_card(FIF.UPDATE if kind == "fastfetch" else FIF.APPLICATION, " ", " ", c)
            check = PushButton(tr("check"), card)
            check.setIcon(FIF.SYNC)
            check.clicked.connect(lambda _=False, k=kind: self.check_updates(k))
            act = PrimaryPushButton(tr("update"), card)
            act.setIcon(FIF.DOWNLOAD)
            act.clicked.connect(lambda _=False, k=kind: self.run_update(k))
            self._card_controls(card, check, act)
            lay.addWidget(card)
            lay.addSpacing(3)

            auto = self._fluid_card(FIF.HISTORY, tr("auto_update"), tr(f"auto_{kind}_desc"), c)
            sw = self._switch(auto, SETTINGS[f"{kind}_auto_update"], lambda v, k=kind: self.set_auto(k, v))
            self._card_controls(auto, sw)
            lay.addWidget(auto)
            self.ui[kind] = dict(card=card, check=check, act=act, switch=sw)
            self._sync_update_ui(kind)
            lay.addSpacing(24)

        # Nouveautés : ouverture manuelle + affichage automatique au démarrage
        # What's new: open manually + automatic display at startup
        self._section(tr("group_whats_new"), lay, c)
        news = self._fluid_card(FIF.MEGAPHONE, tr("whats_new_title", version=APP_VERSION), tr("whats_new_desc"), c)
        show = PushButton(tr("whats_new_show"), news)
        show.clicked.connect(lambda _=False: self.show_whats_new())
        self._card_controls(news, show)
        lay.addWidget(news)
        lay.addSpacing(3)
        auto = self._fluid_card(FIF.RINGER, tr("whats_new_auto"), tr("whats_new_auto_desc"), c)
        self._card_controls(auto, self._switch(auto, SETTINGS["whats_new_auto"], self.set_whats_new_auto))
        lay.addWidget(auto)
        lay.addSpacing(24)

        # Copies gardées après les mises à jour : supprimées seulement sur demande (bouton).
        # Copies kept after updates: deleted only when asked (button).
        backups = list_backups()
        if backups:
            self._section(tr("group_backups"), lay, c)
            size = sum(os.path.getsize(b) for b in backups if os.path.isfile(b))
            card = self._fluid_card(FIF.HISTORY, tr("backups_title"),
                                    tr("backups_desc_1" if len(backups) == 1 else "backups_desc",
                                       n=len(backups), size=fmt_bytes(size)), c)
            btn = PushButton(tr("backups_delete"), card)
            btn.setIcon(FIF.DELETE)
            btn.clicked.connect(lambda _=False, paths=backups: self.remove_backups(paths))
            self._card_controls(card, btn)
            lay.addWidget(card)
            lay.addSpacing(24)
        lay.addStretch(1)

        self._footer("", [(tr("done"), None, self.close_settings, True)])
        # Lien du projet cliquable dans le pied de page / clickable project link in the footer
        link = QColor(themeColor())
        if isDarkTheme():
            link = link.lighter(150)
        self.status.setTextFormat(Qt.TextFormat.RichText)
        self.status.setOpenExternalLinks(True)
        self.status.setText(f"{html_escape(f'{APP_NAME} {APP_VERSION} · build {BUILD} · ')}"
                            f"<a href=\"https://github.com/{UPDATE_REPO}\" "
                            f"style=\"color:{link.name()}; text-decoration:none\">github.com/{UPDATE_REPO}</a>")
        self.status.setCursor(Qt.CursorShape.ArrowCursor)

    def set_lang(self, code):
        SETTINGS["language"] = code
        SETTINGS.save()
        set_language(code)
        QTimer.singleShot(0, self.render)  # reconstruit la page dans la nouvelle langue
                                           # rebuilds the page in the new language

    def remove_backups(self, paths):
        n = delete_backups(paths)
        self.render()
        self.toast("success", tr("backups_deleted_1" if n == 1 else "backups_deleted", n=n),
                   duration=2500, title=tr("backups_title"), closable=False)

    def set_auto(self, kind, value):
        SETTINGS[f"{kind}_auto_update"] = bool(value)
        SETTINGS.save()

    # ── Nouveautés ────────────────────────────────────────────────────────
    # ── What's new ────────────────────────────────────────────────────────
    def set_whats_new_auto(self, value):
        SETTINGS["whats_new_auto"] = bool(value)
        SETTINGS.save()

    def maybe_show_whats_new(self):
        """Au premier démarrage d'une nouvelle version, ouvre « Nouveautés » (si le réglage le permet).
        On the first launch of a new version, opens “What's new” (if the setting allows it)."""
        if SETTINGS["whats_new_seen"] == APP_VERSION:
            return
        SETTINGS["whats_new_seen"] = APP_VERSION   # une seule fois par version / once per version
        SETTINGS.save()
        if SETTINGS["whats_new_auto"] and self.isVisible():
            self.show_whats_new()

    def show_whats_new(self):
        if getattr(self, "_news_box", None) is not None:
            return
        box = self._news_box = WhatsNewDialog(self)
        box.finished.connect(lambda _=0: setattr(self, "_news_box", None))
        box.exec()

    # ── Mises à jour ──────────────────────────────────────────────────────
    # ── Updates ───────────────────────────────────────────────────────────
    def run_bg(self, fn, done):
        """Exécute fn en arrière-plan puis done(résultat, erreur) dans le fil de l'interface.
        Runs fn in the background, then done(result, error) on the UI thread."""
        def finished(job):
            try:
                res, err = job.result(), None
            except Exception as e:
                res, err = None, e
                write_log(f"Tâche d'arrière-plan en échec : {e!r}")
            if isValid(self):
                done(res, err)

        # Fil non « démon » : une mise à jour en cours va jusqu'au bout même si la fenêtre se ferme.
        # Non-“daemon” thread: an update in progress runs to the end even if the window closes.
        Job(fn, daemon=False).add_done_callback(lambda j: self._relay.post(lambda: finished(j)))

    def _update_texts(self, kind):
        u = self.upd[kind]
        st = u.get("state", "idle")
        if kind == "fastfetch":
            local = u.get("local") or (self.data.version if self.data and not self.data.demo else "")
            if not self.ff_exe:
                title = tr("ff_not_installed")
            else:
                title = f"Fastfetch {local}".strip()
                if u.get("method"):
                    title += " · " + tr(f"method_{u['method']}")
        else:
            title = f"{APP_NAME} {APP_VERSION}"
        return title, update_text(kind, st, u)

    def _sync_update_ui(self, kind):
        w = self.ui.get(kind)
        if not w or not all(isValid(x) for x in w.values()):
            return
        title, text = self._update_texts(kind)
        u = self.upd[kind]
        st, action = u.get("state"), u.get("action")
        w["card"].setTitle(title)
        w["card"].setContent(text)
        busy = st in ("checking", "updating")
        w["check"].setEnabled(not busy)
        if kind == "app" and st == "updated":
            w["act"].setText(tr("restart"))
            w["act"].setIcon(FIF.SYNC)
            w["act"].setVisible(True)
        elif st in ("available", "missing") and action in ("update", "page"):
            w["act"].setText(tr("update") if action == "update" else tr("open_page"))
            w["act"].setIcon(FIF.DOWNLOAD if action == "update" else FIF.LINK)
            w["act"].setVisible(True)
        else:
            w["act"].setVisible(False)
        w["act"].setEnabled(not busy)

    def check_updates(self, kind, auto=False):
        u = self.upd[kind]
        if u.get("state") in ("checking", "updating"):
            return
        u["state"] = "checking"
        self._sync_update_ui(kind)
        if kind == "fastfetch":
            self.ff_exe = exe = find_fastfetch(self.args.fastfetch)  # Fastfetch a pu être installé entre-temps
                                                                     # Fastfetch may have been installed since
            fn = lambda: ff_check(exe)
        else:
            fn = app_check
        self.run_bg(fn, lambda res, err: self._on_checked(kind, res, err, auto))

    def _set_error(self, kind, err):
        u = self.upd[kind]
        u.update(state="error", msg=str(err) or err.__class__.__name__)
        self._sync_update_ui(kind)
        return u["msg"]

    def _on_checked(self, kind, res, err, auto):
        u = self.upd[kind]
        if err:
            self._set_error(kind, err)
            return  # au démarrage, un échec (hors ligne…) reste discret : il est dans le journal
                    # at startup, a failure (offline…) stays quiet: it's in the log
        u.update(res)
        u["state"] = state = update_state(kind, res)
        self._sync_update_ui(kind)
        if auto and state == "available":
            if u.get("action") == "update":
                self.run_update(kind, auto=True)
            else:
                key = "toast_ff_available" if kind == "fastfetch" else "toast_app_available"
                self.toast("info", tr(key, v=u["latest"]), duration=7000)

    def run_update(self, kind, auto=False):
        u = self.upd[kind]
        if kind == "app" and u.get("state") == "updated":
            restart_app()
            return
        if u.get("action") == "page":
            QDesktopServices.openUrl(QUrl(safe_page(u.get("url"), FASTFETCH_URL)))
            return
        if u.get("action") != "update" or u.get("state") in ("checking", "updating"):
            return
        u["state"] = "updating"
        self._sync_update_ui(kind)
        if kind == "fastfetch":
            exe, method, latest = self.ff_exe, u.get("method"), u.get("latest")
            fn = lambda: ff_update(exe, method, latest)
        else:
            url, sha = u.get("url"), u.get("sha256")
            fn = lambda: app_install(url, sha)
        self.run_bg(fn, lambda res, err: self._on_updated(kind, res, err, auto))

    def _on_updated(self, kind, res, err, auto):
        u = self.upd[kind]
        what = "Fastfetch" if kind == "fastfetch" else APP_NAME
        if err:
            msg = self._set_error(kind, err)
            if auto:
                self.toast("error", tr("toast_failed", what=what, msg=msg[:120]), duration=9000)
            return
        if kind == "fastfetch":
            u.update(state="updated", local=res or u.get("latest"), latest=res or u.get("latest"))
            self.toast("success", tr("toast_ff_updated", v=u["local"]))
            if self.page == "main" and not self.args.demo:
                self.refresh()  # relit Fastfetch pour afficher sa nouvelle version
                                # re-reads Fastfetch to show its new version
        else:
            res = res or u.get("latest")  # l'exe ne relit pas sa version : on garde celle de GitHub
                                          # the exe doesn't read its version back: keep GitHub's
            u.update(state="updated", latest=res, action="restart")
            if auto:
                btn = PushButton(tr("restart"))
                btn.setIcon(FIF.SYNC)
                btn.clicked.connect(restart_app)
                self.toast("success", tr("toast_app_updated", v=res), duration=-1, button=btn)
        self._sync_update_ui(kind)

    def toast(self, level, content, duration=5000, button=None, title=None, closable=True):
        """Bandeau en bas de la fenêtre ; vertical s'il est long ou porte un bouton (sinon il déborde).
        Banner at the bottom of the window; vertical if long or if it carries a button (otherwise it overflows)."""
        vertical = button is not None or len(content) > 48
        bar = getattr(InfoBar, level)(title or tr("toast_update"), content, duration=duration,
                                      position=InfoBarPosition.BOTTOM, isClosable=closable,
                                      orient=Qt.Orientation.Vertical if vertical else Qt.Orientation.Horizontal,
                                      parent=self)
        if button is not None:
            bar.addWidget(button)
        force_plain_text(bar)
        return bar

    def start_auto_updates(self):
        if self.args.selftest:
            return
        for kind in ("fastfetch", "app"):
            if SETTINGS[f"{kind}_auto_update"] and not (kind == "fastfetch" and self.args.demo):
                self.check_updates(kind, auto=True)

    # ── Presse-papiers ────────────────────────────────────────────────────
    # ── Clipboard ─────────────────────────────────────────────────────────
    def copy(self, text, msg=None):
        QGuiApplication.clipboard().setText(text)
        self.toast("success", msg or tr("copied_default"), duration=2200, title=tr("copied"), closable=False)

    def copy_all(self):
        if not self.data:
            return
        inf = os_info(self.data)
        sep = " : " if LANG == "fr" else ": "
        lines = [inf["pretty"], inf["line2"], ""] + [f"{k}{sep}{v}" for k, _, v, _ in spec_rows(self.data, inf)]
        self.copy("\n".join(lines), tr("copied_all"))


def force_plain_text(widget):
    """Les étiquettes Qt interprètent par défaut le HTML qu'elles devinent : une valeur de Fastfetch (nom du
    Wi-Fi, titre d'un morceau…) ou un message d'erreur contenant des balises serait mise en forme, voire
    afficherait une image ou un faux lien. Toute étiquette restée en mode automatique passe en texte brut ;
    celles qui affichent du HTML voulu (nom du système, lien de licence…) sont déjà en RichText.
    Qt labels interpret the HTML they guess by default: a Fastfetch value (Wi-Fi name, song title…) or an
    error message containing tags would be formatted, or even show an image or a fake link. Every label still in
    automatic mode is switched to plain text; those showing intended HTML (system name, license link…) are
    already RichText."""
    for lbl in [widget] + widget.findChildren(QLabel):
        if isinstance(lbl, QLabel) and lbl.textFormat() == Qt.TextFormat.AutoText:
            lbl.setTextFormat(Qt.TextFormat.PlainText)


def html_escape(s):
    return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ════════════════════════════════════════════════════════════════════════════

def bring_to_front(pid):
    """Met au premier plan la fenêtre de l'instance déjà ouverte (Windows).
    Brings the already-open instance's window to the front (Windows)."""
    if os.name != "nt" or not pid:
        return False
    user32 = ctypes.windll.user32
    found = []
    proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def visit(hwnd, _):
        owner = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(ctypes.c_void_p(hwnd), ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(ctypes.c_void_p(hwnd)):
            found.append(hwnd)
            return False
        return True

    user32.EnumWindows(proc(visit), 0)
    for hwnd in found:
        user32.ShowWindow(ctypes.c_void_p(hwnd), 9)          # SW_RESTORE
        user32.SetForegroundWindow(ctypes.c_void_p(hwnd))
        return True
    return False


def acquire_instance_lock():
    """Une seule fenêtre FastVer à la fois : renvoie le verrou, ou None si FastVer est déjà ouvert
    (sa fenêtre est alors ramenée au premier plan). Un verrou laissé par un FastVer planté est
    reconnu (processus disparu) et repris automatiquement.
    A single FastVer window at a time: returns the lock, or None if FastVer is already open
    (its window is then brought to the front). A lock left by a crashed FastVer is recognized
    (process gone) and taken over automatically."""
    wait_pid = os.environ.pop(WAIT_ENV, "")
    if wait_pid.isdigit():
        _wait_for_exit(int(wait_pid), timeout=20)   # redémarrage : l'ancienne instance se ferme
                                                    # restart: the old instance is closing
    try:
        os.makedirs(config_dir(), exist_ok=True)
    except OSError:
        return True   # dossier inaccessible : pas de verrou, FastVer démarre quand même
                      # folder unreachable: no lock, FastVer starts anyway
    lock = QLockFile(os.path.join(config_dir(), "fastver.lock"))
    lock.setStaleLockTime(0)   # seul le PID décide si le verrou est périmé / only the PID decides staleness
    if lock.tryLock(3000 if wait_pid else 300):
        return lock
    if lock.error() != QLockFile.LockError.LockFailedError:
        write_log(f"Verrou d'instance indisponible ({lock.error()}) : démarrage sans verrou")
        return True
    info = lock.getLockInfo()   # selon la version de PySide6 : (pid, hôte, appli) ou (ok, pid, hôte, appli)
                                # depending on the PySide6 version: (pid, host, app) or (ok, pid, host, app)
    pid = next((v for v in (info if isinstance(info, tuple) else ())
                if isinstance(v, int) and not isinstance(v, bool)), 0)
    write_log(f"FastVer est déjà ouvert (PID {pid}) : cette instance se ferme")
    if not bring_to_front(pid) and os.name == "nt":
        try:
            ctypes.windll.user32.MessageBoxW(None, tr("already_running"), APP_NAME, 0x40 | 0x10000)
        except Exception:
            pass
    return None


def run_selftest(app, win):
    """--selftest : parcourt l'interface (données de démonstration) puis quitte avec le code 0,
    ou 1 en cas d'erreur. Utilisé par le workflow de compilation pour vérifier l'exe produit.
    --selftest: walks through the interface (sample data), then exits with code 0,
    or 1 on error. Used by the build workflow to check the produced exe."""
    def check_data():
        if not win.data or win.card is None:
            raise RuntimeError("données de démonstration absentes / sample data missing")

    steps = [
        check_data, win.toggle_specs, win.toggle_theme, win.open_settings, win.toggle_theme, win.close_settings,
        lambda: QTimer.singleShot(400, lambda: getattr(win, "_news_box", None) and win._news_box.accept()) or win.show_whats_new(),
        lambda: win.material and win.material.pixmap(win.screen(), isDarkTheme()),
    ]
    state = {"i": 0}

    def step():
        try:
            if state["i"] < len(steps):
                steps[state["i"]]()
                state["i"] += 1
                QTimer.singleShot(300, step)
                return
            write_log("Autotest réussi")
            app.exit(0)
        except Exception:
            write_log("Autotest en échec :\n" + traceback.format_exc())
            app.exit(1)

    QTimer.singleShot(2500, step)                      # laisse le temps au chargement / give loading time
    QTimer.singleShot(30000, lambda: (write_log("Autotest : délai dépassé"), app.exit(2)))


def main(argv=None):
    args, prefetch = EARLY if (argv is None and EARLY) else early_start(argv)
    write_log(f"FastVer {APP_VERSION} build {BUILD} — {APP_PATH} — Python {platform.python_version()}")
    if sys.platform.startswith("linux") and not os.environ.get("QT_QPA_PLATFORM"):
        # X11 (ou XWayland) d'abord : la fenêtre sans bordure et l'acrylique ont besoin de connaître la position
        # de la fenêtre à l'écran, que Wayland ne donne pas. Wayland natif reste le repli.
        # X11 (or XWayland) first: the frameless window and the acrylic need the window's on-screen position,
        # which Wayland doesn't provide. Native Wayland remains the fallback.
        os.environ["QT_QPA_PLATFORM"] = "xcb;wayland"
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication.instance() or QApplication(sys.argv[:1])
    if sys.platform == "darwin":
        setFontFamilies(UI_FAMILIES)   # composants Fluent : « Segoe UI » par défaut / Fluent widgets: “Segoe UI” by default
    app.setApplicationName(APP_NAME)
    app.setFont(qfont(UI_FAMILIES, 14))
    lock = True if args.selftest else acquire_instance_lock()
    if lock is None:
        return 0
    win = FastVerWindow(args, prefetch)
    win.show()
    if args.selftest:
        run_selftest(app, win)
    code = app.exec()
    if isinstance(lock, QLockFile):
        lock.unlock()
    return code


def _excepthook(etype, value, tb):
    write_log("".join(traceback.format_exception(etype, value, tb)))
    sys.__excepthook__(etype, value, tb)


if __name__ == "__main__":
    sys.excepthook = _excepthook  # erreurs survenant pendant l'exécution → journal
                                  # errors raised while running → log
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        fatal_error(traceback.format_exc())
        sys.exit(1)
