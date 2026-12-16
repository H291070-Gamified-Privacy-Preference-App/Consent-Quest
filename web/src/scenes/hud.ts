/** The phone button shown at the top centre of every Gatekeeper screen. */
import { Ctx, fill, rect } from "../engine/gfx";
import { GameEvent } from "../engine/input";
import { Rect } from "../engine/rect";
import { C } from "../settings";
import type { ShiftRun } from "../shift";
import * as ui from "../ui";

export const PHONE_BTN = new Rect(274, 2, 92, 18);

export function drawPhoneButton(ctx: Ctx, run: ShiftRun) {
  const p = run.phone;
  const shake = p.ringing > 0 ? Math.round(Math.sin(performance.now() / 30) * 2) : 0;
  const r = new Rect(PHONE_BTN.x + shake, PHONE_BTN.y, PHONE_BTN.w, PHONE_BTN.h);
  fill(ctx, r, C.bg);
  rect(ctx, r, p.unread ? C.yellow : C.grey, 1);
  fill(ctx, [r.x + 5, r.y + 3, 7, 12], p.unread ? C.yellow : C.grey);
  fill(ctx, [r.x + 6, r.y + 4, 5, 8], C.bg);
  ui.text(ctx, p.unread ? `PHONE ${p.unread}` : "PHONE", [r.x + 16, r.y], { size: 16, color: p.unread ? C.yellow : C.grey });
  ui.text(ctx, "P", [r.right - 8, r.y], { size: 16, color: C.grey });
}

export function phoneClicked(e: GameEvent) {
  return e.type === "mousedown" && e.button === 0 && PHONE_BTN.collidepoint(e.pos);
}

/** A small MENU button (opens the pause menu) for touch screens, which have no Esc key. */
export function menuRect(x = 370) { return new Rect(x, 2, 48, 18); }

export function drawMenuButton(ctx: Ctx, x = 370) {
  const r = menuRect(x);
  fill(ctx, r, C.bg);
  rect(ctx, r, C.grey, 1);
  ui.text(ctx, "MENU", [r.centerx, r.y], { size: 16, color: C.grey, align: "center" });
}

export function menuClicked(e: GameEvent, x = 370) {
  return e.type === "mousedown" && e.button === 0 && menuRect(x).collidepoint(e.pos);
}
