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
