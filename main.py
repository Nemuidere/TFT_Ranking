import time
import threading
import datetime
import logging
from flask import Flask, render_template_string
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.common.action_chains import ActionChains
from bs4 import BeautifulSoup
import colorlog
import re

handler = colorlog.StreamHandler()
handler.setFormatter(colorlog.ColoredFormatter(
    '[%(log_color)s%(levelname)s%(reset)s] [%(asctime)s] %(message)s',
    datefmt='%H:%M:%S',
    log_colors={
        'DEBUG': 'cyan',
        'INFO': 'green',
        'WARNING': 'yellow',
        'ERROR': 'red',
        'CRITICAL': 'red,bg_white',
    }
))
logger = colorlog.getLogger()
logger.handlers.clear()  # żeby nie dublować handlerów przy re-run
logger.addHandler(handler)
logger.setLevel(logging.INFO)


# --- KONFIGURACJA APLIKACJI ---
PROFILES_FILE = 'profiles.txt'
UPDATE_INTERVAL = 900  # 15 minut
PORT = 5000

stats_data = {
    "last_updated": "Oczekiwanie na pierwsze dane...",
    "players": []
}

app = Flask(__name__)

# --- NOWY WYGLĄD HTML (CYBERPUNK STYLE) ---
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="pl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TFT Rank Tracker</title>
    
    <!-- Fonts & Icons -->
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Poppins:wght@500;700&display=swap" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <!-- Bootstrap 5 -->
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css" rel="stylesheet">
    <!-- DataTables -->
    <link href="https://cdn.datatables.net/1.13.4/css/dataTables.bootstrap5.min.css" rel="stylesheet">

    <style>
        :root {
            --bg-dark: #0f1116;
            --card-bg: rgba(23, 25, 35, 0.75);
            --accent-gold: #c89b3c;
            --accent-blue: #0ac8b9;
            --accent-red: #ff4e50;
            --text-primary: #f0f6fc;
            --text-secondary: #8b949e;
        }
        
        thead {
            --bs-table-bg: var(--card-bg);
        }

        .table > :not(caption) > * > * {
            color: var(--text-primary)!important;
        }

        body {
            background-color: var(--bg-dark);
            background-image: radial-gradient(circle at 0% 0%, rgba(10, 200, 185, 0.1) 0%, transparent 50%), 
                              radial-gradient(circle at 100% 100%, rgba(200, 155, 60, 0.1) 0%, transparent 50%);
            color: var(--text-primary);
            font-family: 'Inter', sans-serif;
            min-height: 100vh;
            padding-bottom: 50px;
        }

        h1 {
            font-family: 'Poppins', sans-serif;
            font-weight: 700;
            background: linear-gradient(to right, #fff, #c89b3c);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin-bottom: 0.5rem;
            letter-spacing: -1px;
        }

        /* Glassmorphism Card */
        .glass-card {
            background: var(--card-bg);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 16px;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.5);
            padding: 2rem;
            margin-top: 2rem;
        }

        /* Table Styling */
        table.dataTable {
            border-collapse: separate; 
            border-spacing: 0 8px; 
            width: 99% !important;
        }

        thead th {
            color: var(--text-secondary);
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            border-bottom: 1px solid rgba(255,255,255,0.1) !important;
            padding-bottom: 15px !important;
        }

        tbody tr {
            background: rgba(255, 255, 255, 0.03);
            transition: transform 0.2s ease, box-shadow 0.2s ease;
            border-radius: 8px;
        }

        tbody tr td {
            background: transparent !important;
            color: var(--text-primary);
            vertical-align: middle;
            padding: 15px 10px !important;
            border: none !important;
        }

        /* Pierwsza i ostatnia komórka wiersza mają zaokrąglenia */
        tbody tr td:first-child { border-radius: 8px 0 0 8px; }
        tbody tr td:last-child { border-radius: 0 8px 8px 0; }

        tbody tr:hover {
            transform: scale(1.01);
            background: rgba(255, 255, 255, 0.06);
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.3);
            position: relative; 
            z-index: 2;
        }

        /* Player Name & Avatar */
        a.player-link {
            color: white;
            text-decoration: none;
            font-family: 'Poppins', sans-serif;
            font-weight: 600;
            font-size: 1.1rem;
        }
        a.player-link:hover {
            color: var(--accent-blue);
            text-shadow: 0 0 10px rgba(10, 200, 185, 0.4);
        }
        .player-tag {
            font-size: 0.9rem;
            color: #666;
            font-weight: 400;
            margin-left: 8px;
        }
        .region-badge {
            font-size: 0.7rem;
            background: rgba(10, 200, 185, 0.15);
            color: var(--accent-blue);
            padding: 3px 8px;
            border-radius: 6px;
            border: 1px solid rgba(10, 200, 185, 0.3);
            text-transform: uppercase;
            font-weight: bold;
        }

        /* Rank Images & Text */
        .rank-container {
            display: flex;
            align-items: center;
            gap: 10px;
        }
        .rank-img {
            height: 42px;
            filter: drop-shadow(0 0 5px rgba(0,0,0,0.5));
            transition: transform 0.3s;
        }
        tr:hover .rank-img {
            transform: scale(1.2) rotate(-5deg);
        }
        .rank-text {
            font-weight: 600;
            color: #f3f3f3;
        }

        /* Stat numbers */
        .stat-val {
            font-weight: 600;
            font-size: 1rem;
        }
        .stat-val.high { color: var(--accent-blue); } /* Np. wysokie Winrate */
        .stat-val.med { color: var(--accent-gold); }
        .stat-lp { 
            color: var(--accent-gold); 
            font-weight: 700; 
            font-size: 1.1em; 
            text-shadow: 0 0 15px rgba(200, 155, 60, 0.2);
        }

        /* Pulsing Status Dot */
        .status-dot {
            width: 12px;
            height: 12px;
            background-color: #00ff88;
            border-radius: 50%;
            display: inline-block;
            margin-right: 8px;
            box-shadow: 0 0 0 rgba(0, 255, 136, 0.4);
            animation: pulse 2s infinite;
        }

        @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0.7); }
            70% { box-shadow: 0 0 0 10px rgba(0, 255, 136, 0); }
            100% { box-shadow: 0 0 0 0 rgba(0, 255, 136, 0); }
        }

        /* Wchodzenie wierszy (Animation) */
        tbody tr {
            animation: slideIn 0.5s cubic-bezier(0.25, 1, 0.5, 1) backwards;
        }
        tbody tr:nth-child(1) { animation-delay: 0.05s; }
        tbody tr:nth-child(2) { animation-delay: 0.10s; }
        tbody tr:nth-child(3) { animation-delay: 0.15s; }
        tbody tr:nth-child(4) { animation-delay: 0.20s; }
        tbody tr:nth-child(5) { animation-delay: 0.25s; }
        
        @keyframes slideIn {
            from { opacity: 0; transform: translateY(20px); }
            to { opacity: 1; transform: translateY(0); }
        }

        /* Datatables Overrides */
        .dataTables_length, .dataTables_filter, .dataTables_info, .dataTables_paginate {
            color: var(--text-secondary) !important;
            margin-top: 15px;
            margin-bottom: 15px;
        }
        .dataTables_filter input, .dataTables_length select {
            background: rgba(255,255,255,0.05);
            border: 1px solid rgba(255,255,255,0.1);
            color: white;
            border-radius: 4px;
            padding: 4px 8px;
        }
        .page-link {
            background: transparent;
            border: 1px solid #444;
            color: #bbb;
        }
        .page-item.active .page-link {
            background: var(--accent-gold);
            border-color: var(--accent-gold);
            color: black;
            font-weight: bold;
        }
    </style>
</head>
<body>
    <div class="container">
        
        <!-- Header -->
        <div class="text-center pt-5 mb-3">
            <div class="d-inline-flex align-items-center mb-2">
                <div class="status-dot"></div>
                <span style="color: #00ff88; font-size: 0.9rem; font-weight: 600; letter-spacing: 1px;">LIVE UPDATE</span>
            </div>
            <h1>LEAGUE OF TACTICIANS</h1>
            <p style="color: var(--text-secondary);">Ostatnia synchronizacja: <strong style="color: var(--text-primary);">{{ data.last_updated }}</strong></p>
        </div>

        <!-- Glass Table Card -->
        <div class="glass-card">
            <div class="table-responsive">
                <table id="statsTable" class="table align-middle">
                    <thead>
                        <tr>
                            <th>Gracz</th>
                            <th>Ranga</th>
                            <th>LP</th>
                            <th>Top 4 %</th>
                            <th>Win %</th>
                            <th class="text-center">Śr. Miejsce</th>
                            <th class="text-end">Gry</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for player in data.players %}
                        <tr>
                            <td>
                                <div class="d-flex align-items-center">
                                    <div class="me-3 position-relative">
                                        <i class="fa-solid fa-user-astronaut fa-2x" style="color: #444;"></i>
                                    </div>
                                    <div>
                                        <a href="{{ player.url }}" target="_blank" class="player-link">
                                            {{ player.name }}<span class="player-tag">{{ player.tag }}</span>
                                        </a>
                                        <div class="mt-1"><span class="region-badge">{{ player.region }}</span></div>
                                    </div>
                                </div>
                            </td>
                            <td data-order="{{ player.rank_value }}">
                                <div class="rank-container">
                                    {% if player.rank_img %}
                                    <img src="{{ player.rank_img }}" class="rank-img" alt="Rank">
                                    {% endif %}
                                    <span class="rank-text">{{ player.rank_text }}</span>
                                </div>
                            </td>
                            <td data-order="{{ player.lp_value }}">
                                <span class="stat-lp">{{ player.lp }}</span>
                            </td>
                            <td data-order="{{ player.top4_value }}">
                                <span class="stat-val">{{ player.top4 }}</span>
                            </td>
                            <td data-order="{{ player.win_value }}">
                                <span class="stat-val {% if player.win_value > 19 %}med{% endif %}">
                                    {{ player.win }}
                                </span>
                            </td>
                            <td class="text-center" data-order="{{ player.avg_place_value }}">
                                <span class="badge bg-dark border border-secondary text-white" style="font-size: 0.9em;">{{ player.avg_place }}</span>
                            </td>
                            <td class="text-end" data-order="{{ player.games_value }}">
                                <span class="text-secondary">{{ player.games }}</span>
                            </td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </div>

    <!-- Scripts -->
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script src="https://cdn.datatables.net/1.13.4/js/jquery.dataTables.min.js"></script>
    <script src="https://cdn.datatables.net/1.13.4/js/dataTables.bootstrap5.min.js"></script>

    <script>
    // Initialize DataTable and sort by Rank column (index 1) descending so Challenger appears first
    $(document).ready(function() {
        $('#statsTable').DataTable({
            "order": [[1, "desc"]],
            "paging": false,        // brak paginacji
            "searching": false,     // brak search bara
            "info": false,          // brak info "wyświetlono X z Y"
            "lengthChange": false,  // brak selecta z liczbą rekordów
            "columnDefs": [
                // sortowalne: Ranga, LP, Top4, Win, Śr. miejsce, Gry
                { "orderable": true, "targets": [1,2,3,4,5,6] },
                // niesortowalne: Gracz
                { "orderable": false, "targets": [0] }
            ]
            // language można zostawić lub wyrzucić – i tak nie ma kontrolek
        });
    });
    </script>
</body>
</html>
"""

# --- FUNKCJE POMOCNICZE ---

def get_rank_value(rank_text):
    """
    Return a numeric value for rank ordering.
    Normalizes spaces/casing so 'Grand Master', 'Grandmaster', 'grand master' all work.
    Lower -> weaker rank, higher -> stronger rank (so sorting desc shows strongest first).
    """
    if not rank_text:
        return -1
    # normalize
    text = rank_text.split(' ')[0] if ' ' not in rank_text else rank_text
    simplified = ''.join(rank_text.lower().split())  # remove spaces, to lower
    order = ["unranked", "iron", "bronze", "silver", "gold", "platinum", "emerald", "diamond", "master", "grandmaster", "challenger"]
    for idx, name in enumerate(order):
        if name in simplified:
            return idx
    # fallback: try to match first token
    first = rank_text.split()[0].lower()
    if first in order:
        return order.index(first)
    return -1

def clean_number(text):
    if not text:
        return 0
    try:
        return float(text.replace('%', '').replace('LP', '').replace(',', '').strip())
    except:
        try:
            return float(''.join(ch for ch in text if (ch.isdigit() or ch == '.')))
        except:
            return 0

def prettify_rank_text(text: str) -> str:
    """
    Jeśli ranga jest w formie typu 'PlatinumII', doda spację: 'Platinum II'.
    Działa dla rzymskich numerów I, II, III, IV, V, VI, VII, VIII, IX, X.
    """
    if not text:
        return text
    s = text.strip()
    # Jeśli spacja już jest, nic nie robimy
    if " " in s:
        return s

    m = re.match(r"^(.*?)(I{1,3}|IV|V|VI|VII|VIII|IX|X)$", s)
    if m:
        left = m.group(1).rstrip()
        roman = m.group(2)
        return f"{left} {roman}"
    return s


def dismiss_overlays(driver):
    """
    Usuwa/wyłącza bannery cookies / overlaye (np. qc-cmp-cleanslate),
    które zasłaniają stronę i powodują element click intercepted.
    """
    try:
        removed = driver.execute_script("""
            let removed = 0;
            const selectors = [
                '.qc-cmp-cleanslate',
                '.qc-cmp-ui-container',
                '#qc-cmp2-container',
                '#qc-cmp2-ui',
                'div[aria-label="cookie consent"]',
                'div[role="dialog"][aria-modal="true"]'
            ];
            selectors.forEach(sel => {
                document.querySelectorAll(sel).forEach(el => {
                    // zamiast usuwać DOM, po prostu go wyłączamy
                    el.style.display = 'none';
                    el.style.visibility = 'hidden';
                    el.style.pointerEvents = 'none';
                    removed += 1;
                });
            });
            return removed;
        """)
        if removed:
            logger.info(f"[Overlay] Ukryto {removed} elementów overlay/cookies.")
        else:
            logger.debug("[Overlay] Nie znaleziono overlayów do ukrycia.")
    except Exception as e:
        logger.warning(f"[Overlay] Problem przy ukrywaniu overlayów: {e}")

def ensure_ranked_selected(driver, timeout=15):
    """
    Upewnia się, że zakładka 'Ranked' jest aktywna.
    Próbuje:
      - normalny .click()
      - ActionChains
      - bezpośrednie wywołanie React onClick / onChange przez __reactProps$ / __reactFiber$
    i za każdym razem sprawdza, czy pojawiło się Mui-selected / aria-selected=true.
    """
    end_time = time.time() + timeout
    xpath = "//button[@role='tab' and normalize-space()='Ranked']"
    attempt = 0

    while time.time() < end_time:
        attempt += 1
        buttons = driver.find_elements(By.XPATH, xpath)
        logger.info(f"[Ranked] próba {attempt}, znaleziono {len(buttons)} przycisków")

        ranked_btn = None
        for b in buttons:
            try:
                if b.is_displayed():
                    ranked_btn = b
                    break
            except Exception:
                continue

        if not ranked_btn:
            logger.warning("[Ranked] Brak widocznego przycisku Ranked (jeszcze).")
            time.sleep(1)
            continue

        aria = ranked_btn.get_attribute("aria-selected")
        css = ranked_btn.get_attribute("class") or ""
        logger.info(f"[Ranked] stan przed kliknięciem: aria={aria}, class='{css}'")

        # już aktywne – nic nie robimy
        if aria == "true" or "Mui-selected" in css:
            logger.info("[Ranked] Zakładka już aktywna.")
            return True

        # spróbuj przewinąć w kadr
        try:
            driver.execute_script(
                "arguments[0].scrollIntoView({block:'center'});", ranked_btn
            )
        except Exception:
            pass

        clicked = False
        # 1) klasyczny Selenium .click()
        try:
            ranked_btn.click()
            clicked = True
            logger.info("[Ranked] .click() OK")
        except Exception as e:
            logger.warning(f"[Ranked] .click() exception: {e} – próbuję ActionChains")
            # 2) ActionChains
            try:
                ActionChains(driver).move_to_element(ranked_btn).pause(0.05).click().perform()
                clicked = True
                logger.info("[Ranked] ActionChains click OK")
            except Exception as e2:
                logger.warning(f"[Ranked] ActionChains exception: {e2}")

        if not clicked:
            logger.info("[Ranked] Próbuję wywołać React onClick/onChange bezpośrednio...")

        # 3) React hack: __reactProps$ / __reactFiber$
        try:
            result = driver.execute_script("""
                return (function() {
                  var tabs = Array.from(document.querySelectorAll('button[role="tab"]'));
                  var ranked = tabs.find(function(b) { return b.textContent.trim() === 'Ranked'; });
                  if (!ranked) { return 'no-btn'; }
                  var msgs = [];

                  // onClick z propsów
                  var keyProps = Object.keys(ranked).find(function(k){
                    return k.indexOf('__reactProps$') === 0 || k.indexOf('__reactEventHandlers$') === 0;
                  });
                  if (keyProps) {
                    var props = ranked[keyProps];
                    if (props && typeof props.onClick === 'function') {
                      try {
                        props.onClick({
                          type: 'click',
                          target: ranked,
                          currentTarget: ranked,
                          button: 0,
                          preventDefault: function(){},
                          stopPropagation: function(){}
                        });
                        msgs.push('onClick-called');
                      } catch (e) {
                        msgs.push('onClick-error:' + e);
                      }
                    } else {
                      msgs.push('no-onClick');
                    }
                  } else {
                    msgs.push('no-reactProps');
                  }

                  // onChange z Tabs (rodzic po __reactFiber$)
                  var fiberKey = Object.keys(ranked).find(function(k){
                    return k.indexOf('__reactFiber$') === 0;
                  });
                  if (fiberKey) {
                    var inst = ranked[fiberKey];
                    if (inst && inst.memoizedProps) {
                      var tabValue = inst.memoizedProps.value;
                      var parent = inst.return;
                      while (parent) {
                        var p = parent.memoizedProps;
                        if (p && typeof p.onChange === 'function') {
                          try {
                            p.onChange({
                              type: 'click',
                              target: ranked,
                              currentTarget: ranked,
                              button: 0,
                              preventDefault: function(){},
                              stopPropagation: function(){}
                            }, tabValue);
                            msgs.push('onChange-called');
                            break;
                          } catch (e2) {
                            msgs.push('onChange-error:' + e2);
                            break;
                          }
                        }
                        parent = parent.return;
                      }
                    } else {
                      msgs.push('fiber-no-memoizedProps');
                    }
                  } else {
                    msgs.push('no-reactFiber');
                  }

                  return msgs.join('|');
                })();
            """)
            logger.info(f"[Ranked React] wynik skryptu: {result}")
        except Exception as e:
            logger.warning(f"[Ranked React] błąd skryptu: {e}")

        # daj Reactowi chwilę na re-render
        time.sleep(1.5)

        # sprawdź ponownie
        try:
            ranked_btn2 = driver.find_element(By.XPATH, xpath)
            aria2 = ranked_btn2.get_attribute("aria-selected")
            css2 = ranked_btn2.get_attribute("class") or ""
            logger.info(f"[Ranked] po próbie {attempt}: aria={aria2}, class='{css2}'")
            if aria2 == "true" or "Mui-selected" in css2:
                logger.info("[Ranked] zakładka AKTYWOWANA.")
                return True
        except Exception as e:
            logger.warning(f"[Ranked] błąd przy ponownym sprawdzaniu: {e}")

    logger.warning("[Ranked] NIE udało się aktywować zakładki Ranked w zadanym czasie.")
    return False


def get_text_safe(element, default=""):
    if element:
        return element.text.strip()
    return default

def scrape_profile(url, driver):
    logger.info(f"Analiza: {url}")
    try:
        driver.get(url)
        wait = WebDriverWait(driver, 25) 
        dismiss_overlays(driver)
        time.sleep(0.5)

        # poczekaj, aż profil się załaduje (nazwa gracza)
        try:
            WebDriverWait(driver, 20).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".PlayerName"))
            )
        except Exception as e:
            logger.warning(f"[Profile] PlayerName nie pojawił się w czasie: {e}")

        # spróbuj włączyć zakładkę Ranked (z logami i React-hackiem)
        try:
            ensure_ranked_selected(driver, timeout=15)
        except Exception as e:
            logger.warning(f"Problem z aktywowaniem zakładki Ranked: {e}")

        soup = BeautifulSoup(driver.page_source, 'lxml')

        name_container = soup.select_one('.PlayerName')
        if not name_container:
            logger.error("Pusta strona/ban (brak PlayerName).")
            return None
            
        name = name_container.contents[0].strip() if name_container.contents else "Unknown"
        tag = get_text_safe(soup.select_one('.PlayerTagLine'))
        
        region = get_text_safe(soup.select_one('.Region_Badge'), "EUNE")

        rank_elem = soup.select_one('.PlayerRank')
        rank_text_raw = get_text_safe(rank_elem, "Unranked")
        rank_text = prettify_rank_text(rank_text_raw)
        rank_img = ""
        if rank_elem:
            img_tag = rank_elem.find('img')
            if img_tag and 'src' in img_tag.attrs:
                rank_img = img_tag['src']
        
        lp_text = get_text_safe(soup.select_one('.PlayerRankLP'), "0 LP")
        
        # Default stats
        stats_map = {"Avg Place": "0", "Top 4": "0%", "Win": "0%", "Games": "0"}

        # First try to locate stats within the PlayerProfileBanner (preferred)
        banner = soup.select_one('.PlayerProfileBanner')
        stats_containers = []
        if banner:
            stats_containers = banner.select('.PlayerSetStat')
        # fallback to global search if not found under banner
        if not stats_containers:
            stats_containers = soup.select('.PlayerSetStat')

        for stat in stats_containers:
            t_elem = stat.select_one('.PlayerSetStatTitle')
            if t_elem:
                title = t_elem.text.strip()
                # Get the number specifically from banner-scoped nodes if possible, otherwise local
                val_elem = stat.select_one('.PlayerSetStatNumber')
                val = get_text_safe(val_elem)
                games_elem = stat.select_one('.PlayerSetStatGames')
                games_val = get_text_safe(games_elem)
                # Map by title content
                if "Avg Place" in title or "Average Place" in title or "Avg" in title and "Place" in title:
                    stats_map["Avg Place"] = val or stats_map["Avg Place"]
                    if games_val:
                        stats_map["Games"] = games_val
                elif "Top 4" in title or "Top 4 %" in title or "Top 4" in title:
                    stats_map["Top 4"] = val or stats_map["Top 4"]
                elif "Win" in title and "%" in (val or ""):
                    stats_map["Win"] = val or stats_map["Win"]
                # Some pages may list games separately
                if (("Games" in title) or ("Gry" in title)) and games_val:
                    stats_map["Games"] = games_val

        # # As an additional fallback, if banner existed but games still empty, try banner-level .PlayerSetStatGames direct
        # if banner and (not stats_map.get("Games") or stats_map.get("Games") == "0"):
        #     g = banner.select_one('.PlayerSetStatGames')
        #     if g and g.text.strip():
        #         stats_map["Games"] = g.text.strip()

        logger.info(f"Zaktualizowano: {name} [{rank_text} - {lp_text}]")

        return {
            "url": url,
            "name": name,
            "tag": tag,
            "region": region,
            "rank_text": rank_text,
            "rank_img": rank_img,
            "rank_value": get_rank_value(rank_text),
            "lp": lp_text,
            "lp_value": clean_number(lp_text),
            "avg_place": stats_map["Avg Place"],
            "avg_place_value": clean_number(stats_map["Avg Place"]),
            "top4": stats_map["Top 4"],
            "top4_value": clean_number(stats_map["Top 4"]),
            "win": stats_map["Win"],
            "win_value": clean_number(stats_map["Win"]),
            "games": stats_map["Games"],
            "games_value": clean_number(stats_map["Games"]),
        }


    except Exception as e:
        logger.error(f"Błąd scrapowania {url}: {e}")
        return None

def worker():
    while True:
        logger.info(f"--- START CYKLU: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')} ---")
        
        opts = Options()
        opts.add_argument("--headless=new")
        opts.add_argument("--no-sandbox")
        opts.add_argument("--disable-dev-shm-usage")
        opts.add_argument("--window-size=1920,1080")
        opts.add_argument("--log-level=3")
        opts.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

        try:
            driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=opts)
            
            fresh_data = []
            with open(PROFILES_FILE, 'r') as f:
                urls = [line.strip() for line in f if line.strip()]

            for url in urls:
                p_data = scrape_profile(url, driver)
                if p_data:
                    fresh_data.append(p_data)
            
            if fresh_data:
                stats_data['players'] = fresh_data
                stats_data['last_updated'] = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
                logger.info(f"--- Zakończono cykl. Pobranno: {len(fresh_data)} profili ---")
            
            driver.quit()
            
        except Exception as e:
            logger.critical(f"CRASH WORKERA: {e}")

        logger.info(f"Pauza na {UPDATE_INTERVAL/60} min...")
        time.sleep(UPDATE_INTERVAL)

# --- ROUTING (TU BYŁ BŁĄD) ---
@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, data=stats_data)

if __name__ == '__main__':
    t = threading.Thread(target=worker)
    t.daemon = True
    t.start()
    
    print(f"\n >> SERWER ODPALONY: http://TWOJE_IP:{PORT} \n")
    app.run(host='0.0.0.0', port=PORT, debug=False, use_reloader=False)
