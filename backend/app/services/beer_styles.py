BEER_STYLE_CATEGORIES = {
    "IPA": ["IPA", "Double IPA", "Hazy IPA", "Session IPA", "West Coast IPA", "New England IPA", "Imperial IPA", "Milkshake IPA", "Brut IPA", "Black IPA"],
    "Pale Ale": ["Pale Ale", "American Pale Ale", "English Pale Ale", "India Pale Ale"],
    "Stout": ["Stout", "Imperial Stout", "Milk Stout", "Oatmeal Stout", "Coffee Stout", "Chocolate Stout", "Pastry Stout", "Dry Stout", "Foreign Extra Stout"],
    "Porter": ["Porter", "Robust Porter", "Baltic Porter", "Imperial Porter", "Smoked Porter", "Coffee Porter"],
    "Lager": ["Lager", "Amber Lager", "Dark Lager", "American Lager", "Mexican Lager", "Vienna Lager", "Helles", "Japanese Rice Lager"],
    "Pilsner": ["Pilsner", "Czech Pilsner", "German Pilsner", "Italian Pilsner"],
    "Wheat": ["Wheat", "Hefeweizen", "Witbier", "American Wheat", "Dunkelweizen", "Weizenbock"],
    "Sour": ["Sour", "Gose", "Berliner Weisse", "Flanders Red", "Lambic", "Gueuze", "Kriek", "Fruited Sour", "Kettle Sour"],
    "Belgian": ["Belgian", "Belgian Blonde", "Belgian Dubbel", "Belgian Tripel", "Belgian Quad", "Belgian Strong", "Belgian Pale Ale", "Belgian Golden Strong"],
    "Amber/Red": ["Amber Ale", "Red Ale", "Irish Red Ale", "American Amber", "Altbier"],
    "Brown Ale": ["Brown Ale", "English Brown Ale", "American Brown Ale", "Nut Brown Ale"],
    "Blonde/Cream": ["Blonde Ale", "Golden Ale", "Cream Ale", "Kolsch"],
    "Saison": ["Saison", "Farmhouse Ale", "Grisette", "Biere de Garde"],
    "Scottish": ["Scottish Ale", "Scotch Ale", "Wee Heavy"],
    "Strong Ale": ["Barleywine", "English Barleywine", "American Barleywine", "Old Ale", "Strong Ale"],
    "German": ["Bock", "Doppelbock", "Maibock", "Dunkel", "Schwarzbier", "Marzen", "Oktoberfest", "Rauchbier", "Festbier"],
    "English": ["ESB", "Bitter", "Best Bitter", "Mild", "English Mild", "English IPA"],
    "Specialty": ["Fruit Beer", "Pumpkin Beer", "Spiced Beer", "Smoked Beer", "Herb Beer", "Chile Beer"],
    "Non-Beer": ["Hard Seltzer", "Cider", "Hard Cider", "Mead", "Wine", "Kombucha"],
}


def get_category_for_style(style: str) -> str | None:
    if not style:
        return None
    style_lower = style.lower().strip()
    for category, styles in BEER_STYLE_CATEGORIES.items():
        for s in styles:
            if s.lower() == style_lower:
                return category
    for category, styles in BEER_STYLE_CATEGORIES.items():
        for s in styles:
            if s.lower() in style_lower or style_lower in s.lower():
                return category
    return None


def get_all_categories() -> list[str]:
    return sorted(BEER_STYLE_CATEGORIES.keys())
