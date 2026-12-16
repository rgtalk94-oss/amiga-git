[![GitHub build status](https://github.com/git/git/workflows/CI/badge.svg)](https://github.com/git/git/actions?query=branch%3Amaster+event%3Apush)
[![GitLab build status](https://gitlab.com/git-scm/git/badges/master/pipeline.svg)](https://gitlab.com/git-scm/git/-/pipelines?ref=master)

Git - système de contrôle de versions distribué, rapide et évolutif
===================================================================

Git est un système de contrôle de versions distribué, rapide et évolutif. Il
offre un ensemble de commandes particulièrement riche, des opérations de haut
niveau jusqu'à l'accès complet à ses mécanismes internes.

Git est un logiciel libre distribué sous licence GNU General Public License
version 2 (certaines parties sont couvertes par d'autres licences compatibles
avec la GPLv2). Il a été écrit à l'origine par Linus Torvalds, avec l'aide de
contributeurs du monde entier.

Consultez le fichier [src/INSTALL][] pour les instructions d'installation.

Pour compiler Git pour AmigaOS 3, lancez `./compile.sh`. Les exécutables sont
placés dans `bin/`.

Pour limiter la mémoire des clones, ce build utilise par défaut des fenêtres de
packs de 1 Mio, un plafond de 8 Mio pour les fenêtres ouvertes et un cache de
bases de deltas de 8 Mio. Ces valeurs restent modifiables sans recompiler :

```sh
git config --global core.packedGitWindowSize 4m
git config --global core.packedGitLimit 32m
git config --global core.deltaBaseCacheLimit 32m
```

Augmenter ces valeurs peut accélérer les opérations au prix d'une consommation
mémoire supérieure.

Sur AmigaOS, Git utilise par défaut des flux TCP pour ses processus enfants.
Le client SSH natif est lancé directement par `dos.library`, avec des handles
DOS reliés à ces flux. Cela évite les pipes ixemul et la conversion par
`IXPIPE:` lors des opérations SSH, y compris pendant un clone.
Pour revenir temporairement aux pipes historiques, définissez
`GIT_AMIGA_SSH_TCP_STREAMS` à `0` avant de lancer Git.

De nombreuses ressources sur Git sont disponibles sur <https://git-scm.com/>,
notamment la documentation complète et des outils associés.

Consultez [src/Documentation/gittutorial.adoc][] pour débuter, puis
[src/Documentation/giteveryday.adoc][] pour découvrir un ensemble concis de
commandes utiles. La documentation de chaque commande se trouve dans
`src/Documentation/git-<commandname>.adoc`. Après l'installation de Git, vous
pouvez aussi lire le tutoriel avec `man gittutorial` ou `git help tutorial`, et
la documentation des commandes avec `man git-<commandname>` ou `git help
<commandname>`.

Les utilisateurs de CVS peuvent également consulter
[src/Documentation/gitcvs-migration.adoc][] (`man gitcvs-migration` ou
`git help cvs-migration` après l'installation de Git).

Les discussions et le développement de Git ont lieu sur la liste de diffusion
du projet. Chacun peut y envoyer des rapports de bogues, des demandes de
fonctionnalités, des commentaires et des correctifs à git@vger.kernel.org.
Consultez [src/Documentation/SubmittingPatches][] pour savoir comment proposer
un correctif, ainsi que [src/Documentation/CodingGuidelines][] pour les règles
de contribution.

Pour contribuer à la traduction des messages d'erreur, d'utilisation et
d'information, consultez [src/po/README.md][]. Les fichiers `po` (Portable
Object) contiennent les traductions.

Pour vous abonner à la liste, envoyez un courriel à
<git+subscribe@vger.kernel.org> (voir https://subspace.kernel.org/subscribing.html
pour plus de détails). Les archives sont disponibles sur
<https://lore.kernel.org/git/>, <https://marc.info/?l=git> et d'autres sites.

Les problèmes de sécurité doivent être signalés en privé à la liste de sécurité
de Git : <git-security@googlegroups.com>.

Le mainteneur publie régulièrement sur la liste des rapports « What's cooking »
qui présentent l'avancement des différents sujets de développement. Les
discussions qui suivent donnent un bon aperçu de l'état du projet, de ses
orientations et des travaux restants.

Linus Torvalds a choisi le nom « git » en écrivant la toute première version.
Il a décrit l'outil comme « the stupid content tracker » et son nom peut
signifier, selon l'humeur :

 - une combinaison aléatoire de trois lettres, prononçable et absente des
   commandes UNIX courantes. Sa ressemblance avec une prononciation erronée de
   « get » est peut-être une coïncidence.
 - « stupide », « méprisable », « détestable » ou « simple » : à vous de choisir
   le sens qui vous plaît dans le dictionnaire d'argot.
 - « global information tracker » (outil global de suivi de l'information) :
   quand tout va bien et que le logiciel fonctionne, les anges chantent et une
   lumière illumine la pièce.
 - « fichu camion de données complètement idiot » : quand tout casse.

[src/INSTALL]: src/INSTALL
[src/Documentation/gittutorial.adoc]: src/Documentation/gittutorial.adoc
[src/Documentation/giteveryday.adoc]: src/Documentation/giteveryday.adoc
[src/Documentation/gitcvs-migration.adoc]: src/Documentation/gitcvs-migration.adoc
[src/Documentation/SubmittingPatches]: src/Documentation/SubmittingPatches
[src/Documentation/CodingGuidelines]: src/Documentation/CodingGuidelines
[src/po/README.md]: src/po/README.md
