"""Zoskupenie produktov podľa druhu (bez ohľadu na značku) a jednotkové ceny."""
import re
import unicodedata
from decimal import ROUND_HALF_UP, Decimal


# (druh, vzor nad názvom bez diakritiky). Skúša sa zhora, vyhrá prvá zhoda,
# preto sú užšie druhy vyššie. Čo nesadne nikam, ostáva samostatne.
TYPES = [
    # hotové jedlá a výrobky, ktoré by inak spadli pod svoju hlavnú surovinu
    ('Bagety a sendviče plnené', r'(sunkov|debrecin|bistro|tuniakov).*(baget|sendvic)|hot ?dog|wrap'),
    ('Pizza a pinsa', r'pizza|pinsa|piccolinis'),
    ('Orechové nátierky', r'nugeta'),
    ('Nátierky a paštéty', r'sl\.nat\.|natierk|pastet|pecenovka|majka|svacinka|hame.*(pasta|krem)'),
    ('Lahôdkové šaláty', r'(parizsky|vlassky|vajickovy) salat|coleslaw|kapustovy sal'),
    ('Hranolčeky', r'hranolcek'),
    ('Vyprážané a hotové mäsové výrobky', r'vysmaz|strips|burger|cordon|gulocky|porcovany|vo vlast'),
    # mäso
    ('Mleté mäso', r'mlete (maso|m)'),
    ('Mäso na guláš', r'gulas'),
    ('Bravčové karé', r'kare(?!.*tofu)(?!.*uden)(?<!udena lahodka z kare)'),
    ('Bravčové stehno a rezne', r'brav.*(stehno|rezne)'),
    ('Bravčové plece', r'brav.*plece'),
    ('Bravčová panenka', r'(?<!plnena )panenka(?!.*uden)'),
    ('Kuracie prsia a rezne', r'kur.*(prsia|rezne)'),
    ('Kuracie stehná', r'kur.*(stehn|stvrt)'),
    ('Celé kurča', r'kurca'),
    ('Morčacie mäso', r'morcac.*(prsia|stehno)'),
    ('Hovädzie mäso', r'hovadz.*(stehno|steak|svieckov)'),
    ('Kačica a hus', r'(kacic|kacac|husac)(?!.*pecen)'),
    ('Losos', r'losos'),
    # údeniny
    ('Slanina a bok', r'slanin|cesnakovy bok|udeny bok'),
    ('Párky', r'park[yi]\b'),
    ('Klobásy', r'klobas|kabanos'),
    ('Salámy', r'salam(?!ovy syr)(?!ou)|uherak|kremesnik'),
    ('Šunka', r'sunk'),
    ('Jaternice', r'jaternic'),
    # mliečne
    ('Rastlinné nápoje', r'alpro.*napoj'),
    ('Mliečne dezerty', r'pribinacek|zott monte|muller riso|danone fantasia|rajo mnam'),
    ('Jogurtové a zakysané nápoje', r'acidko|actimel|activia|kefir|zakysanka|mullermilch'),
    ('Tavené a roztierateľné syry', r'taven|karick|syrokrem|bambino'),
    ('Hermelín', r'hermel|hermin|encian|plesnivec'),
    ('Parenica a oštiepok', r'parenic|ostiepok'),
    ('Čerstvé a krémové syry', r'cerstvy syr|cottage|mascarpone|rondele'),
    ('Mozzarella', r'mozzarell'),
    ('Tvrdé a polotvrdé syry', r'eidam|leerdammer|tekovsk|chilli syr|cisarsky syr|niva'),
    ('Jogurty', r'jogurt|jog\.|jogobella|lipanek|olmici'),
    ('Vajcia', r'\bvajcia\b'),
    ('Margaríny', r'margarin|^flora|palmarin|^hera\b'),
    ('Maslo', r'^(?!.*telov).*\bmaslo\b'),
    ('Smotana', r'smotana(?!.*jogurt)'),
    ('Tvaroh a tvarohové dezerty', r'tvaroh(?!-)(?!.*tasticka)|termix'),
    ('Telové mlieka', r'telove mlieko'),
    ('Mlieko', r'mlieko(?!.*(zakys|ryz))'),
    # pečivo
    ('Chlieb', r'chlieb'),
    ('Bagety', r'baget'),
    ('Rožky a kaiserky', r'kaizerk|rozok'),
    ('Šišky a donuty', r'sisk|donut'),
    ('Croissanty', r'croissant'),
    ('Vianočky a koláče', r'vianock|kolac|rolada|praclikova|makovy|orechovy 200'),
    ('Torty', r'torta'),
    # trvanlivé
    ('Ryža', r'\bryza\b'),
    ('Olivový olej', r'oliv.*olej|olivovy'),
    ('Rastlinný olej', r'olej(?!i)'),
    ('Cukor', r'^(?!.*orech)(?!.*mak ).*\bcukor\b'),
    ('Soľ', r'\bsol\b(?!.*arasid)(?!.*pistac)'),
    ('Müsli a cereálie', r'musli|cereali'),
    ('Ryby v konzerve', r'tuniak|sled|makrel|treska|zavinac|losos nepr'),
    ('Džemy', r'dzem'),
    ('Polievky', r'polievka'),
    # sladkosti
    ('Bonboniéry a pralinky', r'merci|lindor|rocher|toffifee|lindt dezert|salonk'),
    ('Čokolády', r'lindt excellence|^(?!.*(tycink|oblat|sviec|podkovic)).*cokolada(?!.*(donut|poliat))'),
    ('Cukríky', r'cukrik'),
    ('Žuvačky', r'orbit|zuvack'),
    ('Keksy a oblátky', r'oblatk|bebe|piskot|pernik|3bit'),
    ('Chipsy a slané', r'chips|ciemiack|zemiacik|pringles'),
    ('Kinder a figúrky', r'kinder|mikulas|cokoview|z ml\.coko'),
    # káva, čaj
    ('Instantná káva', r'inst\.kava|nescafe'),
    ('Mletá káva', r'mleta kava|gusto.*\bml\.|popradska kava'),
    ('Zrnková káva', r'zrnkova'),
    ('Čaj', r'\bcaj\b(?!ovy)|earl grey|yellow label'),
    # alkohol a nápoje
    ('Pivo', r'pivo|leziak'),
    ('Radler', r'radler'),
    ('Šumivé víno', r'sumive vino|sekt|frizzante|sampanske|hubert'),
    ('Whisky', r'whisk'),
    ('Vodka', r'vodka'),
    ('Destiláty a likéry', r'slivovic|slivka|becherovka|jagermeister|\brum\b|\bgin\b|tequila|brandy|liehovina'),
    ('Víno', r'vino\b|topolcianky(?!.*frizz)'),
    ('Minerálne vody', r'mineralna'),
    ('Energetické nápoje', r'energetick'),
    ('Limonády a nápoje', r'coca-cola|vinea|fuzetea|k-classic napoj|sytenny caj|syteny cajovy'),
    ('Sirupy', r'sirup(?!.*cakank)'),
    ('Džúsy', r'stava'),
    # ovocie a zelenina
    ('Banány', r'^banan'),
    ('Jablká', r'jablk(?!.*(granat|naplno))(?<!granatove jablk)'),
    ('Pomaranče', r'^pomaranc'),
    ('Mandarínky', r'mandarin'),
    ('Citróny', r'citrony'),
    ('Hrozno', r'hrozno(?!.*napoj)'),
    ('Baby ananás', r'^ananas baby'),
    ('Ananás', r'^ananas'),
    ('Zemiaky', r'^(?!.*sladk).*zemiaky'),
    ('Paradajky', r'^paradajky'),
    ('Paprika', r'^paprika|kapia'),
    ('Mango', r'^mango'),
    ('Šalát ľadový', r'salat ladovy'),
    # drogéria
    ('Hygienické vložky', r'always'),
    ('Plienky', r'pampers premium'),
    ('Zubné pasty', r'zubna pasta|elmex (50|75)ml'),
    ('Ústne vody', r'ustna voda'),
    ('Sprchové gély', r'\bsg\b|sprchov'),
    ('Pleťové krémy', r'nivea.*krem|pletovy krem'),
    ('Dezodoranty', r'deo |dezodorant'),
    ('Toaletný papier', r'toaletny|\btp\b'),
    ('Vreckovky', r'vreck'),
    ('Pranie', r'praci|avivaz'),
]

# Ceny z letákov bez názvu výrobku nesú druh priamo v názve.
LEAFLET_MARKER = ' – z akcneletaky.sk, cena za '

UNITS = {'g': ('kg', 1000), 'kg': ('kg', 1), 'ml': ('l', 1000), 'l': ('l', 1),
         'ks': ('ks', 1), 'kus': ('ks', 1), 'kusov': ('ks', 1)}
QUANTITY_PATTERN = re.compile(
    r'(?:(\d+)x)?(\d+(?:,\d+)?)(?:-\d+(?:,\d+)?)?(kg|g|ml|l|kusov|kus|ks)(?![a-z])'
)


def plain(text):
    decomposed = unicodedata.normalize('NFKD', text.lower())
    return ''.join(char for char in decomposed if not unicodedata.combining(char))


def product_type(name):
    if LEAFLET_MARKER in name:
        return name.split(LEAFLET_MARKER)[0]
    text = ' '.join(plain(name).split())
    return next((label for label, pattern in TYPES if re.search(pattern, text)), None)


def quantity(package_size):
    """Z '1 000 g', '6 x 0,2 l' či 'cena za 100 g' spraví (množstvo, 'kg'|'l'|'ks').

    Pri rozsahu ('105 - 109 g') berie nižšiu hodnotu.
    """
    text = plain(package_size).replace('cena za', '').replace(' ', '')
    match = QUANTITY_PATTERN.match(text)
    if match is None:
        return None
    unit, divisor = UNITS[match[3]]
    amount = int(match[1] or 1) * Decimal(match[2].replace(',', '.')) / divisor
    return (amount, unit) if amount else None


def unit_price(price, package_size, name=''):
    """Cena za kg, liter alebo kus a jednotka; (None, None), ak množstvo nepoznáme."""
    size = quantity(package_size)
    if size is None:
        return None, None
    amount, unit = size
    # Polovica ananásu či melóna sa predáva ako "1 ks".
    if unit == 'ks' and re.search(r'polovica|polka|\b1/2\b', plain(name)):
        amount /= 2
    return (price / amount).quantize(Decimal('0.01'), ROUND_HALF_UP), unit


def group_products(products):
    """Zoskupí produkty s atribútom offers podľa druhu a jednotky.

    Vráti zoznam dvojíc (druh alebo None, produkty).
    """
    groups = {}
    for product in products:
        label = product_type(product.name)
        unit = unit_price(product.offers[0].price, product.offers[0].package_size)[1]
        key = (label, unit) if label and unit else (None, product.pk)
        groups.setdefault(key, []).append(product)
    return [(label, members) for (label, _), members in groups.items()]
