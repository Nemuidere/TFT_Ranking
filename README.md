# TFT_Ranking

![Image](preview.png)

A lightweight app for tracking TFT player rankings.\
Automatically fetches data from player profiles, updates every 15 minutes and
displays it in a local web panel with a dynamic table.

> I created this project out of the need to quickly compare stats within my friend group — might add support for tracking other games beyond TFT in the future.
 
## Features
-   Automatic profile scraping from *profiles.txt*
-   Data display in a clean Flask dashboard
-   Background stat updates
-   Chrome support (Selenium + WebDriver Manager)
## Requirements
-   Python 3.10+
-   Google Chrome (installers included in the repo)
-   Linux or Windows
## Installation
### 1. Install Google Chrome (Linux .deb)
``` bash
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt --fix-broken install
```
Windows: download and install Chrome manually from the official website.
 
------------------------------------------------------------------------
### 2. Create and activate a virtual environment
Linux:
``` bash
python3 -m venv venv
source venv/bin/activate
```
Windows:
``` bash
python -m venv venv
venv\Scripts\activate
```
------------------------------------------------------------------------
### 3. Install dependencies
``` bash
pip install -r requirements.txt
```
------------------------------------------------------------------------
### 4. Add profiles to track
In **profiles.txt**, add links to TFT profiles — one per line.
 
Example:
    https://tactics.tools/player/EUNE/Hexen
    https://tactics.tools/player/EUW/BestTFTPlayer
 
------------------------------------------------------------------------
### 5. Run the app
``` bash
python main.py
```
The dashboard will be available at:
    http://127.0.0.1:5000
Auto-updates every 15 minutes.
 
------------------------------------------------------------------------
## Repo structure
    TFT_Ranking/
    ├── README.md
    ├── google-chrome-stable_current_amd64.deb
    ├── main.py
    ├── profiles.txt
    ├── requirements.txt
    └── venv/
