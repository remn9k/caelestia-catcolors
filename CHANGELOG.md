# Changelog

All notable changes to this project will be documented in this file.

The format is inspired by Keep a Changelog, and this project uses Semantic Versioning.

## [0.1.1] - 2026-04-08

### Changed

- Restored the saved non-dynamic scheme whenever the current scheme name is `dynamic`, without comparing the active dynamic scheme to the configured profile
- Clarified the README to reflect the new restore behavior

## [0.1.0] - 2026-04-08

### Added

- Initial public release of `caelestia-catcolors`
- Dynamic-to-static theme toggle workflow for Caelestia
- Automatic saving of the last non-dynamic scheme
- Configurable dynamic profiles stored in an XDG-friendly JSON config
- XDG-friendly state storage for the last saved scheme
- Python package metadata with console-script entry point
- MIT license, README, and basic project packaging files
