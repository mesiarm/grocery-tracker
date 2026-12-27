# GroceryTracker -- porovnávač cien potravín

## Cieľ projektu

Vytvoriť aplikáciu v Pythone na získavanie, porovnávanie a sledovanie
cien potravín na Slovensku. Projekt slúži zároveň na praktické učenie
Pythonu.

## Obchodné reťazce

-   Tesco
-   Lidl
-   Kaufland
-   Billa
-   COOP Jednota
-   Kraj

Prvé importy čítajú verejné akciové ponuky BILLA a Kauflandu. Pri ďalších
reťazcoch treba overiť dostupnosť cien a podmienky používania. Importy
spúšťaj s rozumnou frekvenciou.

## Funkcionalita

  Funkcia           Popis
  ----------------- --------------------------------------
  Vyhľadávanie      Vyhľadanie potraviny podľa názvu
  Porovnávanie      Porovnanie cien medzi obchodmi
  Jednotkové ceny   Prepočet na €/kg alebo €/l
  Akcie             Evidencia akciových a klubových cien
  História          Sledovanie vývoja cien
  Nákupný zoznam    Výpočet najlacnejšieho nákupu
  Notifikácie       Upozornenie na zlacnenie
  Štatistiky        Vývoj cien základných potravín

## Technológie

- Python, Django, Django ORM a migrácie
- Django Templates, HTMX, Tailwind CSS
- Django Admin – správa produktov a obchodov
- SQLite (neskôr PostgreSQL)
- Requests, BeautifulSoup, Playwright podľa potreby
- Chart.js – história cien
- Django management commands a cron – aktualizácia cien
- Django REST Framework (voliteľné REST API)
- Pytest a pytest-django

## Webové GUI

| URL | Stránka |
|---|---|
| `/` | Porovnanie cien, vyhľadávanie a filtrovanie |
| `/products/<id>/` | Porovnanie cien a graf histórie |
| `/stores/` | Obchodné reťazce |
| `/deals/` | Aktuálne akcie |
| `/shopping-list/` | Porovnanie nákupného košíka |
| `/admin/` | Django Admin |

## Štruktúra projektu

```text
grocery-tracker/
├── manage.py
├── config/
├── catalog/
├── scrapers/
├── shopping/
├── templates/
├── static/
├── tests/
├── requirements.txt
└── README.md
```

## Spustenie cez Docker vo WSL

```bash
cd ~/moje/grocery-tracker
docker compose build
docker compose run --rm web python manage.py migrate
docker compose up -d
```

Zoznam obchodov je na `http://localhost:8000/stores/` a produkty s cenami
na `http://localhost:8000/`. Produkty možno hľadať podľa názvu,
napríklad na `http://localhost:8000/?q=mlieko`.
Databáza SQLite je uložená v Docker volume `sqlite_data`, takže zostane zachovaná
aj po zastavení kontajnera príkazom `docker compose down`.

Pre prístup do administrácie vytvor používateľa príkazom
`docker compose exec web python manage.py createsuperuser` a otvor
`http://localhost:8000/admin/`.

Produkty z aktuálneho letáku BILLA načítaš príkazom:

```bash
docker compose exec web python manage.py import_billa_flyer
```

Import zo stránky letákov zistí platnosť a číslo týždňa a načíta prvých 390
produktov daného týždňa (nie všetky). Ceny len s BILLA Bonus a pri kúpe viac
kusov preskakuje.

Potraviny a drogériu z aktuálnej ponuky Kauflandu načítaš príkazom:

```bash
docker compose exec web python manage.py import_kaufland_flyer
```

Ponuky len s Kaufland Card XTRA preskakuje. Oba importy môžeš spúšťať opakovane
bez vytvárania duplikátov. Po skončení platnosti sa cena prestane zobrazovať,
preto treba import spustiť znova. Produkty medzi obchodmi sa zatiaľ nepárujú.

Bežné (nielen akciové) ceny mliečnych výrobkov z BILLA a ponuky Lidl:

```bash
docker compose exec web python manage.py import_billa_dairy
docker compose exec web python manage.py import_lidl_offers
```

Bežné ceny platia v aplikácii 7 dní od importu. Lidl zverejňuje na webe len
niekoľko ponúk potravín. Tesco automatický prístup odmieta (HTTP 403), preto
ho nesťahujeme.

Letákové ceny Tesco a Lidl podľa druhu tovaru z
[akcneletaky.sk](https://www.akcneletaky.sk/) načítaš príkazom:

```bash
docker compose exec web python manage.py import_akcneletaky
```

Ide o cudzie spracované dáta bez názvu výrobku; pri každej cene ostáva odkaz
na zdroj.

Na serveri sa všetky importy spúšťajú denne o 5:30 (čas servera) cez
[deploy/import.sh](deploy/import.sh) a `/etc/cron.d/grocery-tracker`. Výstup je
v `/var/log/grocery-import.log`.

## Databázové tabuľky

-   `stores`
-   `categories`
-   `products`
-   `store_products`
-   `price_history`
-   `shopping_lists`
-   `shopping_list_items`

## Fázy vývoja

-   [ ] Web scraping -- získavanie produktov z jedného obchodu.
-   [ ] Spracovanie dát -- názov, cena, gramáž, jednotková cena.
-   [ ] SQLite -- ukladanie produktov a cien.
-   [ ] OOP -- samostatný scraper pre každý reťazec.
-   [ ] Párovanie produktov -- rozpoznávanie rovnakých alebo podobných
    potravín.
-   [ ] Automatizácia -- každodenná aktualizácia cien.
-   [ ] Django -- modely, migrácie, views, URL a administrácia.
-   [ ] Django Templates a HTMX -- webové používateľské rozhranie.
-   [ ] AI -- inteligentné párovanie podobných produktov.

## Prvá verzia (MVP)

Začať jednoduchým scraperom v čistom Pythone a následne ho integrovať do Django. MVP bude obsahovať jeden overený obchod, SQLite, Django Admin a webový zoznam produktov.

### Prvá úloha

1.  Overiť dostupnosť produktových cien na webe vybraného reťazca.
2.  Vytvoriť virtuálne prostredie Pythonu.
3.  Získať HTML stránky a extrahovať názov, cenu a veľkosť balenia.
4.  Pridať vyhľadávanie pomocou argumentu príkazového riadka.
5.  Vytvoriť Django modely a uložiť získané údaje.
6.  Zobraziť produkty v HTML šablóne a Django Admin.

Očakávaný výstup (ilustračné ceny):

``` text
$ python main.py --search "mlieko"
Tesco | Mlieko 1,5 % | 1 l | 0,89 €
Tesco | Mlieko 3,5 % | 1 l | 1,09 €
```

## Spôsob učenia

Kód písať samostatne po menších úlohách. AI využívať na vysvetľovanie
syntaxe, rozdielov oproti PHP, kontrolu riešení a pomoc pri chybách.

## Nasadenie na server

Aplikácia beží na <https://kosik.mesiarm.sk> (Docker za nginx, projekt v
`/opt/grocery-tracker`). Nová verzia sa nasadí príkazom:

```bash
./deploy/deploy.sh
```

Ak je SSH kľúč iba vo Windows, z WSL použi Windows SSH:

```bash
SSH=/mnt/c/Windows/System32/OpenSSH/ssh.exe SSH_KEY='C:\Users\mesiarm\.ssh\id_hetzner' ./deploy/deploy.sh
```
