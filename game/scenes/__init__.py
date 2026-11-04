class Scene:
    """Base scene. `buttons` (a ui.Buttons or list) is also what the autoplay bot clicks.
    `music` names the track to loop while the scene is active (None = leave as is)."""
    music = None

    def __init__(self, app):
        self.app = app
        self.buttons = []

    def handle(self, event):
        pass

    def update(self, dt):
        pass

    def draw(self, surf):
        pass
