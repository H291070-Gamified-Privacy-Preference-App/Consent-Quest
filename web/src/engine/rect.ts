export type RectLike = Rect | [number, number, number, number];

/** A small subset of pygame.Rect. */
export class Rect {
  constructor(public x: number, public y: number, public w: number, public h: number) {}
  static from(r: RectLike): Rect {
    return r instanceof Rect ? r.copy() : new Rect(r[0], r[1], r[2], r[3]);
  }
  copy() { return new Rect(this.x, this.y, this.w, this.h); }
  get right() { return this.x + this.w; }
  get bottom() { return this.y + this.h; }
  set bottom(v: number) { this.y = v - this.h; }
  get centerx() { return this.x + Math.floor(this.w / 2); }
  get centery() { return this.y + Math.floor(this.h / 2); }
  collidepoint(p: [number, number]) {
    return p[0] >= this.x && p[0] < this.right && p[1] >= this.y && p[1] < this.bottom;
  }
  colliderect(o: Rect) {
    return this.x < o.right && o.x < this.right && this.y < o.bottom && o.y < this.bottom;
  }
}
