import type { App } from "../app";
import type { Ctx } from "../engine/gfx";
import type { GameEvent } from "../engine/input";
import type { ShiftRun } from "../shift";
import type { Button, Buttons } from "../ui";

/** Base scene. `buttons` is also what the autoplay bot clicks.
 *  `music` names the track to loop while the scene is active (null = leave as is). */
export class Scene {
  /** Stable name for tests (class names are minified in builds). */
  id = "scene";
  music: string | null = null;
  buttons: Buttons | Button[] = [];
  /** Esc opens the pause menu (false on screens that handle Esc themselves). */
  pausable = true;
  /** Set on Gatekeeper scenes: enables the phone. */
  run: ShiftRun | null = null;
  /** Message for the title screen when the player leaves from the pause menu. */
  leaveMessage = "";
  constructor(public app: App) {}
  handle(_e: GameEvent) {}
  update(_dt: number) {}
  draw(_ctx: Ctx) {}
}

/** Drawn over the current scene; gets input first. */
export class Overlay extends Scene {
  kind = "overlay";
  close() { this.app.closeOverlay(this); }
}
