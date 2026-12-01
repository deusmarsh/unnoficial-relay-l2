# macOS system fonts in the PURPLE Wine prefix

On December 1, 2026, a 32-bit .NET Framework WPF probe in the Japanese PURPLE test prefix formatted text using the ja-JP culture. It read the selected font URI and glyph indices from each GlyphRunDrawing. The URIs resolved through Wine's Z: drive to files under /System/Library/Fonts on the Mac.

| Requested family | Sample | Resolved macOS font | Glyph indices |
| --- | --- | --- | --- |
| Global User Interface | ゲーム | Arial Unicode | 4751, 4825, 4797 |
| Global User Interface | 開始 | Arial Italic | 0, 0 |
| Global User Interface | 準備中 | Arial Italic | 0, 0, 0 |
| Hiragino Sans W3 (explicit control) | 開始 | Hiragino Sans W3 | 1417, 2205 |
| Hiragino Sans W3 (explicit control) | 準備中 | Hiragino Sans W3 | 2410, 3467, 2980 |

The probe confirmed that WPF could read the host fonts in this Wine configuration. Automatic fallback produced missing glyphs for the two kanji samples even though an installed family covered them. The explicit family selection was a measurement in the probe. Actual font selection by individual launcher controls and other rendering engines was outside this test.

## Automatic fallback trial in the Japanese test prefix

Core Text selected the private family `.AppleJapaneseFont`. WPF did not enumerate that name. The trial resolved the underlying Core Graphics PostScript face to an installed macOS font collection and selected a public family from that collection. On this Mac the result was Hiragino Sans W4. The trial appended the resolved family to Japanese kanji entries in the two prefix-local WPF Global User Interface maps.

A fresh WPF probe requesting either PURPLE's Pretendard resource or Global User Interface then resolved 開始 and 準備中 to the macOS W4 collection. The measured glyph IDs were 1417, 2205 and 2410, 3467, 2980 respectively. All five had previously been zero. ゲーム continued to use Arial Unicode. This verifies fallback in the standalone probe. The first restarted launcher still displayed missing glyphs.

## Launcher verification

The final Japanese trial extended the selected host family to the language-neutral kanji mappings as well as the Japanese mappings and restored Wine Retina mode with 192 DPI. After restart the user confirmed the desired control size and sharp text. The download window visibly rendered 自分のゲーム, 一時停止, アップデート中 and ファイル適用中. Both settings changed in the final run, so their individual effects were not isolated. Other launchers were outside this trial.
