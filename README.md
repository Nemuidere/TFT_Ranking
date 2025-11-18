# TFT_Ranking

![Image](preview.png)

Lekka aplikacja do śledzenia rankingów graczy TFT.\
Automatycznie pobiera dane z profili, aktualizuje je co 15 minut i
wyświetla w lokalnym panelu webowym z dynamiczną tabelą.

## Funkcje

-   Automatyczne scrapowanie profili z *profiles.txt*
-   Wyświetlanie danych w eleganckim dashboardzie Flask
-   Aktualizacja statystyk w tle
-   Obsługa Chrome (Selenium + WebDriver Manager)

## Wymagania

-   Python 3.10+
-   Google Chrome (pliki instalacyjne w repo)
-   System Linux lub Windows

## Instalacja

### 1. Zainstaluj Google Chrome (Linux .deb)

``` bash
sudo dpkg -i google-chrome-stable_current_amd64.deb
sudo apt --fix-broken install
```

Windows: pobierz i zainstaluj Chrome ręcznie z oficjalnej strony.

------------------------------------------------------------------------

### 2. Utwórz i aktywuj środowisko wirtualne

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

### 3. Zainstaluj wymagania

``` bash
pip install -r requirements.txt
```

------------------------------------------------------------------------

### 4. Dodaj profile do śledzenia

W pliku **profiles.txt** dodaj linki do profili TFT --- po jednym w
linii.

Przykład:

    https://tactics.tools/player/EUNE/Hexen
    https://tactics.tools/player/EUW/BestTFTPlayer

------------------------------------------------------------------------

### 5. Uruchom aplikację

``` bash
python main.py
```

Dashboard pojawi się pod:

    http://127.0.0.1:5000

Automatyczna aktualizacja co 15 minut.

------------------------------------------------------------------------

## Struktura repo

    TFT_Ranking/
    ├── README.md
    ├── google-chrome-stable_current_amd64.deb
    ├── main.py
    ├── profiles.txt
    ├── requirements.txt
    └── venv/

