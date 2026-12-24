# Git for AmigaOS 3 / Git pour AmigaOS 3

## Français

Ce projet adapte Git pour utiliser et synchroniser des dépôts directement sur AmigaOS 3. Il prend en charge les transferts HTTPS avec AmiSSL et lance le client SSH natif sans passer par `ixpipe`.

Les transferts SSH nécessitent un client SSH Amiga installé séparément ; Git lance par défaut `C:ssh` (modifiable avec `GIT_SSH` ou `core.sshCommand`). Ce client n’est pas fourni par ce dépôt.

### Compilation

La compilation croisée nécessite seulement Docker : au premier lancement, `compile.sh` construit l’image SDK AmigaOS GCC 16.2 depuis `sdk/Dockerfile`. À la racine du dépôt :

```sh
./compile.sh
```

Le processeur cible par défaut est le 68060. Pour compiler en 68020 :

```sh
GIT_AMIGA_CPU=68020 ./compile.sh
```

Les exécutables `git` et `git-remote-https` sont placés dans `bin/`. Ce helper unique sert les dépôts `http://` et `https://` (AmigaOS n’a pas de liens fiables).

### Versions

L’adaptation a sa propre version, **Amiga-Git**, lue dans [AMIGA-VERSION](AMIGA-VERSION) ; ses changements sont listés dans [CHANGES-AMIGA](CHANGES-AMIGA). La version de Git d’origine reste celle de `DEF_VER` dans `src/GIT-VERSION-GEN`. La version 1.5 est le « Christmas Pack ». `git --version` affiche par exemple `git version 2.56.GIT (Amiga-Git 1.5)`, et la commande AmigaDOS `Version` lit `Amiga-Git 1.5 (<date>) Git 2.56.GIT <CPU>`. La date est celle de la compilation ; `GIT_AMIGA_DATE=jj.mm.aaaa` en fixe une autre.

### Utilisation sur Amiga

- Nécessite `ixemul.library` 80 ou ultérieur (compilé et testé avec 80.2), `bsdsocket.library` et AmiSSL 5.27 ou ultérieur (avec `z.library`).
- Lancer Git avec une pile d’au moins 100000 octets (`Stack 100000`).
- Les dépôts doivent être sur un système de fichiers à noms longs (FFS `DOS\7`, PFS3, SFS ou `RAM:`) : les noms d’objets Git dépassent 31 caractères.
- Le clone et le fetch transmettent le pack reçu à `index-pack` au fil de l’eau. D’autres échanges (statut d’un push, filtres) utilisent un petit fichier temporaire dans `T:` ; `GIT_AMIGA_ASYNC_DIR` permet de choisir un autre répertoire (chemin ixemul, par ex. `/Work/git-temp`).
- Pour économiser la mémoire, chaque processus Git réserve une pile de 256 Kio, et les fenêtres de packs, caches et tampons sont réduits (64 à 256 Kio) ; `core.packedGitWindowSize`, `core.packedGitLimit` et `core.deltaBaseCacheLimit` permettent de les augmenter.
- La création des packs limite sa fenêtre de travail à 128 Kio (`pack.windowMemory`).
- Pour les nouveaux deltas, la somme des tailles de la base et de l'objet ne dépasse pas `pack.windowMemory` ; cela peut agrandir les packs.
- Les grands deltas packés sont reconstruits sous `tmp/` dans le git-dir (`.git/tmp/` pour un dépôt classique). `TMPDIR` peut choisir un autre volume ; utilisez-le pour un dépôt sur `RAM:`.
- Les erreurs de lecture des objets loose sont signalées par `gc --auto` au lieu d'être ignorées.
- La maintenance automatique saute le repack avec moins de 12 Mio libres et le signale ; lancer `git gc` plus tard.
- Les pushes vers un dépôt Amiga décompactent le pack sans pipe asynchrone.
- Le serveur SSH lit les entrées exec binaires par blocs. Le test de 64 Mio
  est environ 9 % plus rapide.
- Le serveur SSH envoie les sorties exec brutes sans copie intermédiaire et
  respecte la limite de paquet annoncée par le pair.
- Le client SSH ne marque plus de pause de 100 ms entre blocs stdin.
- Le client SFTP valide chaque page de répertoire une fois, puis la parcourt
  avec un curseur.
- Le tampon de saisie de 16 Kio de `ssh` n'est alloué qu'en mode PTY.
- `scp` économise 32 Kio en partageant ses tampons de réception exclusifs.
- Les blobs de plus de 1 Mio sont traités en flux (`core.bigFileThreshold`) : un fichier de 8 Mio se clone avec 9 Mio libres.
- Ces blobs sont aussi traités comme binaires : `git diff` n’affiche pas leurs changements.
- Les processus enfants communiquent par TCP local ; sans pile TCP/IP, les commandes locales reviennent aux pipes. `GIT_AMIGA_SSH_TCP_STREAMS=0` force les pipes.
- `GIT_AMIGA_DEBUG=1` affiche les erreurs de flux TCP et le client SSH lancé.
- `GIT_AMIGA_SSH_IDENTITY_FILE` et `GIT_AMIGA_SSH_KNOWN_HOSTS_FILE` transmettent au client SSH natif une clé privée et un fichier `known_hosts` (chemins AmigaDOS).
- Au premier accès SSH via Git, le client affiche l'empreinte dans le Shell et demande confirmation avant d'ajouter l'hôte à `known_hosts`.
- Les dépôts locaux acceptent les chemins AmigaDOS (`RAM:depot`, `Work:git/projet`) si le volume ou l’assign existe ; sinon, `hôte:chemin` reste une adresse SSH.
- Les nouveaux dépôts utilisent `core.fileMode=false`, car AmigaDOS marque les fichiers exécutables par défaut. Pour un dépôt créé avec Amiga-Git 1.1 ou antérieur : `git config core.fileMode false`.
- AmigaOS n’ayant pas de shell POSIX, les commandes que Git implémente en scripts shell ne sont pas disponibles : `submodule`, `mergetool`, `difftool`, `filter-branch`, `request-pull`, `instaweb` et les stratégies de fusion `octopus` et `resolve`.

Git est distribué sous licence GPLv2 ; voir [COPYING](COPYING).

## English

This project adapts Git for use on AmigaOS 3, including repository synchronization. HTTPS transfers use AmiSSL; SSH runs through the native Amiga client without `ixpipe`.

SSH transfers require a separately installed Amiga SSH client; Git runs `C:ssh` by default (change it with `GIT_SSH` or `core.sshCommand`). This repository does not include one.

### Build

Cross-compiling only requires Docker: on first run, `compile.sh` builds the AmigaOS GCC 16.2 SDK image from `sdk/Dockerfile`. From the repository root, run:

```sh
./compile.sh
```

The default target CPU is the 68060. To build for a 68020:

```sh
GIT_AMIGA_CPU=68020 ./compile.sh
```

The `git` and `git-remote-https` executables are placed in `bin/`. This single helper serves both `http://` and `https://` remotes (AmigaOS has no reliable links).

### Versions

The port has its own version, **Amiga-Git**, read from [AMIGA-VERSION](AMIGA-VERSION); its changes are listed in [CHANGES-AMIGA](CHANGES-AMIGA). The upstream Git version remains `DEF_VER` in `src/GIT-VERSION-GEN`. Version 1.5 is the Christmas Pack. `git --version` prints for example `git version 2.56.GIT (Amiga-Git 1.5)`, and the AmigaDOS `Version` command reads `Amiga-Git 1.5 (<date>) Git 2.56.GIT <CPU>`. The date is the build date; `GIT_AMIGA_DATE=dd.mm.yyyy` sets another one.

### Using it on the Amiga

- Requires `ixemul.library` 80 or later (built and tested with 80.2), `bsdsocket.library` and AmiSSL 5.27 or later (with `z.library`).
- Run Git with a stack of at least 100000 bytes (`Stack 100000`).
- Repositories must live on a filesystem with long file names (FFS `DOS\7`, PFS3, SFS or `RAM:`): Git object names exceed 31 characters.
- Clone and fetch stream received packs to `index-pack`. Other exchanges (push status, filters) use a small temporary file in `T:`; set `GIT_AMIGA_ASYNC_DIR` to use another directory (ixemul path, e.g. `/Work/git-temp`).
- To save memory, each Git process reserves a 256 KiB stack, and pack windows, caches and buffers are reduced (64 to 256 KiB); raise them with `core.packedGitWindowSize`, `core.packedGitLimit` and `core.deltaBaseCacheLimit`.
- Pack creation caps its working window at 128 KiB (`pack.windowMemory`).
- New delta pairs are limited by the combined size of their base and target; this can make packs larger.
- Large packed deltas are reconstructed under `tmp/` in the git directory (`.git/tmp/` in a normal repository). Set `TMPDIR` to choose another volume, especially when the repository is on `RAM:`.
- Loose-object read errors are reported by `gc --auto` instead of being ignored.
- Automatic maintenance skips repacking with less than 12 MiB free and says so; run `git gc` later.
- Pushes to Amiga repositories unpack incoming packs without async pipes.
- The SSH server reads binary exec input in blocks. A 64 MiB test was about
  9% faster.
- The SSH server sends raw exec output without an intermediate copy and
  respects the peer's packet limit.
- Blobs over 1 MiB are streamed (`core.bigFileThreshold`): an 8 MiB file clones with 9 MiB free.
- These blobs are also treated as binary: `git diff` shows no changes for them.
- SSH stdin uploads no longer pause for 100 ms between blocks.
- The SFTP client validates each directory page once, then iterates it with a
  cursor.
- The 16 KiB `ssh` input buffer is allocated only for PTY sessions.
- `scp` saves 32 KiB by sharing exclusive receive buffers.
- Child processes talk over local TCP; without a TCP/IP stack, local commands fall back to pipes. `GIT_AMIGA_SSH_TCP_STREAMS=0` forces pipes.
- `GIT_AMIGA_DEBUG=1` reports TCP stream errors and the SSH client being started.
- `GIT_AMIGA_SSH_IDENTITY_FILE` and `GIT_AMIGA_SSH_KNOWN_HOSTS_FILE` pass a private key and a `known_hosts` file to the native SSH client (AmigaDOS paths).
- On the first Git SSH connection, the client displays the host fingerprint in the Shell and asks before adding it to `known_hosts`.
- Local repositories accept AmigaDOS paths (`RAM:repo`, `Work:git/project`) when the volume or assign exists; otherwise `host:path` remains an SSH address.
- New repositories use `core.fileMode=false`, as AmigaDOS marks files executable by default. For a repository created with Amiga-Git 1.1 or earlier, run `git config core.fileMode false`.
- AmigaOS has no POSIX shell, so commands that Git implements as shell scripts are not available: `submodule`, `mergetool`, `difftool`, `filter-branch`, `request-pull`, `instaweb` and the `octopus` and `resolve` merge strategies.

Git is distributed under the GPLv2; see [COPYING](COPYING).
