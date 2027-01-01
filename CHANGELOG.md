# Changelog

All notable changes to this project are documented here.

## [2.0.0-dev.3-preview] - 2027-01-02

- Free opt-in preview: real folders scan-only; quarantine/restore restricted to generated synthetic fixtures.
- Journal validation and recovery bug fixes; existing focused tests retained (33/33, 8/8, 1/1).
- Windows 11 and Python 3.11/Tk required. Not a full V2 or replacement for stable v1.3.1.
- Exact public package 397,469 bytes and SHA-256 documented in README and SHA256SUMS.
## [1.3.1] - 2026-11-18

### Changed

- Prepared the project for its public open-source release.
- Replaced the dynamic `Invoke-Expression` launcher with a standard PowerShell `-File` launch.
- Added bilingual project, privacy, security and limitation documentation.
- Added the MIT License.
- Published the official GitHub Release and download instructions.

### Verified

- Successfully tested startup, scanning and normal operation on Windows 11.

### Unchanged

- Exact duplicate detection still uses file size and SHA-256.
- Every duplicate group still requires human review.
- Removed files still go to the Windows Recycle Bin.

## [1.3.0]

- Added the 33 Works brand icon.
- Added optional official LINE and support links.
- Improved action-button layout for Windows display scaling.

## [1.2.2]

- Fixed a Windows PowerShell 5.1 DataGridView `AddRange` compatibility issue.

## [1.2.1]

- Fixed a Windows PowerShell 5.1 duplicate-group argument compatibility issue.
