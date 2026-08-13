"""
Domain knowledge for Nepal protest news: place coordinates, political parties,
protest-type and violence lexicons, and the protest keyword list used by the
classifier.

Keeping this in one editable module (rather than scattered regexes) means the
whole system's "understanding" of Nepal protests can be tuned in one place, and
new terms/locations are a one-line change - satisfying the "easy to extend"
requirement. Terms cover English plus common Romanized-Nepali forms (bandh,
chakkajam, andolan, dharna) because Nepali outlets mix scripts.
"""

# --- locations: name -> (latitude, longitude) --------------------------------
# Ordered longest-first at match time so "Kathmandu Valley" beats "Kathmandu".
NEPAL_LOCATIONS = {
    "Maitighar": (27.6939, 85.3206),
    "Maitighar Mandala": (27.6939, 85.3206),
    "Baluwatar": (27.7213, 85.3283),
    "Singha Durbar": (27.6952, 85.3210),
    "New Baneshwor": (27.6893, 85.3370),
    "Baneshwor": (27.6893, 85.3370),
    "Ratna Park": (27.7045, 85.3145),
    "Basantapur": (27.7043, 85.3070),
    "Kathmandu Valley": (27.7100, 85.3200),
    "Kathmandu": (27.7172, 85.3240),
    "Lalitpur": (27.6644, 85.3188),
    "Patan": (27.6667, 85.3247),
    "Bhaktapur": (27.6710, 85.4298),
    "Pokhara": (28.2096, 83.9856),
    "Biratnagar": (26.4525, 87.2718),
    "Birgunj": (27.0104, 84.8770),
    "Butwal": (27.7006, 83.4485),
    "Bharatpur": (27.6768, 84.4368),
    "Chitwan": (27.5291, 84.3542),
    "Dharan": (26.8065, 87.2846),
    "Dhangadhi": (28.6833, 80.6000),
    "Nepalgunj": (28.0500, 81.6167),
    "Janakpur": (26.7288, 85.9266),
    "Hetauda": (27.4287, 85.0322),
    "Itahari": (26.6646, 87.2718),
    "Damak": (26.6600, 87.7000),
    "Gorkha": (28.0000, 84.6333),
    "Surkhet": (28.6000, 81.6167),
    "Bardiya": (28.3000, 81.4333),
    "Kailali": (28.8333, 80.9167),
    "Jhapa": (26.6300, 87.9000),
    "Morang": (26.6667, 87.4667),
    "Rupandehi": (27.6300, 83.4500),
    "Kaski": (28.2500, 84.0000),
    "Sunsari": (26.6167, 87.1667),
    "Nepal": (28.3949, 84.1240),  # country centroid, fallback for the map
}

# --- political parties / groups (canonical name : aliases) -------------------
POLITICAL_PARTIES = {
    "Nepali Congress": ["nepali congress", "congress party", " nc "],
    "CPN-UML": ["cpn-uml", "cpn uml", " uml ", "unified marxist"],
    "CPN (Maoist Centre)": ["maoist centre", "maoist center", "cpn maoist", "prachanda"],
    "CPN (Unified Socialist)": ["unified socialist"],
    "Rastriya Swatantra Party": ["rastriya swatantra", " rsp ", "swatantra party"],
    "Rastriya Prajatantra Party": ["rastriya prajatantra", " rpp ", "prajatantra party"],
    "Janata Samajwadi Party": ["janata samajwadi", " jsp "],
    "Loktantrik Samajwadi Party": ["loktantrik samajwadi"],
    "Nepal Student Union": ["nepal student union", "nsu"],
    "ANNFSU": ["annfsu", "all nepal national free students"],
    "Royalist / Pro-monarchy": ["pro-monarchy", "pro monarchy", "royalist",
                                 "raprajaki", "durbar", "restore monarchy",
                                 "hindu state", "gyanendra"],
}

# --- protest types: canonical -> trigger terms -------------------------------
PROTEST_TYPES = {
    "strike": ["strike", "bandh", "banda", "shutdown", "general strike"],
    "blockade": ["blockade", "chakkajam", "chakka jam", "road block", "roadblock",
                 "border blockade", "highway obstruction"],
    "rally": ["rally", "mass meeting", "public gathering", "corner meeting"],
    "march": ["march", "rally march", "procession", "foot march", "padyatra"],
    "sit-in": ["sit-in", "sit in", "dharna", "relay hunger", "hunger strike",
               "fast-unto-death", "gherao"],
    "demonstration": ["demonstration", "protest", "andolan", "agitation",
                      "pradarshan", "vigil", "picket"],
}

# --- violence lexicon --------------------------------------------------------
VIOLENCE_TERMS = {
    "violent": ["clash", "clashes", "violence", "vandal", "arson", "torched",
                "set on fire", "gunfire", "opened fire", "killed", "dead",
                "casualt", "riot", "attack", "stone-pelting", "stone pelting",
                "curfew", "gunshot"],
    "minor": ["teargas", "tear gas", "baton", "lathi", "water cannon",
              "scuffle", "detained", "arrested", "injured", "clash averted",
              "pushed back", "dispersed", "manhandl"],
    "peaceful": ["peaceful", "peacefully", "candlelight", "silent", "orderly",
                 "chanting slogans", "carrying placards", "sit peacefully"],
}

# --- protest keyword list feeding the lexicon classifier ---------------------
# Weighted: strong terms are near-unambiguous protest signals; weak terms nudge.
PROTEST_KEYWORDS_STRONG = [
    "protest", "protesters", "demonstration", "demonstrators", "rally",
    "bandh", "banda", "chakkajam", "chakka jam", "andolan", "agitation",
    "strike", "sit-in", "dharna", "gherao", "blockade", "picket",
    "hunger strike", "clashed with police", "anti-government", "uprising",
    "took to the streets", "staged a protest", "burnt tyres", "burned tyres",
    "riot", "unrest", "curfew imposed", "padyatra", "pradarshan",
]
PROTEST_KEYWORDS_WEAK = [
    "slogans", "placards", "effigy", "burnt effigy", "demand", "demanded",
    "activists", "agitating", "obstructed", "disrupt", "shut down",
    "students", "union", "movement", "march", "boycott", "grievance",
    "teargas", "baton charge", "arrested", "detained", "vandalised",
]

# Words that flip a false positive: sports/market/economy "rally", etc.
NEGATIVE_CONTEXT = [
    "stock", "share market", "sensex", "nepse", "cricket", "football",
    "match", "tournament", "box office", "stock rally", "market rally",
]

NEPAL_MENTION_TERMS = ["nepal", "nepali", "kathmandu", "himalay", "gorkha",
                       "everest", "pokhara", "madhesh", "terai"]
