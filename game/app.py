import pygame

from . import assets
from .settings import FPS, HEIGHT, TITLE, WIDTH


class App:
    def __init__(self, args):
        pygame.init()
        assets.init_audio()
        self.args = args
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        from .scenes.title import TitleScene
        self.scene = TitleScene(self)

    def switch(self, scene):
        self.scene = scene

    def quit(self):
        self.running = False

    def step(self, events):
        dt = self.clock.tick(FPS) / 1000
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
            else:
                self.scene.handle(e)
        self.scene.update(dt)
        self.scene.draw(self.screen)
        pygame.display.flip()

    def run(self):
        try:
            while self.running:
                self.step(pygame.event.get())
        finally:
            path = assets.write_missing_report()
            if path:
                print(f"Placeholder list written to {path}")
            pygame.quit()
