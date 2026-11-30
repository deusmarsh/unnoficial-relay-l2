# Regional source setup

Run these commands from the extracted source directory on Apple Silicon. The regional adapter is a release candidate. On 30 November the player entered the world in a fresh 4game launcher profile using a previously downloaded Legacy client. The [desktop test record](experiments/2026-11-29-regional-clients/README.md#fresh-4game-profile-on-30-november) documents the first-launch recovery and registration of the existing game.

| Source profile | Launcher | Region | Game selection |
| --- | --- | --- | --- |
| `inn-games-eu` | Inn.games | Europe, including Serbia | Lineage 2 |
| `4game-ru` | 4game (Фогейм) | Russia, Ukraine, Georgia and CIS | Lineage 2 or Lineage 2 Legacy |
| `purple-na` | PURPLE | North American service | Lineage II |

The [compatibility report](https://github.com/deusmarsh/unnoficial-relay-l2/tree/eb78813440d33b3d1a32a7669c888899379bb04a/docs/experiments/2026-11-29-regional-clients) lists publisher sources, territories and observed builds. The North American service accepts new account registrations from specified countries in the Americas, Oceania and Southeast Asia.

## Prepare Wine

For Inn.games, use the existing [source installer](../INSTALL.md) or run `python3 regional.py setup inn-games-eu`. For 4game and PURPLE, build the pinned runtime in a fresh directory first. Reserve space for the runtime, its build tools and the separate game download (around 40 GB).

```sh
python3 install.py --prepare-only --work-dir .local-regional-runtime
```

After the runtime checks pass, select one profile below. An existing verified source runtime can also be supplied with `--runtime`. Each regional Windows prefix is created from scratch under `.regional`. Publisher sign-in, agreements, game selection and gameplay take place in the official windows.

## 4game

```sh
python3 regional.py setup 4game-ru --runtime .local-regional-runtime/config.prepared.json
python3 regional.py run 4game-ru
```

Select **Lineage 2 Legacy** in the 4game catalogue for the gameplay acceptance test. The publisher's installation folder may read **LineageII Classic**. To reuse the reference installer download, add `--installer /path/to/4game-Setup.exe` during setup. Its pinned hash is checked before Wine starts.

## PURPLE

```sh
python3 regional.py setup purple-na --runtime .local-regional-runtime/config.prepared.json
python3 regional.py run purple-na
```

The installer prepares the Microsoft .NET Framework prerequisites inside the PURPLE prefix. The recorded sign-in test used a different Wine 10 build with shared window surfaces. The regional adapter requests that setting on the supplied runtime. PURPLE gameplay on a fresh source-runtime profile remains unverified.

## Desktop validation

On 30 November, 4game sign-in and Legacy world entry succeeded on an M1 Pro with the observed Windows locale `ru-RU`. The fresh launcher profile reused an existing client and its installation records. The earlier Legacy session lasted about 30 minutes according to the player. See the [test record and screenshot](experiments/2026-11-29-regional-clients/README.md#fresh-4game-profile-on-30-november).

The first 4game run applies the direct-window settings if the official installer left its launcher open. Subsequent launches reuse the configured window. For other editions, see the regional results above and record the launcher, build, locale and last screen reached when reporting a new result.
