/** The in-game phone: notifications, calls, photos and the Data Gate permission list.
 *  It only *shows* what happened; nothing on the phone changes the player's options. */
import * as audio from "./engine/audio";
import { CONTENT } from "./content";
import type { ShiftRun } from "./shift";

export interface Note { app: string; from: string; text: string; when: string; read: boolean }

export class Phone {
  notes: Note[] = [];
  stamps: Record<string, string> = {}; // app id -> current stamp
  ringing = 0;      // seconds left of the ring animation
  flashlight = false;

  constructor(private run: ShiftRun) {}

  private when() {
    return `${this.run.today.name}`;
  }

  push(entries: any[] | undefined, ring = true) {
    for (const e of entries ?? []) {
      this.notes.unshift({ app: e.app, from: e.from, text: e.text, when: this.when(), read: false });
      if (ring) {
        this.ringing = 1.2;
        audio.sfx(e.app === "calls" ? "ring" : "bell", 0.7);
      }
    }
  }

  get unread() { return this.notes.filter((n) => !n.read).length; }
  unreadFor(app: string) { return this.notes.filter((n) => !n.read && n.app === app).length; }
  markRead(app: string) { for (const n of this.notes) if (n.app === app) n.read = true; }

  onStamp(req: any, stamp: string, revised = false) {
    this.stamps[req.app] = stamp;
    if (!revised) this.push(CONTENT.phone.on_stamp?.[req.id]?.[stamp], false);
    else this.push([{ app: "messages", from: "Data Gate", text: `${this.run.apps[req.app].name} is now ${stamp.toUpperCase()}.` }], false);
  }

  /** Called when a consequence plays: copy the phone's own lines, then any extras. */
  onConsequence(c: any) {
    const lines = (c.lines as [string, string][]).filter(([who]) => who === "phone");
    for (const [, text] of lines) {
      const m = /^([A-Z][\w ]{1,20}): (.+)$/.exec(text);
      this.notes.unshift({ app: "messages", from: m ? m[1] : "Notification", text: m ? m[2] : text, when: this.when(), read: false });
    }
    this.push(CONTENT.phone.on_consequence?.[c.id], lines.length === 0);
    if (lines.length) this.ringing = 1.2;
  }

  onNightChoice(ev: any, outcome: string, choice: string | null) {
    const table = CONTENT.phone.on_night_choice?.[ev.id];
    if (!table) return;
    this.push(table[choice ?? outcome] ?? table[outcome], false);
  }

  apps(): any[] {
    return CONTENT.phone.apps.filter((a: any) => !a.needs_request || a.needs_request in this.run.decisions);
  }

  update(dt: number) {
    this.ringing = Math.max(0, this.ringing - dt);
  }
}
