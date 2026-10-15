class Scene:
    """Base scene. `buttons` is also what the autoplay bot clicks."""

    def __init__(self, app):
        self.app = app
        self.buttons = []

    def handle(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass
