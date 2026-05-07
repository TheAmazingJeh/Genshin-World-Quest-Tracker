# Genshin World Quest Tracker

A simple Tkinter desktop tool for tracking Genshin Impact world quests.

## Features

- Browse world quests by **region** and **series**
- Mark individual quests complete or incomplete
- Open the selected quest's wiki page on **Fandom**
- Download the latest world quest data from Fandom when needed

## Installation

1. Clone or download the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Run the application:

```bash
python main.py
```

## Notes

- The app stores runtime data in the `data/` folder and configuration in `config.json` next to `main.py`.
- If the app starts without quest data, it will prompt to download it automatically.

## Credits

- Quest information sourced from [Genshin Impact Fandom](https://genshin-impact.fandom.com/wiki/Genshin_Impact)
- Original game created by [Hoyoverse](https://www.hoyoverse.com/)

## Contributing

Pull requests and bug reports are welcome.
