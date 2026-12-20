# Mantra Craft Launcher (fork)

Mantra Craft Launcher is based on ArtCraft Launcher by the ArtCraft team (github.com/storytold/craft-launcher),
MIT OR Apache-2.0. The ArtCraft name and marks are ArtCraft's (docs/brand/LICENSE-brand.txt); this fork replaces them
as that licence asks: the files under docs/brand/, assets/logo-parts/ and assets/app-icon/ here are our own orange
Greek alpha, drawn from Inter (SIL OFL 1.1), not ArtCraft's marks.

The whole fork is ONE commit on top of upstream: the name (crates/core/src/catalog.rs `LAUNCHER_NAME`), the
launcher's own update repo (`LAUNCHER_REPO`, read from GitHub, never from the ArtCraft feed), the bundle id
`ai.mantra.craft-launcher`, its own instance ports 47423/47424 and settings folder `Mantra Craft Launcher` (so it runs beside
the original; Marko 20.12.2026: the two closed each other), the brand files, and `.github/workflows/mantra-release.yml`. The Craft apps' catalogue and
update feed are ArtCraft's, unchanged.

- Redraw the icon: `packaging/mantra/make_icons.sh 300 500` (master weight, small-size and menu-bar weight;
  Marko picked 300 / 500 on 20.12.2026; thicker: `make_icons.sh 400 500`).
- Release: `mantra-release.yml` runs daily; when storytold publishes a new release tag it applies this commit to that
  tag, builds an ad-hoc-signed universal DMG on macOS and releases it here under the same tag. A conflict opens an issue.
