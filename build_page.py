#!/usr/bin/env python3
"""
Generates index.html from a copy of the plugin's config.yml so the public price
list can never drift from what the plugin actually charges.

Run locally:   python build_page.py
CI runs it on every push (see .github/workflows/deploy-donate-page.yml).

This is a standalone mirror of the RaidMayhem donate page for a second channel.
Keep config.yml in sync with the plugin's
RaidMayhemPaper/src/main/resources/config.yml when prices change, then re-run.
Edit the constants below for this channel.
"""
from pathlib import Path
from urllib.parse import urlparse
import html
import yaml

# ---- edit these ----------------------------------------------------------
TIP_URL = "https://streamelements.com/fluixon/tip"   # <-- this channel's SE tip page
# Optional banner image shown under the title. Put the file in this folder
# (it's deployed alongside index.html) and set its name here, e.g. "logo.png". Blank = none.
IMAGE = ""
# The chat command viewers type in the stream's Twitch chat to link their Minecraft name
# (config twitch.link-command). Keep in sync with the plugin.
LINK_COMMAND = "!ign"
# Effects are amount-independent (they fire once, whatever was tipped). Describe them
# here; keys must match EFFECT:<name> (the HelpfulEffect enum: heal).
EFFECTS = {
    "heal": "Heals all runners to full and refills their hunger and saturation.",
}
# --------------------------------------------------------------------------

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config.yml"
OUT = HERE / "index.html"


def pretty(name: str) -> str:
    return name.replace("_", " ").title()


def money(v: float) -> str:
    return f"${v:,.2f}"


def channel_from(url: str) -> str:
    """The streamer's tag: the first path segment of the tip URL."""
    parts = [p for p in urlparse(url).path.split("/") if p]
    return parts[0] if parts else "the stream"


def load():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    mobs = cfg.get("mob-whitelist", {})
    items = (cfg.get("gifts") or {}).get("whitelist", {})
    mob_cap = (cfg.get("mobs") or {}).get("max-per-donation", 100)
    gift_cap = (cfg.get("gifts") or {}).get("max-per-donation", 64)
    effects = cfg.get("effects") or {}
    return dict(mobs=mobs, items=items, mob_cap=mob_cap, gift_cap=gift_cap,
                effects=effects)


def priced_rows(catalog: dict, kind: str) -> str:
    def cost_of(v):
        # Match the plugin: a blank / non-numeric cost falls back to 1.0.
        return float(v) if isinstance(v, (int, float)) else 1.0
    rows = []
    for name, cost in sorted(catalog.items(), key=lambda kv: (cost_of(kv[1]), kv[0])):
        marker = f"{kind}:{name}"
        rows.append(
            f'<tr><td>{html.escape(pretty(name))}</td>'
            f'<td><code>{html.escape(marker)}</code></td>'
            f'<td class="num">{money(cost_of(cost))}</td></tr>'
        )
    return "\n  ".join(rows)


def effect_price(cost) -> str:
    """Effects cost a minimum tip (the effects: map); 0/absent means any tip works."""
    return money(float(cost)) if isinstance(cost, (int, float)) and cost > 0 else "any tip"


def effect_rows(costs: dict) -> str:
    rows = []
    for name, desc in EFFECTS.items():
        rows.append(
            f'<tr><td>{html.escape(pretty(name))}</td>'
            f'<td><code>EFFECT:{html.escape(name)}</code></td>'
            f'<td>{html.escape(desc)}</td>'
            f'<td class="num">{effect_price(costs.get(name))}</td></tr>'
        )
    return "\n  ".join(rows)


def build() -> str:
    return """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Donate - {channel}</title>
<style>
  body{{font-family:Arial,Helvetica,sans-serif;max-width:720px;margin:0 auto;
    padding:18px;color:#111;line-height:1.5}}
  h1{{font-size:24px;margin:0 0 10px}}
  h2{{font-size:17px;margin:24px 0 6px}}
  a.donate{{display:inline-block;background:#2e7d32;color:#fff;text-decoration:none;
    padding:9px 18px;border-radius:4px;font-weight:bold}}
  a.donate:hover{{background:#276b2b}}
  table{{border-collapse:collapse;width:100%}}
  th,td{{border:1px solid #ccc;padding:5px 9px;text-align:left;font-size:14px}}
  th{{background:#f0f0f0}}
  td.num{{text-align:right;white-space:nowrap}}
  code{{background:#f4f4f4;padding:1px 4px;font-size:13px}}
  img.banner{{display:block;max-width:100%;height:auto;border-radius:6px;margin:0 0 14px}}
</style>
</head>
<body>
  {image}
  <h1>Donate to {channel}'s stream</h1>
  <a class="donate" href="{tip}">Donate here</a>

  <h2>How to donate</h2>
  <p>Put a marker in your tip message to choose what to send. The amount sets how many
  (count = amount divided by the price), up to {mob_cap} mobs or {gift_cap} items per tip.
  Only the first marker in a message counts, so it's one effect per tip; an effect needs a
  tip of at least its listed price and then fires once (tipping more does nothing extra).
  Prices are set by the streamer and may change.</p>
  <p>Examples:<br>
  <code>MOB:Enderman</code> - send endermen<br>
  <code>ITEM:Diamond</code> - send diamonds (multi-word names use an underscore, like ITEM:golden_apple)<br>
  <code>EFFECT:Heal</code> - heal all runners<br>
  Add <code>IGN:YourName</code> to control the mob you send.</p>

  <h2>Example message</h2>
  <p><code>IGN:Saparata MOB:Creeper Your stream sucks lol</code></p>

  <h2>Donation pool</h2>
  <p>Donations with no effect marker and no IGN go into a combined donation pool.
  If you donate with your <code>IGN:YourName</code>, that money is tracked to your
  Minecraft account and you can spend it yourself in-game with
  <code>/rm spend (amount) (effect)</code>.</p>

  <h2>Control the mobs you send</h2>
  <p>Mobs you pay for can be taken over in-game, but the server has to know your
  Minecraft username.</p>
  <ul>
  <li><b>Link once:</b> type <code>{link_command} YourName</code> in {channel}'s
  Twitch chat. From then on every tip and sub you send is tied to your Minecraft account
  automatically, including gifted subs and tips with no note.</li>
  <li><b>Per tip:</b> add <code>IGN:YourName</code> to the tip message.</li>
  </ul>

  <h2>Mobs (MOB:name)</h2>
  <table>
  <tr><th>Mob</th><th>Marker</th><th>Each</th></tr>
  {mob_rows}
  </table>

  <h2>Items (ITEM:name)</h2>
  <table>
  <tr><th>Item</th><th>Marker</th><th>Each</th></tr>
  {item_rows}
  </table>

  <h2>Effects (EFFECT:name)</h2>
  <table>
  <tr><th>Effect</th><th>Marker</th><th>Does</th><th>Price</th></tr>
  {effect_rows}
  </table>
</body>
</html>
"""


def image_html(channel: str) -> str:
    """An <img> banner when IMAGE is set, else nothing."""
    if not IMAGE:
        return ""
    return (f'<img class="banner" src="{html.escape(IMAGE)}" '
            f'alt="{html.escape(channel)}">')


def main():
    data = load()
    channel = channel_from(TIP_URL)
    page = build().format(
        tip=html.escape(TIP_URL),
        channel=html.escape(channel),
        link_command=html.escape(LINK_COMMAND),
        image=image_html(channel),
        mob_rows=priced_rows(data["mobs"], "MOB"),
        item_rows=priced_rows(data["items"], "ITEM"),
        effect_rows=effect_rows(data["effects"]),
        mob_cap=data["mob_cap"],
        gift_cap=data["gift_cap"],
    )
    OUT.write_text(page, encoding="utf-8")
    print(f"wrote {OUT} - {len(data['mobs'])} mobs, {len(data['items'])} items, "
          f"{len(EFFECTS)} effects")


if __name__ == "__main__":
    main()
