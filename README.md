# Git for AmigaOS 3 / Git pour AmigaOS 3

## Français

Ce projet adapte Git pour utiliser et synchroniser des dépôts directement sur AmigaOS 3. Il prend en charge les transferts HTTPS avec AmiSSL et lance le client SSH natif sans passer par `ixpipe`.

Les transferts SSH nécessitent un client SSH Amiga installé séparément et accessible dans le `PATH` ; il n’est pas fourni par ce dépôt.

### Compilation

La compilation croisée nécessite Docker et l’image SDK AmigaOS GCC 16.2. À la racine du dépôt :

```sh
./compile.sh
```

Le processeur cible par défaut est le 68060. Pour compiler en 68020 :

```sh
GIT_AMIGA_CPU=68020 ./compile.sh
```

Les exécutables `git`, `git-remote-http` et `git-remote-https` sont placés dans `bin/`.

Git est distribué sous licence GPLv2 ; voir [COPYING](COPYING).

## English

This project adapts Git for use on AmigaOS 3, including repository synchronization. HTTPS transfers use AmiSSL; SSH runs through the native Amiga client without `ixpipe`.

SSH transfers require a separately installed Amiga SSH client available in `PATH`; this repository does not include one.

### Build

Cross-compiling requires Docker and the AmigaOS GCC 16.2 SDK image. From the repository root, run:

```sh
./compile.sh
```

The default target CPU is the 68060. To build for a 68020:

```sh
GIT_AMIGA_CPU=68020 ./compile.sh
```

The `git`, `git-remote-http` and `git-remote-https` executables are placed in `bin/`.

Git is distributed under the GPLv2; see [COPYING](COPYING).
