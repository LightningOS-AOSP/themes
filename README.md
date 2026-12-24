# LightningOS themes

UI styles and wallpapers for the Theme Store in LightningOS. Everything here is drawn by
LightningOS and released under Apache-2.0.

## Layout

- `themes/<id>/theme.json` names the theme and gives its type and version
- `themes/<id>/{android,systemui,settings}/res` holds the overlay resources of a UI style
- `themes/<id>/wallpaper.jpg` and `preview.jpg` are written by `tools/walls.py`
- `looks.json` pairs a style with a wallpaper

## Release

    AAPT2=... ZIPALIGN=... APKSIGNER=apksigner.jar JAVA=java ANDROID_JAR=android.jar \
        tools/build.py

The script writes `dist/`. Upload every file in it to one GitHub release and mark it as the
latest. The phone reads `index.json` and `index.sig` from that release.

- The signing keys stay outside the repository, in `~/.lightning-keys` (`KEYS` overrides it)
- Raise `version` in `theme.json` when a theme changes
- The index expires after 400 days, so publish a new release before then
- A style may only set colors, sizes, drawables and font family names
