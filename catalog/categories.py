"""Spoločné kategórie potravín pre ponuky z rôznych obchodov."""
import re


PRODUCE = 'Ovocie a zelenina'
MEAT = 'Mäso, ryby a údeniny'
DAIRY = 'Mliečne výrobky a vajcia'
BAKERY = 'Pečivo'
FROZEN = 'Mrazené'
PANTRY = 'Trvanlivé potraviny'
SNACKS = 'Sladkosti a slané'
COFFEE = 'Káva a čaj'
DRINKS = 'Nápoje'
ALCOHOL = 'Alkohol'
DRUGSTORE = 'Drogéria a zvieratá'
OTHER = 'Ostatné'

# Poradie, v akom sa kategórie zobrazujú na stránke.
ORDER = [PRODUCE, MEAT, DAIRY, BAKERY, FROZEN, PANTRY, SNACKS, COFFEE, DRINKS, ALCOHOL,
         DRUGSTORE, OTHER]

# Skúša sa zhora nadol, preto sú špecifickejšie pravidlá prvé.
KEYWORDS = [
    (DRUGSTORE, r'šampón|zubn|sprch|mydlo|toalet|vreckovk|plien|prací|aviváž|čistič|krmivo|'
                r'deodorant|antiperspirant|nivea|dove\b'),
    (FROZEN, r'mrazen|zmrzlin|nanuk'),
    (ALCOHOL, r'\bpivo|\bvíno|vodka|whisk|\brum\b|likér|\bgin\b|slivovic|borovičk|'
              r'šumivé|prosecco|\bsekt\b'),
    (COFFEE, r'\bkáva|\bkávy|\bčaj\b|espresso|nescafé|jacobs'),
    (SNACKS, r'\bčok|torta|salonk|oblátk|orbit|mikuláš|čokol|bonbón|keks|oplát|sušienk|chips|čips|žuvač|dezert|ferrero|tyčink|'
             r'arašid|pistác|cukrík'),
    (MEAT, r'jaternic|šalát 500g|parížsk|vlašsk|hôrka|kurča|husac|uherák|křemešník|údené|kabanos|burger|luncheon|bok\b|tuniak|mäso|mäsov|šunk|salám|slanin|klobás|párk|paštét|bravč|brav\.|hovädz|kurac|'
           r'morčac|kačac|kačic|losos|tresk|\bryb|filé|steak|stehn|rezne|guláš|špekač|'
           r'panenk|bôčik|krkovič|karé|oškvar|tlačenk'),
    (DAIRY, r'hermín|vajíčk|mlieko|mliečn|\bsyr|jogurt|maslo|smotan|tvaroh|bryndz|eidam|ementál|'
            r'mozzarell|šľahač|acidko|kefír|vajcia'),
    (BAKERY, r'praclík|sendvič|wrap|baguette|bageta|chlieb|rožok|rožk|pečivo|croissant|žemľ|koláč|vianočk'),
    (DRINKS, r'minerál|limonád|džús|nektár|\bvoda\b|cola|kofola|sirup|nápoj'),
    (PRODUCE, r'[sš]alát ľad|kvety|jablk|banán|pomaranč|mandarín|citrón|paradaj|uhork|paprik|zemiak|cibuľ|'
              r'mrkv|kapust|šalát ľad|hrozno|ananás|avokád|malin|jahod'),
    (PANTRY, r'cestovin|ryža|\bmúka|cukor|\bolej|konzerv|omáčk|kečup|horčic|majonéz|'
             r'polievk|müsli|cereál|\bmed\b|džem|nátierk|korenie|strukovin|šošovic|fazuľ'),
]


def guess(name, default=OTHER):
    """Odhadne kategóriu z názvu produktu."""
    for category, pattern in KEYWORDS:
        if re.search(pattern, name, re.IGNORECASE):
            return category
    return default


def from_billa(key, name):
    """Kľúč kategórie BILLA; veľa produktov ho nemá, vtedy rozhodne názov."""
    number = int(key) if key else 0
    for first, last, category in (
        (1460, 1669, DRUGSTORE), (1670, 1689, SNACKS), (1710, 1729, COFFEE),
        (1760, 1769, SNACKS), (1800, 1809, PANTRY), (1830, 1839, SNACKS),
        (1840, 1859, ALCOHOL), (1950, 1969, DRINKS), (1990, 2299, PANTRY),
        (2430, 2579, DAIRY), (2600, 2619, PRODUCE), (2760, 2779, MEAT),
        (3042, 3042, BAKERY), (3043, 3044, SNACKS),
    ):
        if first <= number <= last:
            return category
    return guess(name)


def from_kaufland(section, name):
    code = section.split('_', 1)[0]
    if code == '07':
        return COFFEE if guess(name) == COFFEE else SNACKS
    if code == '08':
        return ALCOHOL if guess(name) == ALCOHOL else DRINKS
    return {
        '01a': PRODUCE, '01': MEAT, '02': MEAT, '03': DAIRY, '04': FROZEN, '05': MEAT,
        '06': PANTRY, '06a': BAKERY, '09': DRUGSTORE,
    }.get(code) or guess(name)
