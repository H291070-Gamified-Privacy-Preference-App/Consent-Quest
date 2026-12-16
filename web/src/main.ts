/** Entry point: load fonts and art, then banner -> research consent -> title. */
import "./style.css";
import { App } from "./app";
import * as assets from "./engine/assets";
import * as audio from "./engine/audio";
import { configured, consent, flush } from "./data/remote";
import { showBanner } from "./intro/banner";
import { bannerResult } from "./intro/bannerResult";
import { prefs, savePrefs } from "./prefs";
import { ARGS } from "./settings";
import { ResearchConsentScene } from "./scenes/consent";
import { PauseOverlay, PhoneOverlay, SettingsOverlay } from "./scenes/overlays";
import { TitleScene } from "./scenes/title";

async function boot() {
  await assets.loadFonts();
  await assets.preloadImages();
  audio.init();
  audio.setVolumes({ master: prefs.master, music: prefs.music, sfx: prefs.sfx });
  document.getElementById("loading")?.remove();

  const app = new App(document.getElementById("game") as HTMLCanvasElement);
  app.hooks.pause = () => app.openOverlay(new PauseOverlay(app, app.scene));
  app.hooks.settings = () => app.openOverlay(new SettingsOverlay(app));
  app.hooks.phone = () => { if (app.scene.run) app.openOverlay(new PhoneOverlay(app)); };
  app.switch(new TitleScene(app));
  app.run();
  (window as any).__cq = { app }; // used by the bot playtest

  const wantBanner = !ARGS.test || new URLSearchParams(location.search).has("banner");
  if (wantBanner && !bannerResult()) {
    app.domActive = true;
    await showBanner();
    app.domActive = false;
    audio.unlock();
    audio.resumeMusic();
  }
  if (configured() && !consent() && !ARGS.test) app.switch(new ResearchConsentScene(app));
  savePrefs();
  void flush();
  (document.getElementById("game") as HTMLCanvasElement).focus();
}

void boot();
