# Regional launcher and game results on Apple Silicon

On 29 November 2026 the maintainer played **Lineage 2 Legacy** through **4game** on a MacBook Pro with M1 Pro and 32 GB of memory. The player reported approximately 30 minutes in the world. A screen recording shows combat, earned adena and the quest objective completing. This was one session in the existing regional Wine prefix. The next day’s test used a fresh launcher profile and the existing game files.

| Regional service | Launcher | Game in the catalogue | Installed game build or manifest | Observed result |
| --- | --- | --- | --- | --- |
| Russia, Ukraine, Georgia and CIS | 4game (Фогейм) | Lineage 2 Legacy | `CLRU-p-260826-261124-1` | Played for about 30 minutes on 29 November. Entered the world again in a fresh launcher profile on 30 November. |
| Russia, Ukraine, Georgia and CIS | 4game (Фогейм) | Lineage 2 | `L2RU-p-260826-261125-1` | Entered the world. Repeated reconnects, typically after roughly a minute according to the player. Reproduced on a mobile connection. |
| Europe, including Serbia | Inn.games | Lineage 2 | `L2EU-p-260826-261125-1` in the retained installation | Entered the world. Players could reconnect, then the prompt returned. See the [EU session record](../../experiments.md). |
| North American service | PURPLE | Lineage II | `FileInfoMap_LINEAGE2_615.dat` | PURPLE sign-in and game startup recorded. In the 27 November capture the game process exited and PURPLE returned to Start Game. The maintainer reports world entry across launchers. An in-world capture and duration specifically attributable to this build are missing. |

The North American test used PURPLE 2.26.1109.12. The regional game build IDs above identify installation manifests. A game update can change them independently of the launcher.

## Names and availability

- The Russian installer says **Фогейм**. Its service agreement also uses **4game**. Both editions use that launcher. The folder `LineageII Classic` on disk belongs to the product sold as **Lineage 2 Legacy**. Both game agreements specify Russia, Ukraine, Georgia and CIS countries. [Service terminology](https://ru.4game.ru/legal/4game/17/) · [Lineage 2](https://ru.4game.ru/legal/lineage2/3/) · [Lineage 2 Legacy](https://ru.4game.ru/legal/lineage2legacy/5/).
- The European app is **Inn.games** and the operator is **Innova Co. SARL**. The catalogue lists **Lineage 2** and **Lineage 2 Essence**. Only the former was tested here. The agreement lists the individual service countries, including Serbia. [European catalogue](https://eu.4game.com/en/signin/) · [Game agreement, territory in section 2](https://eu.4game.com/en/legal/lineage2/21/).
- NC's western catalogue uses **Lineage II** and **PURPLE**. The official guide names Live, Classic and Aden. It lists eligible new-account registration countries for this service in the Americas, Oceania and Southeast Asia. Use the linked list for individual countries. This experiment did not identify a specific ruleset from an in-world US capture. [Game catalogue](https://purple.plaync.com/game/lin2ncw?locale=en-US) · [Registration regions and editions](https://lounge.plaync.com/feed/22334?country=US&locale=en-US).

## Fresh 4game profile on 30 November

The official installer completed in a new Wine prefix and reported Windows locale `ru-RU`. The launcher it opened showed a black window with a white rectangle. Restarting it with the project runner’s `--finish-setup` option brought up the Russian sign-in screen.

[Installer-opened launcher showing a blank window](4game-before-handoff.jpg) · [Russian 4game sign-in after the handoff](4game-after-handoff.jpg)

The test reused the previously downloaded Legacy build through an APFS clone. The launcher saved the folder selection but continued to show Install after a restart. Restoring the game catalogue alone also left Legacy uninstalled after restart. After restoring the catalogue and the Legacy installation entries in the Wine registry, 4game retained the installed status. The player then entered the world and changed class.

![Class change in Lineage 2 Legacy in the new 4game profile](legacy-class-change.jpg)

*Player screenshot, 30 November. The character is level 21 in the Ruins of Agony. The 30-minute estimate above belongs to the previous day.*

## Captured sessions

![Quest objective complete and adena awarded in Lineage 2 Legacy](legacy-quest-complete.jpg)

*4game, Lineage 2 Legacy. Frame at 7:30 in the maintainer's screen recording. The duration estimate comes from the player.*

![PURPLE returns to the game page after the North American game process exits](purple-after-exit.jpg)

*North American PURPLE, 27 November. The launcher became available again after the game exited.*

The two 4game runs used the same launcher session and Wine runtime. Both loaded Frost. The captures establish different outcomes, but do not identify the component responsible for the disconnect. Historical runs did not record an independent Windows locale query for each profile.
