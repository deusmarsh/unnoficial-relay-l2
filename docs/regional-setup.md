# Regional source setup

Run these commands from the extracted source directory on Apple Silicon. The regional adapter is a release candidate. The published gameplay capture comes from the earlier 4game test profile. End-to-end installation and relaunch using this adapter still need a desktop test.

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

## Desktop acceptance

Record the Windows LocaleName printed by setup, installed build, selected edition and first screen reached. For Lineage 2 Legacy, enter the world, play for 30 minutes, quit normally, reopen the launcher and enter the world again. Record each outcome separately, including the time and screenshot of any reconnect. The isolated trial on 29 November stopped during wineboot when its restricted shell could not bind the Wine server socket. That trial reached no publisher window.
