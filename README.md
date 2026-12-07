# FastVer

Une fenêtre « À propos » pour [Fastfetch](https://github.com/fastfetch-cli/fastfetch), inspirée de Winver (Windows 11) et dessinée avec les composants Fluent de WinUI 3 (PySide6 + QFluentWidgets).

*English version below: [English](#english).*

<p align="center">
  <img src="docs/screenshots/main.png" width="400" alt="Fenêtre principale de FastVer, thème clair">
  <img src="docs/screenshots/dark.png" width="400" alt="FastVer en thème sombre, spécifications de l'appareil dépliées">
</p>
<p align="center"><sub>Thème clair et thème sombre avec les spécifications dépliées (mode démo : <code>--demo</code>).</sub></p>

<p align="center">
  <img src="docs/screenshots/ubuntu.png" width="800" alt="FastVer lancé depuis un terminal sur Ubuntu 24.04 LTS">
</p>
<p align="center"><sub>FastVer sous Ubuntu 24.04 LTS (AppImage, Fastfetch 2.70.0). Capture réelle de la fenêtre ; le décor du bureau est une illustration.</sub></p>

## Installation

- **Windows :** téléchargez `FastVer.exe` depuis la [dernière version](../../releases/latest) (ou `FastVer-cli.exe` pour la version en ligne de commande). Fastfetch doit être installé (`winget install Fastfetch-cli.Fastfetch`).
- **Windows sur ARM (Snapdragon X, Surface Pro…) :** `FastVer-arm64.exe` et `FastVer-cli-arm64.exe` sont les versions natives, plus rapides que l'exe x64 émulé. Sur un PC ARM, la mise à jour automatique installe d'elle-même la version native, y compris depuis l'exe x64.
- **Linux :** téléchargez `FastVer-x86_64.AppImage`, rendez-le exécutable (`chmod +x FastVer-x86_64.AppImage`) et lancez-le. Il embarque Python et Qt ; il faut seulement Fastfetch et une distribution avec glibc 2.34 ou plus (Ubuntu 22.04, Debian 12, Fedora 35, RHEL 9 et plus récentes). Si FUSE manque : `./FastVer-x86_64.AppImage --appimage-extract-and-run`.
- **macOS (Apple Silicon : M1 et suivants, macOS 14 Sonoma ou plus) :** ouvrez `FastVer-macos-arm64.dmg` et glissez FastVer dans Applications. Fastfetch s'installe avec `brew install fastfetch`. L'appli n'est pas signée par un certificat Apple : au premier lancement, macOS la bloque ; ouvrez Réglages Système → Confidentialité et sécurité → « Ouvrir quand même » (ou `xattr -dr com.apple.quarantine /Applications/FastVer.app`). Mode console : `ln -s /Applications/FastVer.app/Contents/MacOS/FastVer /usr/local/bin/fastver-cli`. Les mises à jour se font en téléchargeant le nouveau .dmg (FastVer signale la nouvelle version et ouvre sa page).
- **Linux ARM 64 bits (aarch64 : Raspberry Pi 4/5, Ampere, Snapdragon…) :** mêmes fichiers en version aarch64 : `FastVer-aarch64.AppImage`, `fastver_<version>_arm64.deb`, `fastver-<version>-1.aarch64.rpm`. Il faut glibc 2.39 ou plus (Ubuntu 24.04, Debian 13, Raspberry Pi OS basé sur Debian 13, Fedora 40, RHEL 10 et plus récentes), car PySide6 n'existe sur ARM que dans cette version.
- **Debian, Ubuntu et dérivées :** téléchargez `fastver_<version>_amd64.deb` et installez-le avec `sudo apt install ./fastver_<version>_amd64.deb` (Debian 12, Ubuntu 22.04 et plus récentes). FastVer apparaît dans le menu des applications ; les commandes `fastver` et `fastver-cli` sont ajoutées. Désinstallation : `sudo apt remove fastver`.
- **Fedora, RHEL et dérivées (Rocky, Alma), openSUSE :** téléchargez `fastver-<version>-1.x86_64.rpm` et installez-le avec `sudo dnf install ./fastver-<version>-1.x86_64.rpm` (ou `sudo zypper install --allow-unsigned-rpm ./fastver-<version>-1.x86_64.rpm` sous openSUSE). Mêmes commandes et même entrée de menu que le .deb. Désinstallation : `sudo dnf remove fastver` ou `sudo zypper remove fastver`.
- **Script :** `pip install PySide6-Fluent-Widgets`, puis `python fastver.py`.

L'exe n'est pas signé : au premier lancement, SmartScreen demande une confirmation (« Informations complémentaires » → « Exécuter quand même »).

### Fastfetch ou Neofetch

Dans les réglages, « Outil d'infos système » choisit le programme qui fournit les informations : **Fastfetch** (par défaut, recommandé) ou **Neofetch**. Pour Neofetch, FastVer utilise de préférence **neowofetch**, la version maintenue livrée avec [hyfetch](https://github.com/hykilpikonna/hyfetch) (`pipx install hyfetch`, `brew install hyfetch` ; sous Windows `pip install hyfetch`, avec Git for Windows pour bash), sinon le Neofetch d'origine, archivé en 2024 et retiré de Debian 13. Neofetch donne moins d'informations que Fastfetch (pas de disques par défaut) ; les mises à jour automatiques ne concernent que Fastfetch.

## Version en ligne de commande

<p align="center">
  <img src="docs/screenshots/cli.png" width="700" alt="FastVer --cli dans un terminal Ubuntu : logo de Fastfetch et fiche « À propos »">
</p>

`fastver --cli` affiche la même fiche dans le terminal, sans fenêtre : logo en couleur, système, version, licence. Elle ne demande ni Qt ni QFluentWidgets : `python fastver.py --cli` marche avec un Python seul.

- **Windows :** `FastVer-cli.exe` (exe console, environ 9 Mo) démarre directement dans ce mode. `FastVer.exe --cli` marche aussi depuis une invite de commandes.
- **Linux :** `fastver-cli` avec le paquet .deb ou .rpm, `./FastVer-x86_64.AppImage --cli`, ou un lien nommé `fastver-cli` vers l'AppImage ou vers `fastver.py`.

| Option | Effet |
| --- | --- |
| `-s`, `--specs` | ajoute les spécifications de l'appareil, avec des jauges pour la mémoire et les disques |
| `--json` | sortie JSON, pour les scripts |
| `--check` | recherche les mises à jour de Fastfetch et de FastVer |
| `--update fastfetch\|fastver\|all` | installe les mises à jour (même vérification SHA-256 que la fenêtre) |
| `--backups`, `--delete-backups` | liste ou supprime les anciennes versions gardées (avec confirmation, ou `-y`) |
| `--no-color`, `--no-logo` | sans couleurs ni liens, sans logo (couleurs coupées aussi par `NO_COLOR` ou une sortie redirigée) |
| `--demo`, `--fastfetch CHEMIN`, `--lang fr\|en` | comme pour la fenêtre |
| `--engine fastfetch\|neofetch`, `--neofetch CHEMIN` | outil d'infos système pour cette commande (défaut : le réglage) |

## Mises à jour

<p align="center">
  <img src="docs/screenshots/settings.png" width="400" alt="Page Réglages de FastVer : langue, mise à jour de Fastfetch et de FastVer">
</p>

FastVer peut se mettre à jour lui-même depuis les releases de ce dépôt (Réglages → Application FastVer). Chaque fichier est vérifié avant d'être installé : son empreinte SHA-256 doit correspondre à celle publiée dans le fichier `.sha256` qui l'accompagne et à celle que GitHub calcule pour l'asset. Sans empreinte, ou si elles se contredisent, la mise à jour est refusée. Installé par le paquet .deb ou .rpm, FastVer ne touche pas à ses fichiers : il signale la nouvelle version et ouvre sa page, et la mise à jour se fait en installant le nouveau paquet.

Depuis la 1.4.2, chaque fichier publié porte aussi une attestation de provenance signée par GitHub (Sigstore) : elle prouve qu'il a été compilé par le workflow de ce dépôt, à partir du commit du tag. Pour la vérifier avec [GitHub CLI](https://cli.github.com) :

```
gh attestation verify FastVer.exe --repo Bulls64/FastVer
```

## Publier une version

1. Changer `APP_VERSION` et `BUILD` dans `fastver.py`.
2. `git tag v1.2.0 && git push origin v1.2.0`

Le workflow `.github/workflows/release.yml` compile alors les exe sur Windows (x64, et ARM64 sur un runner Windows 11 ARM) et l'AppImage et les paquets .deb et .rpm sur Ubuntu 22.04 (x86_64) et Ubuntu 24.04 ARM (aarch64), les teste (le .rpm dans des conteneurs Fedora, Rocky Linux 9 ou 10 et openSUSE, pour chaque architecture), et l'appli macOS sur un runner macOS 15 Apple Silicon (`--selftest` pour la fenêtre, `--demo` et `--json` pour la version CLI), calcule les empreintes et publie la release avec `FastVer.exe`, `FastVer-cli.exe`, `FastVer-arm64.exe`, `FastVer-cli-arm64.exe`, `FastVer-<x86_64|aarch64>.AppImage`, `fastver_<version>_<amd64|arm64>.deb`, `fastver-<version>-1.<x86_64|aarch64>.rpm`, `FastVer-macos-arm64.dmg`, `fastver.py`, leurs `.sha256` et `SHA256SUMS`.

Compilation locale (dépendances) : `pip install -r requirements-build.txt`, puis `pip install --no-deps -r requirements-nodeps.txt`.

- **Exe :** `python tools/make_version_info.py`, puis `python -m PyInstaller --noconfirm --clean FastVer.spec` (et `FastVer-cli.spec` pour la version CLI).
- **AppImage :** `bash tools/build_appimage.sh` (binutils requis ; appimagetool est téléchargé s'il manque).
- **Paquet .deb :** `bash tools/build_deb.sh`, après l'AppImage (il reprend son dossier `build/FastVer.AppDir`).
- **Paquet .rpm :** `bash tools/build_rpm.sh`, de même (rpmbuild requis : paquet `rpm` sous Debian et Ubuntu, `rpm-build` sous Fedora).
- **macOS :** `bash tools/build_macos.sh` sur un Mac Apple Silicon, après `pip install -r requirements-build.txt -r requirements-macos.txt` et `pip install --no-deps -r requirements-nodeps.txt`.

## Licence

FastVer embarque [QFluentWidgets](https://pypi.org/project/pyside6-fluent-widgets), publié sous GPLv3 pour un usage non commercial. FastVer doit donc être distribué sous une licence compatible (GPLv3) avec ses sources.

---

<a id="english"></a>

# FastVer (English)

An “About” window for [Fastfetch](https://github.com/fastfetch-cli/fastfetch), inspired by Windows 11's Winver and drawn with WinUI 3 Fluent components (PySide6 + QFluentWidgets). The interface is available in French and English (Settings → Language, or `--lang en`).

The screenshots above show, in order: the light theme, the dark theme with the device specifications expanded (demo mode: `--demo`), and FastVer on Ubuntu 24.04 LTS (AppImage, Fastfetch 2.70.0; the window is a real capture, the desktop around it is an illustration).

## Installation

- **Windows:** download `FastVer.exe` from the [latest release](../../releases/latest) (or `FastVer-cli.exe` for the command-line version). Fastfetch must be installed (`winget install Fastfetch-cli.Fastfetch`).
- **Windows on ARM (Snapdragon X, Surface Pro…):** `FastVer-arm64.exe` and `FastVer-cli-arm64.exe` are the native builds, faster than the emulated x64 exe. On an ARM PC, the automatic update installs the native build by itself, including from the x64 exe.
- **Linux:** download `FastVer-x86_64.AppImage`, make it executable (`chmod +x FastVer-x86_64.AppImage`) and run it. It bundles Python and Qt; all you need is Fastfetch and a distribution with glibc 2.34 or later (Ubuntu 22.04, Debian 12, Fedora 35, RHEL 9 and newer). If FUSE is missing: `./FastVer-x86_64.AppImage --appimage-extract-and-run`.
- **macOS (Apple Silicon: M1 and later, macOS 14 Sonoma or later):** open `FastVer-macos-arm64.dmg` and drag FastVer to Applications. Install Fastfetch with `brew install fastfetch`. The app isn't signed with an Apple certificate: on first launch macOS blocks it; open System Settings → Privacy & Security → “Open Anyway” (or `xattr -dr com.apple.quarantine /Applications/FastVer.app`). Console mode: `ln -s /Applications/FastVer.app/Contents/MacOS/FastVer /usr/local/bin/fastver-cli`. Updates are done by downloading the new .dmg (FastVer reports the new version and opens its page).
- **64-bit ARM Linux (aarch64: Raspberry Pi 4/5, Ampere, Snapdragon…):** same files in aarch64 builds: `FastVer-aarch64.AppImage`, `fastver_<version>_arm64.deb`, `fastver-<version>-1.aarch64.rpm`. They need glibc 2.39 or later (Ubuntu 24.04, Debian 13, Raspberry Pi OS based on Debian 13, Fedora 40, RHEL 10 and newer), since PySide6 on ARM only ships for that version.
- **Debian, Ubuntu and derivatives:** download `fastver_<version>_amd64.deb` and install it with `sudo apt install ./fastver_<version>_amd64.deb` (Debian 12, Ubuntu 22.04 and newer). FastVer shows up in the applications menu; the `fastver` and `fastver-cli` commands are added. To uninstall: `sudo apt remove fastver`.
- **Fedora, RHEL and derivatives (Rocky, Alma), openSUSE:** download `fastver-<version>-1.x86_64.rpm` and install it with `sudo dnf install ./fastver-<version>-1.x86_64.rpm` (or `sudo zypper install --allow-unsigned-rpm ./fastver-<version>-1.x86_64.rpm` on openSUSE). Same commands and menu entry as the .deb. To uninstall: `sudo dnf remove fastver` or `sudo zypper remove fastver`.
- **Script:** `pip install PySide6-Fluent-Widgets`, then `python fastver.py`.

The exe is not signed: on first launch, SmartScreen asks for confirmation (“More info” → “Run anyway”).

### Fastfetch or Neofetch

In Settings, “System info tool” picks the program that provides the information: **Fastfetch** (default, recommended) or **Neofetch**. For Neofetch, FastVer prefers **neowofetch**, the maintained version shipped with [hyfetch](https://github.com/hykilpikonna/hyfetch) (`pipx install hyfetch`, `brew install hyfetch`; on Windows `pip install hyfetch`, with Git for Windows for bash), otherwise the original Neofetch, archived in 2024 and removed from Debian 13. Neofetch gives less information than Fastfetch (no disks by default); automatic updates only apply to Fastfetch.

## Command-line version

`fastver --cli` shows the same card in the terminal, without a window (screenshot above, in the French section): colored logo, system, version, license. It needs neither Qt nor QFluentWidgets: `python fastver.py --cli` works with plain Python.

- **Windows:** `FastVer-cli.exe` (console exe, about 9 MB) starts directly in this mode. `FastVer.exe --cli` also works from a command prompt.
- **Linux:** `fastver-cli` with the .deb or .rpm package, `./FastVer-x86_64.AppImage --cli`, or a link named `fastver-cli` to the AppImage or to `fastver.py`.

| Option | Effect |
| --- | --- |
| `-s`, `--specs` | adds the device specifications, with gauges for memory and disks |
| `--json` | JSON output, for scripts |
| `--check` | checks for Fastfetch and FastVer updates |
| `--update fastfetch\|fastver\|all` | installs the updates (same SHA-256 check as the window) |
| `--backups`, `--delete-backups` | lists or deletes the old versions kept (with confirmation, or `-y`) |
| `--no-color`, `--no-logo` | no colors or links, no logo (colors are also turned off by `NO_COLOR` or redirected output) |
| `--demo`, `--fastfetch PATH`, `--lang fr\|en` | as for the window |
| `--engine fastfetch\|neofetch`, `--neofetch PATH` | system info tool for this command (default: the setting) |

## Updates

FastVer can update itself from this repository's releases (Settings → FastVer app). Every file is checked before it is installed: its SHA-256 hash must match the one published in the `.sha256` file that comes with it and the one GitHub computes for the asset. If there is no hash, or if they disagree, the update is refused. Installed from the .deb or .rpm package, FastVer leaves its files alone: it reports the new version and opens its page, and you update by installing the new package.

Since 1.4.2, every released file also carries a GitHub-signed provenance attestation (Sigstore): it proves the file was built by this repository's workflow, from the tagged commit. To check it with [GitHub CLI](https://cli.github.com):

```
gh attestation verify FastVer.exe --repo Bulls64/FastVer
```

## Publishing a release

1. Change `APP_VERSION` and `BUILD` in `fastver.py`.
2. `git tag v1.2.0 && git push origin v1.2.0`

The `.github/workflows/release.yml` workflow then builds the exes on Windows (x64, and ARM64 on a Windows 11 ARM runner) and the AppImage and .deb and .rpm packages on Ubuntu 22.04 (x86_64) and Ubuntu 24.04 ARM (aarch64), tests them (the .rpm in Fedora, Rocky Linux 9 or 10 and openSUSE containers, for each architecture), and the macOS app on a macOS 15 Apple Silicon runner (`--selftest` for the window, `--demo` and `--json` for the CLI version), computes the hashes and publishes the release with `FastVer.exe`, `FastVer-cli.exe`, `FastVer-arm64.exe`, `FastVer-cli-arm64.exe`, `FastVer-<x86_64|aarch64>.AppImage`, `fastver_<version>_<amd64|arm64>.deb`, `fastver-<version>-1.<x86_64|aarch64>.rpm`, `FastVer-macos-arm64.dmg`, `fastver.py`, their `.sha256` files and `SHA256SUMS`.

Local build (dependencies): `pip install -r requirements-build.txt`, then `pip install --no-deps -r requirements-nodeps.txt`.

- **Exe:** `python tools/make_version_info.py`, then `python -m PyInstaller --noconfirm --clean FastVer.spec` (and `FastVer-cli.spec` for the CLI version).
- **AppImage:** `bash tools/build_appimage.sh` (binutils required; appimagetool is downloaded if missing).
- **.deb package:** `bash tools/build_deb.sh`, after the AppImage (it reuses its `build/FastVer.AppDir` folder).
- **.rpm package:** `bash tools/build_rpm.sh`, likewise (rpmbuild required: `rpm` package on Debian and Ubuntu, `rpm-build` on Fedora).
- **macOS:** `bash tools/build_macos.sh` on an Apple Silicon Mac, after `pip install -r requirements-build.txt -r requirements-macos.txt` and `pip install --no-deps -r requirements-nodeps.txt`.

## License

FastVer bundles [QFluentWidgets](https://pypi.org/project/pyside6-fluent-widgets), released under GPLv3 for non-commercial use. FastVer must therefore be distributed under a compatible license (GPLv3), together with its source code.
