"""Forty-three occupations and the share of women in each, United States, 2023.

Source: U.S. Bureau of Labor Statistics, Current Population Survey, Table 11, "Employed persons
by detailed occupation, sex, race, and Hispanic or Latino ethnicity", 2023 annual averages,
https://www.bls.gov/cps/data/aa2023/cpsaat11.pdf (read on 2026-12-29).

The table's rows are wider than one word ("Bakers", but also "Tailors, dressmakers, and
sewers"), so each word is the closest single word that GloVe knows, and the row it stands for
is kept next to it. The survey records two
sexes only, and so does this file.
"""

# word: (share of women in percent, row of the table)
JOBS = {
    "accountant": (57.0, "Accountants and auditors"),
    "architect": (31.0, "Architects, except landscape and naval"),
    "baker": (65.5, "Bakers"),
    "bartender": (50.8, "Bartenders"),
    "bookkeeper": (86.2, "Bookkeeping, accounting, and auditing clerks"),
    "butcher": (27.6, "Butchers and other meat, poultry, and fish processing workers"),
    "carpenter": (3.1, "Carpenters"),
    "cashier": (69.8, "Cashiers"),
    "chef": (23.3, "Chefs and head cooks"),
    "chemist": (36.0, "Chemists and materials scientists"),
    "cook": (39.8, "Cooks"),
    "courier": (27.8, "Couriers and messengers"),
    "dentist": (39.5, "Dentists"),
    "detective": (26.3, "Detectives and criminal investigators"),
    "dishwasher": (23.1, "Dishwashers"),
    "editor": (56.6, "Editors"),
    "electrician": (2.9, "Electricians"),
    "farmer": (27.4, "Farmers, ranchers, and other agricultural managers"),
    "firefighter": (3.9, "Firefighters"),
    "hairdresser": (92.1, "Hairdressers, hairstylists, and cosmetologists"),
    "housekeeper": (88.4, "Maids and housekeeping cleaners"),
    "janitor": (38.7, "Janitors and building cleaners"),
    "journalist": (51.3, "News analysts, reporters, and journalists"),
    "judge": (46.5, "Judges, magistrates, and other judicial workers"),
    "lawyer": (39.5, "Lawyers"),
    "librarian": (82.5, "Librarians and media collections specialists"),
    "machinist": (6.3, "Machinists"),
    "mechanic": (2.5, "Automotive service technicians and mechanics"),
    "musician": (27.1, "Musicians and singers"),
    "nanny": (93.8, "Childcare workers"),
    "nurse": (87.4, "Registered nurses"),
    "pharmacist": (57.8, "Pharmacists"),
    "photographer": (48.5, "Photographers"),
    "physiotherapist": (67.5, "Physical therapists"),
    "pilot": (8.3, "Aircraft pilots and flight engineers"),
    "plumber": (2.2, "Plumbers, pipefitters, and steamfitters"),
    "receptionist": (89.1, "Receptionists and information clerks"),
    "secretary": (
        91.9,
        "Secretaries and administrative assistants, except legal, medical, and executive",
    ),
    "surgeon": (20.0, "Surgeons"),
    "tailor": (81.4, "Tailors, dressmakers, and sewers"),
    "teacher": (78.6, "Elementary and middle school teachers"),
    "veterinarian": (69.1, "Veterinarians"),
    "welder": (5.8, "Welding, soldering, and brazing workers"),
}
WOMEN_PERCENT = {word: percent for word, (percent, _) in JOBS.items()}
