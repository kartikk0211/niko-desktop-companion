# Contributing

Thanks for helping improve Niko. Small, focused changes are easiest to review.

## Before opening an issue or pull request

- Search existing issues so the same problem is not reported twice.
- Describe the Windows version, setup steps, and what happened. Include the exact error text when possible.
- Keep changes focused and explain how you checked them. Do not include private keys, chat or memory files, personal screenshots, or downloaded avatar and motion assets.
- For a pull request, describe the user-visible change and list any setup or configuration changes.

## Local development

Install Python 3.13 and `uv`, then run `uv sync` from the repository folder. If working on the desktop overlay, install Node.js LTS and run **Setup Niko Desktop.bat**. Keep local credentials in `.env`; use `.env.example` only for blank variable names.

Do not commit `.env`, generated chat data, model weights, voice recordings, VRM files, costumes, or motion files. Each asset has its own license and may not allow redistribution.
