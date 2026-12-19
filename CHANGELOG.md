# Changelog

## v0.3.0 - 2026-12-19

### Bug fixes

- Use public pytest APIs for migration logs and verbosity, and load config once [[cf33d81](https://github.com/NRWLDev/pytest-pogo/commit/cf33d81e49069f192b092687adbbb7b80ed8829e)]
- Declare a session event loop scope on the pogo_engine fixture [#16](https://github.com/NRWLDev/pytest-pogo/issues/16) [[3982adb](https://github.com/NRWLDev/pytest-pogo/commit/3982adb04509a68b9a3d439745761611c7736e5c)]

### Features and Improvements

- Apply plugin migrations and allow overriding the test connection [[223b3ee](https://github.com/NRWLDev/pytest-pogo/commit/223b3ee415323d76101a2eb60bdabeafd0f0168a)]
- **Breaking** Drop support for Python 3.10 [[b18b784](https://github.com/NRWLDev/pytest-pogo/commit/b18b784dd2505f37e978cd136ff5f1e731a16e20)]

### Miscellaneous

- Move to a src layout, measure coverage with coverage run and document xdist [[11db754](https://github.com/NRWLDev/pytest-pogo/commit/11db754ec637869205d4b737e02e05c1f4658658)]
- Exclude CHANGELOG.md from typos [[265f6d8](https://github.com/NRWLDev/pytest-pogo/commit/265f6d8d7e68b4a26145dd8d30ab92a801784012)]
- Refresh uv.lock dependencies and add Dependabot [[86f6cc3](https://github.com/NRWLDev/pytest-pogo/commit/86f6cc3502d5600dd8ceea75b1f647697fc3dcf5)]
- Bump the package version in uv.lock on release [[4835822](https://github.com/NRWLDev/pytest-pogo/commit/48358222bb28723d1c8c8784ac204cad299c67c3)]
- Drop redundant ruff ignores [[37daba0](https://github.com/NRWLDev/pytest-pogo/commit/37daba03381be76023a6b77a679010def9642805)]
- Align ruff versions and drop preview formatting [[1630ab9](https://github.com/NRWLDev/pytest-pogo/commit/1630ab9c8554d2d161944af6389fb99bbaaf30d7)]
- Migrate changelog generation from changelog-gen to git-cliff [[2a6f7d2](https://github.com/NRWLDev/pytest-pogo/commit/2a6f7d212e8ce3e6d77603184c7f1a658b35cf6c)]
- Drop obsolete version key from test compose file [[88e33e4](https://github.com/NRWLDev/pytest-pogo/commit/88e33e4373e8e5f3319eaa9712a949ca1410d7ba)]
- Move dev dependencies to a dependency group [[3f07377](https://github.com/NRWLDev/pytest-pogo/commit/3f073773bc60f9416b5eb8efff9f36c019333bad)]
- Migrate from pre-commit to prek [[390bb96](https://github.com/NRWLDev/pytest-pogo/commit/390bb9613c301cf18e25f3a96845bd413247c9fa)]
- Upgrade ty to 1.x and use the astral ty pre-commit hook [[a086e58](https://github.com/NRWLDev/pytest-pogo/commit/a086e58ee8ccf64415f972b6f671f5f74e56f66d)]
- Drop macOS from most test matrices and cancel superseded runs [[b389e00](https://github.com/NRWLDev/pytest-pogo/commit/b389e007d4c35182d0bb7d6ed8c151568c2ea4e0)]
- Set up Python 3.10 instead of 3.9 in workflows [[fcd5167](https://github.com/NRWLDev/pytest-pogo/commit/fcd5167143bb17427c89b4065461f10258a330e6)]
- Add ty pre-commit [[0213398](https://github.com/NRWLDev/pytest-pogo/commit/0213398736994a983368a5cbaf9e033e1dc5b9c8)]
- Add py3.14 support to pipelines and run type checking. [[bc31083](https://github.com/NRWLDev/pytest-pogo/commit/bc310837e753061a27d6fe922170783b1aa62b82)]

## v0.2.1 - 2026-01-20

### Bug fixes

- Fix python 313 dependencies [[ed1e40c](https://github.com/NRWLDev/pytest-pogo/commit/ed1e40cf18425841d9ab4317927314ed1848a0a0)]

## v0.2.0 - 2026-01-20

### Bug fixes

- **Breaking** Support schemas in migration configuration, drop python 3.9 [[8d8e029](https://github.com/NRWLDev/pytest-pogo/commit/8d8e029a28fa7e460c205c1e57226a3d344de714)]

## v0.1.1 - 2025-05-05

### Bug fixes

- Ensure urls render in pypi. [[dd2d677](https://github.com/NRWLDev/pytest-pogo/commit/dd2d677acb3232c5b361eca26780c691aa9a3396)]

## v0.1.0 - 2024-09-09

### Miscellaneous

- Migrate from poetry to uv for dependency and build management [[b71e868](https://github.com/NRWLDev/pytest-pogo/commit/b71e868de960948865ffeb254434c8374c167071)]
- Update changelog-gen and related configuration. [[aec994b](https://github.com/NRWLDev/pytest-pogo/commit/aec994bb4f917dabe45d6296398aabcf3b7b2959)]

## v0.0.4 - 2024-05-22

### Bug fixes

- Use pytests -v flag rather than a duplicate fixture to expose more verbose logs [[a3ac9ea](https://github.com/NRWLDev/pytest-pogo/commit/a3ac9ea8026221ba8a837c4df004e85e4855a855)]

## v0.0.3 - 2024-05-22

### Features and Improvements

- Quiet down logs in pogo_engine fixture, and introduce pogo_engine_verbose with apply/rollback logs. [[2ba1fdf](https://github.com/NRWLDev/pytest-pogo/commit/2ba1fdffce2803c5a724cb0c10028728e690d428)]

## v0.0.2 - 2024-03-11

### Features and Improvements

- Add `pogo_config` fixture. [[1178f9d](https://github.com/NRWLDev/pytest-pogo/commit/1178f9dfaadaa65b10b7aa6c4306ca777c971ce5)]

## v0.0.1 - 2024-03-10

### Features and Improvements

- Add pogo_engine fixture to auto manage migrations in test session [[6b5e62e](https://github.com/NRWLDev/pytest-pogo/commit/6b5e62eae8b92633075db481478a592774c5d6b7)]
