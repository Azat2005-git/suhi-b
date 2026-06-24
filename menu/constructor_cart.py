class ConstructorCart:
    def __init__(self, request):
        self.session = request.session
        cart = self.session.get('constructor_ingredients')
        if not cart:
            cart = self.session['constructor_ingredients'] = []
        self.ingredients = cart

    def add(self, ingredient_id):
        # Принудительно в строку
        iid = str(ingredient_id)
        if iid not in self.ingredients:
            self.ingredients.append(iid)
            self.save()

    def remove(self, ingredient_id):
        # Принудительно в строку
        iid = str(ingredient_id)
        if iid in self.ingredients:
            self.ingredients.remove(iid)
            self.save()

    def clear(self):
        self.session['constructor_ingredients'] = []
        self.save()

    def save(self):
        self.session.modified = True