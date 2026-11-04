import pygame

from . import assets, audio
from .settings import FPS, H, SCALE, TITLE, W

MOUSE_EVENTS = (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP, pygame.MOUSEMOTION)


class App:
    def __init__(self, args):
        pygame.init()
        audio.init()
        self.args = args
        self.window = pygame.display.set_mode((W * SCALE, H * SCALE))
        self.screen = pygame.Surface((W, H))  # everything draws here, then it is scaled up
        pygame.display.set_caption(TITLE)
        self.clock = pygame.time.Clock()
        self.running = True
        from .scenes.title import TitleScene
        self.scene = None
        self.switch(TitleScene(self))

    def switch(self, scene):
        self.scene = scene
        if getattr(scene, "music", None) is not None:
            audio.music(scene.music)

    def quit(self):
        self.running = False

    def step(self, events):
        dt = min(0.05, self.clock.tick(FPS) / 1000)
        for e in events:
            if e.type == pygame.QUIT:
                self.running = False
                continue
            if e.type == pygame.KEYDOWN and e.key == pygame.K_m:
                audio.toggle_mute()
                continue
            if e.type in MOUSE_EVENTS:  # window pixels -> canvas pixels
                d = dict(e.dict, pos=(e.pos[0] // SCALE, e.pos[1] // SCALE))
                e = pygame.event.Event(e.type, d)
            self.scene.handle(e)
        self.scene.update(dt)
        audio.update()
        self.scene.draw(self.screen)
        pygame.transform.scale(self.screen, self.window.get_size(), self.window)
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
