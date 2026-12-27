"""Podkategórie v rámci kategórií (napr. druhy mäsa)."""
import re

from . import categories
from .grouping import plain


OTHER = 'Ostatné'

# Pre každú kategóriu (podkategória, vzor) nad druhom tovaru, pri nezaradených
# nad názvom; oboje bez diakritiky. Vyhrá prvá zhoda, poradie v zozname je aj
# poradím na stránke, preto má každé pravidlo vlastnú prioritu (tretia položka).
RULES = {
    categories.MEAT: [
        ('Bravčové', r'brav|\bbr\.|jaternic|oskvark', 6),
        ('Hydina', r'kur[ac]|morca|kaci|kaca|husac', 5),
        ('Hovädzie a teľacie', r'hovadz|telac|biftek', 4),
        ('Mleté a na guláš', r'mlete|gulas', 1),
        ('Ryby', r'losos|ryb|tuniak|kapor|krevet|treska', 2),
        ('Údené mäso', r'\bude|\bud\.', 3),
        ('Šunka', r'sunk|prosciutto', 7),
        ('Salámy, klobásy a párky', r'salam|klobas|park|kabanos', 8),
        ('Slanina', r'slanin', 9),
        ('Hotové jedlá a nátierky', r'natierk|pastet|salat|bagety|pizza|vyprazan|luncheon', 0),
    ],
    categories.DAIRY: [
        ('Mlieko a mliečne nápoje', r'^mlieko|napoj', 2),
        ('Jogurty a dezerty', r'jogurt|dezert', 1),
        ('Syry', r'syr|mozzarell|hermel|parenic|lucina|bryndz|parmig|madeta', 4),
        ('Maslo a margaríny', r'maslo|margarin', 3),
        ('Smotana a tvaroh', r'smotana|tvaroh', 5),
        ('Vajcia', r'vajci', 6),
        ('Nátierky', r'natierk', 0),
    ],
    categories.PRODUCE: [
        ('Kvety a rastliny', r'kvet|rastlin|kytica|orchide|cemerica|sukulent|anturium|zamio', 0),
        ('Zelenina', r'zemiak|paprik|paradaj|salat|uhork|kapust|cibul|cvikla|redkv|cesnak', 1),
        ('Ovocie', r'ananas|banan|jablk|pomaranc|mandarin|citron|hrozno|mango|lici|malin|cucorie'
                   r'|pomelo|avokado|kiwi|cernic|limet|hrusk', 2),
    ],
    categories.BAKERY: [
        ('Chlieb', r'chlieb|veka', 0),
        ('Rožky a bagety', r'rozk|baget|kaiser', 1),
        ('Sladké pečivo', r'sisk|donut|croissant|vianock|kolac|tasticka|tycinka', 2),
        ('Slané pečivo', r'pizza|pagac', 3),
    ],
    categories.SNACKS: [
        ('Čokolády a bonboniéry', r'cokol|bonbonier|pralink|kinder|podkovic', 0),
        ('Keksy a koláče', r'keks|oblat|torty|kolac|croissant', 1),
        ('Cukríky a žuvačky', r'cukrik|zuvack', 2),
        ('Slané', r'chips|slane|lupienk|pistac|arasid', 3),
        ('Džemy a nátierky', r'dzem|natierk|slivky', 4),
    ],
    categories.PANTRY: [
        ('Ryža, cestoviny a cereálie', r'ryza|cestovin|musli|cereali|spagety', 0),
        ('Oleje', r'olej', 1),
        ('Konzervy a nátierky', r'konzerv|natierk|hrasok|fazula|losos|polievk', 2),
        ('Cukor, soľ a dochucovadlá', r'cukor|\bsol\b|chren|med\b|mak|orech|kecup|vegeta|sirup', 3),
    ],
    categories.COFFEE: [
        ('Káva', r'kava', 0),
        ('Čaj', r'\bcaj', 1),
    ],
    categories.DRINKS: [
        ('Alkoholické', r'destilat|pivo|radler|sumive vino|alkoholicky|aperitiv', 0),
        ('Voda a limonády', r'mineraln|limonad|sirup|dzus|caj', 1),
        ('Energetické', r'energetick', 2),
    ],
    categories.ALCOHOL: [
        ('Pivo', r'pivo|radler', 0),
        ('Šumivé víno', r'sumive', 1),
        ('Víno', r'vino', 2),
        ('Destiláty a likéry', r'vodka|whisk|destilat|liker', 3),
    ],
    categories.DRUGSTORE: [
        ('Starostlivosť o telo', r'sprch|dezodorant|telov|pletov|nivea|labello|pantene|balzam', 2),
        ('Zuby', r'zub|ustne|elmex|blend', 0),
        ('Hygiena a papier', r'vlozk|toalet|vreckovk|utierk', 1),
        ('Domácnosť', r'pranie|praci|avivaz|jar |vanish|sanytol', 3),
        ('Deti a zvieratá', r'plienk|pampers|gerber|hami|macky|psa\b', 4),
    ],
}


def subcategory(category_name, label, name):
    """Podkategória položky; None, ak kategória podkategórie nemá."""
    rules = RULES.get(category_name)
    if rules is None:
        return None
    text = ' '.join(plain(label or name).split())
    for title, pattern, _ in sorted(rules, key=lambda rule: rule[2]):
        if re.search(pattern, text):
            return title
    return OTHER


def order(category_name):
    return [title for title, _, _ in RULES.get(category_name, [])] + [OTHER]
