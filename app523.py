"""
PURPLE POINT SHOP — single-file Flask application
Run:
  py -m pip install flask requests
  set FLASK_SECRET_KEY=replace-with-a-long-random-secret
  set DISCORD_CLIENT_ID=your_discord_oauth_client_id
  set DISCORD_CLIENT_SECRET=your_discord_oauth_client_secret
  set DISCORD_REDIRECT_URI=http://localhost:5000/callback
  set DISCORD_ADMIN_ID=your_numeric_discord_user_id   (recommended)
  py pointshop.py

In Discord Developer Portal -> OAuth2 -> Redirects, add DISCORD_REDIRECT_URI.
The admin username fallback is "d_vconge"; numeric ID is safer and takes priority.
"""
import os, sqlite3, secrets, time, urllib.parse, base64
from functools import wraps
from flask import Flask, request, session, redirect, url_for, render_template_string, flash, abort, send_from_directory
from werkzeug.utils import secure_filename
import requests

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(APP_DIR, "pointshop.sqlite3")
UPLOAD_DIR = os.path.join(APP_DIR, "static", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}
# Embedded BetRush brand mark: the app recreates this asset automatically on first run.
BETRUSH_LOGO_B64 = """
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
"""
BETRUSH_LOGO_PATH = os.path.join(UPLOAD_DIR, "betrush_logo.webp")
if not os.path.exists(BETRUSH_LOGO_PATH):
    with open(BETRUSH_LOGO_PATH, "wb") as _logo_file:
        _logo_file.write(base64.b64decode(BETRUSH_LOGO_B64))
app = Flask(__name__)
# Keep the signing key on disk so permanent login cookies survive server restarts.
SECRET_FILE = os.path.join(APP_DIR, ".pointshop_secret")
if os.environ.get("FLASK_SECRET_KEY"):
    _secret = os.environ["FLASK_SECRET_KEY"]
else:
    if not os.path.exists(SECRET_FILE):
        with open(SECRET_FILE, "w", encoding="utf-8") as _f:
            _f.write(secrets.token_urlsafe(48))
    with open(SECRET_FILE, "r", encoding="utf-8") as _f:
        _secret = _f.read().strip()
app.secret_key = _secret
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024
app.config.update(
    SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
    PERMANENT_SESSION_LIFETIME=60*60*24*30
)
CLIENT_ID = os.environ.get("DISCORD_CLIENT_ID", "1538512695215656993")
CLIENT_SECRET = os.environ.get("DISCORD_CLIENT_SECRET", "uu3-0Ort7NE8A_Daf7pXrBQRAfzC7Erq")
REDIRECT_URI = os.environ.get("DISCORD_REDIRECT_URI", "https://my-website-production-5b3f589b.up.railway.app/callback")
ADMIN_ID = os.environ.get("DISCORD_ADMIN_ID", "1177521947236630528").strip()
ADMIN_NAME = "d_vconge"

def db():
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          discord_id TEXT PRIMARY KEY, username TEXT NOT NULL, avatar TEXT,
          points INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS products(
          id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, game TEXT NOT NULL,
          description TEXT DEFAULT '', price INTEGER NOT NULL, image TEXT DEFAULT '🎮',
          stock INTEGER NOT NULL DEFAULT -1, active INTEGER NOT NULL DEFAULT 1,
          created_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS purchases(
          id INTEGER PRIMARY KEY AUTOINCREMENT, discord_id TEXT NOT NULL,
          product_id INTEGER, product_name TEXT NOT NULL, price INTEGER NOT NULL,
          created_at INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'Completed',
          withdrawal_requested_at INTEGER,
          completed_at INTEGER,
          FOREIGN KEY(discord_id) REFERENCES users(discord_id)
        );
        CREATE TABLE IF NOT EXISTS point_logs(
          id INTEGER PRIMARY KEY AUTOINCREMENT, discord_id TEXT NOT NULL,
          admin_id TEXT, amount INTEGER NOT NULL, reason TEXT NOT NULL,
          created_at INTEGER NOT NULL
        );
        """)
        # Expand the product model without deleting existing user or purchase data.
        existing_columns = {row[1] for row in c.execute("PRAGMA table_info(products)").fetchall()}
        for column, definition in [
            ("category", "TEXT NOT NULL DEFAULT 'PS99'"),
            ("subcategory", "TEXT NOT NULL DEFAULT 'Pets'"),
            ("rarity", "TEXT NOT NULL DEFAULT 'Common'"),
            ("variant", "TEXT NOT NULL DEFAULT 'Normal'"),
            ("format", "TEXT NOT NULL DEFAULT 'Buy now'"),
        ]:
            if column not in existing_columns:
                c.execute(f"ALTER TABLE products ADD COLUMN {column} {definition}")
        c.execute("UPDATE products SET category=game WHERE category='PS99' AND game IN ('PS99','MM2','BetRush','Crypto')")

        existing_purchase_columns = {row[1] for row in c.execute("PRAGMA table_info(purchases)").fetchall()}
        if "withdrawal_requested_at" not in existing_purchase_columns:
            c.execute("ALTER TABLE purchases ADD COLUMN withdrawal_requested_at INTEGER")
        if "completed_at" not in existing_purchase_columns:
            c.execute("ALTER TABLE purchases ADD COLUMN completed_at INTEGER")

        c.execute("""
            CREATE TABLE IF NOT EXISTS app_meta(
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        # One-time cleanup of the old preloaded catalog. Do not repeat on restarts,
        # otherwise products created by the administrator would be deleted.
        cleaned = c.execute(
            "SELECT value FROM app_meta WHERE key='legacy_products_removed'"
        ).fetchone()
        if not cleaned:
            c.execute("DELETE FROM products")
            c.execute(
                "INSERT INTO app_meta(key, value) VALUES('legacy_products_removed', '1')"
            )

def current_user():
    uid = session.get("uid")
    if not uid: return None
    with db() as c:
        return c.execute("SELECT * FROM users WHERE discord_id=?", (uid,)).fetchone()

def is_admin(user=None):
    user = user or current_user()
    if not user: return False
    # Prefer the immutable Discord snowflake ID. Username fallback is for easy first setup only.
    return (bool(ADMIN_ID) and user["discord_id"] == ADMIN_ID) or user["username"].lower() == ADMIN_NAME

def login_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not current_user():
            flash("Please log in with Discord before purchasing.", "error")
            return redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapped

def admin_required(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not is_admin():
            abort(403)
        return fn(*a, **kw)
    return wrapped

def csrf():
    token = session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32); session["csrf"] = token
    return token

@app.before_request
def protect_posts():
    if request.method == "POST":
        sent = request.form.get("_csrf", "")
        if not sent or not secrets.compare_digest(sent, session.get("csrf", "")):
            abort(400, "Invalid request. Please refresh the page.")

BASE = r"""
<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{ title }} · BloxyShop</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700;800;900&display=swap" rel="stylesheet">
<style>
:root{--bg:#07080c;--panel:#10131c;--panel2:#171b27;--line:#242938;--muted:#9298a8;--purple:#8950f5;--purple2:#aa8aff;--green:#20c978}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:#f8f8fc;font-family:'Outfit',Inter,system-ui,sans-serif;min-height:100vh}a{color:inherit;text-decoration:none}button,input,select,textarea{font:inherit}.wrap{max-width:1320px;margin:auto;padding:0 28px}
nav{height:70px;display:flex;align-items:center;gap:38px;border-bottom:1px solid #ffffff0c}.brand{font-size:26px;font-weight:900;letter-spacing:-1.2px;white-space:nowrap}.brand span{color:#b49aff}.navlinks{display:flex;gap:30px;color:#c8c8d1;font-size:14px;font-weight:600}.navlinks a{height:70px;display:flex;align-items:center;position:relative}.navlinks a:hover,.navlinks a.active{color:white}.navlinks a.active:after{content:'';position:absolute;bottom:17px;left:0;right:0;height:3px;border-radius:9px;background:#9a65ff;box-shadow:0 0 12px #965aff}.right{margin-left:auto;display:flex;align-items:center;gap:9px}.btn{display:inline-flex;align-items:center;justify-content:center;gap:9px;padding:11px 18px;border:0;border-radius:12px;background:linear-gradient(110deg,#a66aff,#7132e8);color:white;font-weight:800;cursor:pointer;box-shadow:0 7px 24px #7939ed30;transition:.16s}.btn:hover{filter:brightness(1.15);transform:translateY(-2px)}.btn:active{transform:translateY(1px);filter:brightness(.92)}.btn.dark{background:#171b27;box-shadow:none;border:1px solid #252a39}.btn.small{padding:9px 13px;font-size:13px}.discord{background:#171b31;color:#aebaff;box-shadow:none}.userpill{display:flex;align-items:center;gap:9px;background:#141824;border:1px solid var(--line);border-radius:13px;padding:7px 12px;font-size:13px}.avatar{width:27px;height:27px;border-radius:50%;background:#40305f;object-fit:cover}
.hero{display:grid;grid-template-columns:1.4fr .8fr;align-items:center;min-height:410px;padding:48px 0 60px}.eyebrow{color:#b69bff;font-size:12px;font-weight:800;letter-spacing:2px;text-transform:uppercase}.hero h1{font-size:clamp(44px,6vw,65px);line-height:.99;letter-spacing:-2.8px;margin:17px 0 22px;font-weight:900}.gradient{color:#b69aff}.sub{color:#a9acb8;font-size:16px;line-height:1.7;max-width:550px}.actions{display:flex;gap:12px;margin-top:27px}.hero-art{justify-self:end;width:290px;height:270px;border-radius:42px;background:radial-gradient(circle,#59329b88,transparent 67%);display:grid;place-items:center;font-size:120px}.section-head{display:flex;align-items:center;gap:20px;margin:8px 0 20px;flex-wrap:wrap}.section-head h2{font-size:23px;margin:0;font-weight:900;letter-spacing:-.7px}.muted{color:var(--muted)}
.flash{padding:12px 15px;border-radius:10px;margin:15px 0;background:#242039;color:#d8caff}.flash.error{background:#3a2029;color:#ffb9c5}.flash.success{background:#17352d;color:#9bf0c7}.panel{background:#11151f;border:1px solid #272d3d;border-radius:17px;padding:22px;margin:22px 0}.panel h2,.panel h3{margin-top:0}
.market-title{margin:48px 0 8px;font-size:46px;letter-spacing:-2px;font-weight:900}.market-desc{color:#a9acb8;margin:0 0 22px}.market-tabs{display:flex;gap:30px;margin:0 0 18px}.market-tabs a{padding:0 0 10px;color:#aeb2bf;font-weight:700}.market-tabs a.active{color:white;border-bottom:3px solid #9860ff}.categorybar{display:flex;gap:8px;overflow-x:auto;background:#11141c;border:1px solid #191d28;border-radius:15px;padding:7px;margin:0 0 16px;max-width:100%;scrollbar-width:thin}.category{display:flex;align-items:center;gap:9px;white-space:nowrap;padding:10px 16px;border-radius:11px;color:#aeb2bf;font-size:13px;font-weight:800;transition:.15s}.category:hover{background:#222637;color:white}.category.active{background:linear-gradient(110deg,#a56aff,#7139e8);color:white;box-shadow:0 5px 18px #8244ed44}.category-count{font-size:10px;padding:3px 6px;border-radius:20px;background:#ffffff20;color:inherit}
.subcats{display:flex;gap:6px;margin:0 0 16px;background:#11141c;padding:5px;border-radius:12px;width:max-content}.subcats a{padding:9px 18px;border-radius:9px;color:#aeb2bf;font-size:13px;font-weight:700}.subcats a.active{background:#49306f;color:white}.market-layout{display:grid;grid-template-columns:252px minmax(0,1fr);gap:18px;align-items:start}.filters{background:#10131c;border:1px solid #1c2230;border-radius:18px;padding:14px;position:sticky;top:14px}.searchbox{position:relative;margin-bottom:17px}.searchbox input{padding-left:38px}.search-icon{position:absolute;left:13px;top:11px;color:#9298a8}.filter-label{font-size:10px;letter-spacing:1.2px;color:#aeb3c1;font-weight:900;margin:16px 0 9px;text-transform:uppercase}.filter-select{background:#171b27;border:1px solid #1d2330;border-radius:11px;padding:12px;width:100%;color:#f5f5fa}.segmented{display:flex;gap:3px;background:#171b27;padding:4px;border-radius:11px}.segmented a{flex:1;text-align:center;padding:9px 5px;border-radius:8px;font-size:12px;color:#b6bac6;font-weight:700}.segmented a.active{background:#49306f;color:white}.price-inputs{display:grid;grid-template-columns:1fr 14px 1fr;gap:5px;align-items:center}.price-inputs input{min-width:0}.check-list{display:grid;gap:1px}.checkrow{display:flex;align-items:center;gap:8px;padding:8px 4px;border-bottom:1px solid #ffffff08;font-size:12px;color:#b8bdc9;cursor:pointer}.checkrow input{width:14px;height:14px;accent-color:#9860ff;margin-left:auto}.swatch{width:10px;height:10px;border-radius:3px;display:inline-block}.reset{width:100%;margin-top:14px;background:#1c202a;border:0;border-radius:10px;color:#b9bdc8;padding:10px;cursor:pointer}.results-head{display:flex;align-items:center;justify-content:space-between;margin:7px 0 17px;color:#d7d9e1;font-size:14px;font-weight:700}.product-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.product{background:linear-gradient(160deg,#111722,#0c1018);border:1px solid #202635;border-radius:14px;overflow:hidden;transition:.18s;min-width:0}.product:hover{transform:translateY(-3px);border-color:#7650b8;box-shadow:0 12px 30px #0008}.product-art{height:178px;background:radial-gradient(circle at 50% 55%,#30304488,transparent 67%),#10141d;display:grid;place-items:center;position:relative;padding:15px}.product-art img{width:100%;height:100%;object-fit:contain}.product-art .betrush-logo{width:78%;height:78%;object-fit:contain}.product-info{padding:11px 10px 10px}.tag{font-size:10px;color:#aeb4c3;font-weight:900;letter-spacing:.6px;text-transform:uppercase}.product h3{font-size:13px;margin:4px 0 7px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.price-line{display:flex;align-items:center;justify-content:space-between;gap:5px}.price{font-size:14px;font-weight:900}.coin{color:#f5c84c}.stock{font-size:10px;color:#9ba2b1}.product-buy{width:100%;margin-top:10px;padding:9px;border:0;border-radius:9px;background:#242832;color:#f6f6fa;font-size:12px;font-weight:800;cursor:pointer;transition:.15s}.product-buy:hover{background:#3b2a5e}.product-buy:disabled{opacity:.4;cursor:not-allowed}.empty{padding:35px;text-align:center;color:#858b9b;background:#11151f;border:1px dashed #30364a;border-radius:14px}.badge{display:inline-block;background:#2b2145;color:#c9b6ff;border-radius:6px;padding:4px 7px;font-size:10px;font-weight:800}
input,select,textarea{width:100%;padding:12px 13px;background:#0b0e15;border:1px solid #303648;border-radius:10px;color:white;outline:none}input:focus,select:focus,textarea:focus{border-color:#8c56f4}.field{margin:12px 0}.field label{display:block;color:#aeb3c1;font-size:12px;margin:0 0 7px;font-weight:700}.formgrid{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}.tablewrap{overflow:auto}table{width:100%;border-collapse:collapse;font-size:13px}th,td{text-align:left;padding:13px 10px;border-bottom:1px solid #252b38;white-space:nowrap}th{color:#aeb3c1;font-size:11px;text-transform:uppercase}.admin-layout{display:grid;grid-template-columns:220px 1fr;gap:16px}.admin-nav a{display:block;padding:11px;border-radius:9px;color:#aeb3c1}.admin-nav a:hover{background:#222039;color:white}footer{margin-top:75px;border-top:1px solid #ffffff10;padding:27px 0 40px;color:#777d8d;font-size:12px}.footerrow{display:flex;justify-content:space-between;gap:20px}
@media(max-width:900px){.market-layout{grid-template-columns:220px minmax(0,1fr)}.product-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.navlinks{gap:16px}}
@media(max-width:700px){.wrap{padding:0 14px}nav{gap:14px;height:62px}.brand{font-size:21px}.navlinks{display:none}.hero{grid-template-columns:1fr;min-height:unset;padding:48px 0}.hero-art{display:none}.market-title{font-size:38px;margin-top:30px}.market-layout{grid-template-columns:1fr}.filters{position:static}.product-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.product-art{height:140px}.admin-layout{grid-template-columns:1fr}.formgrid{grid-template-columns:1fr}.userpill span:not(.coin){display:none}}
@media(max-width:420px){.product-grid{gap:7px}.product-art{height:115px}.product-info{padding:9px}.category{padding:9px 12px}}
.product-delete{width:100%;margin-top:7px;padding:8px;border:1px solid #5a2936;border-radius:9px;background:#29151d;color:#ff9aaa;font-size:11px;font-weight:800;cursor:pointer;transition:.15s}.product-delete:hover{background:#48202d;border-color:#a8445b}.modal-backdrop{position:fixed;inset:0;z-index:1000;display:flex;align-items:center;justify-content:center;padding:22px;background:#000b;backdrop-filter:blur(8px)}.modal-backdrop[hidden]{display:none!important}.create-modal{width:min(680px,100%);max-height:min(88vh,850px);overflow:auto;padding:24px;background:#11151f;border:1px solid #343047;border-radius:20px;box-shadow:0 28px 90px #000c;animation:modalIn .18s ease-out}.modal-heading{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;margin-bottom:14px}.modal-heading h2{margin:0 0 5px;font-size:23px}.modal-heading p{margin:0;font-size:13px}.modal-close{width:36px;height:36px;border:1px solid #303648;border-radius:10px;background:#1a1e29;color:#fff;font-size:24px;line-height:1;cursor:pointer}.modal-close:hover{background:#342344}.modal-actions{display:flex;justify-content:flex-end;gap:9px;margin-top:18px}.modal-open{overflow:hidden}@keyframes modalIn{from{opacity:0;transform:translateY(12px) scale(.98)}to{opacity:1;transform:translateY(0) scale(1)}}
</style></head><body><div class="wrap">
<nav><a class="brand" href="{{ url_for('home') }}">Bloxy<span>Shop</span></a><div class="navlinks"><a class="{{ 'active' if request.endpoint=='market' else '' }}" href="{{ url_for('market') }}">Market</a><a href="{{ url_for('market',format='Auctions') }}">Swap</a><a href="{{ url_for('history') }}">Inventory</a><a href="{{ url_for('account') }}">Values</a><a href="{{ url_for('home') }}#faq">FAQ</a>{% if admin %}<a href="{{ url_for('admin') }}">Admin</a>{% endif %}</div>
<div class="right">{% if user %}<a class="userpill" href="{{ url_for('account') }}">{% if user['avatar'] %}<img class="avatar" src="{{ user['avatar'] }}">{% else %}<span class="avatar"></span>{% endif %}<span>{{ user['username'] }}</span><b class="coin">{{ "{:,}".format(user['points']) }} P</b></a><a class="btn small dark" href="{{ url_for('logout') }}">Log out</a>{% else %}<a class="btn small discord" href="{{ url_for('login') }}">◉ Discord</a><a class="btn small" href="{{ url_for('login') }}">Log in</a>{% endif %}</div></nav>
{% for category,message in get_flashed_messages(with_categories=true) %}<div class="flash {{ category }}">{{ message }}</div>{% endfor %}{{ body|safe }}
<footer><div class="footerrow"><div><b>Bloxy<span class="gradient">Shop</span></b><p>Trade your favorite game items with points.</p></div><div>Community · Support<br><span class="muted">Not affiliated with Roblox or Discord.</span></div></div></footer>
</div></body></html>
"""

app.jinja_env.filters["datetime"]=lambda v: time.strftime("%Y-%m-%d %H:%M",time.localtime(v)) if v else "—"

def page(title, body, **ctx):
    shared = {"user": current_user(), "admin": is_admin(), "csrf": csrf()}
    shared.update(ctx)
    return render_template_string(
        BASE, title=title, body=render_template_string(body, **shared),
        user=shared["user"], admin=shared["admin"], **ctx
    )

HOME = r"""
<section class="hero"><div><div class="eyebrow">THE NEXT-GEN ITEM MARKET</div><h1>Trade items.<br><span class="gradient">Build your inventory.</span></h1><p class="sub">Buy and sell your favorite game items in one place. Sign in with Discord to access your points and inventory.</p><div class="actions"><a class="btn" href="{{ url_for('market') }}">Explore Market →</a>{% if not user %}<a class="btn dark" href="{{ url_for('login') }}">Login with Discord</a>{% else %}<a class="btn dark" href="{{ url_for('account') }}">My wallet</a>{% endif %}</div></div><div class="hero-art"><img src="{{ url_for('uploaded_file',filename='betrush_logo.webp') }}" style="width:220px;height:220px;object-fit:contain"></div></section>
<div class="section-head"><h2>Browse categories</h2></div><div class="categorybar"><a class="category" href="{{ url_for('market',category='PS99') }}">🐾 PS99</a><a class="category" href="{{ url_for('market',category='MM2') }}">🔪 MM2</a><a class="category" href="{{ url_for('market',category='BetRush') }}">⚡ BetRush</a><a class="category" href="{{ url_for('market',category='Crypto') }}">₿ Crypto</a></div>
<div class="section-head"><h2>Recently listed</h2><a class="muted" href="{{ url_for('market') }}">View all →</a></div><div class="product-grid">{% for p in products %}<article class="product"><a href="{{ url_for('product',pid=p['id']) }}"><div class="product-art">{% if p['image'].startswith('uploads/') %}<img src="{{ url_for('uploaded_file',filename=p['image'][8:]) }}">{% elif p['category']=='BetRush' %}<img class="betrush-logo" src="{{ url_for('uploaded_file',filename='betrush_logo.webp') }}">{% else %}<span style="font-size:58px">{{ p['image'] }}</span>{% endif %}</div><div class="product-info"><div class="tag">{{ p['category'] }} · {{ p['rarity'] }}</div><h3>{{ p['name'] }}</h3><div class="price">{{ "{:,}".format(p['price']) }} <span class="coin">P</span></div></div></a></article>{% endfor %}</div>
<div id="faq" class="panel"><h2>Frequently asked questions</h2><p class="muted">Sign in with Discord to buy items. Your purchases are saved in Inventory.</p></div>
"""
@app.route("/")
def home():
    with db() as c: products=c.execute("SELECT * FROM products WHERE active=1 AND stock!=0 ORDER BY id DESC LIMIT 6").fetchall()
    return page("Home", HOME, products=products)

@app.route("/market")
def market():
    category=request.args.get("category","PS99")
    if category not in ("PS99","MM2","BetRush","Crypto"): category="PS99"
    subcategory=request.args.get("subcategory", "Pets")
    q=request.args.get("q","").strip()
    sort=request.args.get("sort","newest")
    fmt=request.args.get("format","All")
    min_price=request.args.get("min","").strip(); max_price=request.args.get("max","").strip()
    rarities=request.args.getlist("rarity"); variants=request.args.getlist("variant")
    sql="SELECT * FROM products WHERE active=1 AND stock!=0 AND category=?"; args=[category]
    if category=="PS99" and subcategory in ("Pets","Gems"):
        sql+=" AND subcategory=?"; args.append(subcategory)
    if q: sql+=" AND name LIKE ?"; args.append(f"%{q}%")
    if fmt in ("Buy now","Auctions"): sql+=" AND format=?"; args.append(fmt)
    try:
        if min_price: sql+=" AND price>=?"; args.append(max(0,int(min_price)))
        if max_price: sql+=" AND price<=?"; args.append(max(0,int(max_price)))
    except ValueError:
        min_price=max_price=""
    if rarities:
        sql+=" AND rarity IN ("+",".join("?" for _ in rarities)+")"; args.extend(rarities)
    if variants:
        sql+=" AND variant IN ("+",".join("?" for _ in variants)+")"; args.extend(variants)
    order={"newest":"id DESC","oldest":"id ASC","price_low":"price ASC","price_high":"price DESC","name":"name COLLATE NOCASE ASC"}.get(sort,"id DESC")
    with db() as c:
        products=c.execute(sql+" ORDER BY "+order,args).fetchall()
        counts={r["category"]:r["n"] for r in c.execute("SELECT category,COUNT(*) n FROM products WHERE active=1 GROUP BY category")}
        rarity_counts={r[0]:r[1] for r in c.execute("SELECT rarity,COUNT(*) FROM products WHERE active=1 AND category=? GROUP BY rarity",(category,))}
        variant_counts={r[0]:r[1] for r in c.execute("SELECT variant,COUNT(*) FROM products WHERE active=1 AND category=? GROUP BY variant",(category,))}
    rarities_all=["Godly","Ancient","Vintage","Unique","Legendary","Rare","Uncommon","Common","Titanic","Huge"]
    variants_all=["Normal","Golden","Rainbow","Shiny","Shiny Golden","Shiny Rainbow"]
    body=r"""<h1 class="market-title">Market</h1><p class="market-desc">Buy, sell and auction items. Every item is held by our trade bots.</p>
    <div class="market-tabs"><a class="active" href="{{ url_for('market',category=category) }}">Buy</a><a href="{{ url_for('market',category=category,format='Auctions') }}">Sell</a></div>
    <div class="categorybar">
      {% for cat,ico in [('PS99','🐾'),('MM2','🔪'),('BetRush','⚡'),('Crypto','₿')] %}<a class="category {% if category==cat %}active{% endif %}" href="{{ url_for('market',category=cat) }}">{{ ico }} {{ cat }} <span class="category-count">{{ counts.get(cat,0) }}</span></a>{% endfor %}
    </div>
    {% if category=='PS99' %}<div class="subcats"><a class="{% if subcategory=='Pets' %}active{% endif %}" href="{{ url_for('market',category=category,subcategory='Pets') }}">Pets</a><a class="{% if subcategory=='Gems' %}active{% endif %}" href="{{ url_for('market',category=category,subcategory='Gems') }}">💎 Gems</a></div>{% endif %}
    <div class="market-layout"><aside class="filters"><form method="get" action="{{ url_for('market') }}"><input type="hidden" name="category" value="{{ category }}"><input type="hidden" name="subcategory" value="{{ subcategory }}"><div class="searchbox"><span class="search-icon">⌕</span><input name="q" value="{{ q }}" placeholder="Search listings"></div>
    <div class="filter-label">Sort by</div><select class="filter-select" name="sort"><option value="newest" {% if sort=='newest' %}selected{% endif %}>Newest</option><option value="oldest" {% if sort=='oldest' %}selected{% endif %}>Oldest</option><option value="price_low" {% if sort=='price_low' %}selected{% endif %}>Price: Low to high</option><option value="price_high" {% if sort=='price_high' %}selected{% endif %}>Price: High to low</option><option value="name" {% if sort=='name' %}selected{% endif %}>Name</option></select>
    <div class="filter-label">Format</div><div class="segmented"><a class="{% if fmt=='All' %}active{% endif %}" href="{{ url_for('market',category=category,subcategory=subcategory) }}">All</a><a class="{% if fmt=='Buy now' %}active{% endif %}" href="{{ url_for('market',category=category,subcategory=subcategory,format='Buy now') }}">Buy now</a><a class="{% if fmt=='Auctions' %}active{% endif %}" href="{{ url_for('market',category=category,subcategory=subcategory,format='Auctions') }}">Auctions</a></div>
    <input type="hidden" name="format" value="{{ fmt }}"><div class="filter-label">Price (Points)</div><div class="price-inputs"><input name="min" type="number" min="0" value="{{ min_price }}" placeholder="Min"><span class="muted">–</span><input name="max" type="number" min="0" value="{{ max_price }}" placeholder="Max"></div>
    <div class="filter-label">Rarity</div><div class="check-list">{% for r in rarities_all %}<label class="checkrow"><span class="swatch" style="background:{{ {'Godly':'#c43d80','Ancient':'#efb91b','Vintage':'#756b48','Unique':'#858b9b','Legendary':'#a83250','Rare':'#3566b5','Uncommon':'#20c978','Common':'#aeb4c0','Titanic':'#e9c51c','Huge':'#ec4e8d'}.get(r,'#888') }}"></span>{{ r }} <span style="margin-left:auto;color:#777">{{ rarity_counts.get(r,0) }}</span><input type="checkbox" name="rarity" value="{{ r }}" {% if r in rarities %}checked{% endif %}></label>{% endfor %}</div>
    <div class="filter-label">Variant</div><div class="check-list">{% for v in variants_all %}<label class="checkrow"><span class="swatch" style="background:{{ {'Normal':'#aeb4c0','Golden':'#eac54a','Rainbow':'linear-gradient(90deg,#ff6b6b,#63d68b,#6b8cff)','Shiny':'#70c8ef','Shiny Golden':'#f2d76c','Shiny Rainbow':'#9a70f0'}.get(v,'#888') }}"></span>{{ v }} <span style="margin-left:auto;color:#777">{{ variant_counts.get(v,0) }}</span><input type="checkbox" name="variant" value="{{ v }}" {% if v in variants %}checked{% endif %}></label>{% endfor %}</div>
    <button class="btn small" style="width:100%;margin-top:14px">Apply filters</button><a class="reset" style="display:block;text-align:center" href="{{ url_for('market',category=category,subcategory=subcategory) }}">↻ Reset filters</a></form>
    </aside>
    <main><div class="results-head"><span>{{ products|length }} listings</span><div style="display:flex;align-items:center;gap:12px"><span class="muted">{% if user %}{{ '{:,}'.format(user['points']) }} P available{% else %}Login to purchase{% endif %}</span>{% if admin %}<button class="btn small" type="button" onclick="openCreateModal()">＋ Create Stuff</button>{% endif %}</div></div>
    {% if products %}<div class="product-grid">{% for p in products %}<article class="product"><a href="{{ url_for('product',pid=p['id']) }}"><div class="product-art">{% if p['category']=='BetRush' %}<img class="betrush-logo" src="{{ url_for('uploaded_file',filename='betrush_logo.webp') }}" alt="BetRush">{% elif p['image'].startswith('uploads/') %}<img src="{{ url_for('uploaded_file',filename=p['image'][8:]) }}" alt="{{ p['name'] }}">{% elif p['image'].startswith('http') %}<img src="{{ p['image'] }}" alt="{{ p['name'] }}">{% else %}<span style="font-size:62px">{{ p['image'] }}</span>{% endif %}</div></a><div class="product-info"><div class="tag">{{ p['rarity']|upper }}</div><h3>{{ p['name'] }}</h3><div class="price-line"><span class="price">{{ '{:,}'.format(p['price']) }} <span class="coin">P</span></span><span class="stock">{% if p['stock']<0 %}∞{% else %}{{ p['stock'] }} left{% endif %}</span></div><form method="post" action="{{ url_for('buy',pid=p['id']) }}"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="product-buy" {% if p['stock']==0 %}disabled{% endif %}>🛒 {% if user %}Buy now{% else %}Log in to buy{% endif %}</button></form>{% if admin %}<form method="post" action="{{ url_for('admin_product_delete',pid=p['id']) }}" onsubmit="return confirm('Permanently delete {{ p['name']|e }}?')"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="product-delete" type="submit">Delete product</button></form>{% endif %}</div></article>{% endfor %}</div>{% else %}<div class="empty">No listings found. Try changing your filters.</div>{% endif %}</main></div>
    {% if admin %}<div id="create-stuff" class="modal-backdrop" hidden onclick="if(event.target===this)closeCreateModal()"><section class="create-modal" role="dialog" aria-modal="true" aria-labelledby="create-title"><div class="modal-heading"><div><h2 id="create-title">Create Stuff</h2><p class="muted">Add a new market listing</p></div><button class="modal-close" type="button" aria-label="Close" onclick="closeCreateModal()">×</button></div><form method="post" enctype="multipart/form-data" action="{{ url_for('admin_product_add') }}"><input type="hidden" name="_csrf" value="{{ csrf }}"><div class="formgrid"><div class="field"><label>Product name</label><input name="name" maxlength="100" required placeholder="Item name"></div><div class="field"><label>Category</label><select name="category" id="new-category" required><option>PS99</option><option>MM2</option><option>BetRush</option><option>Crypto</option></select></div><div class="field"><label>Points required</label><input name="price" type="number" min="1" required placeholder="Price in points"></div><div class="field"><label>Stock quantity (-1 = unlimited)</label><input name="stock" type="number" min="-1" value="1" required></div><div class="field"><label>Product image</label><input name="image_file" type="file" accept="image/png,image/jpeg,image/webp,image/gif"><small class="muted">BetRush always uses the official BetRush logo.</small></div><div class="field"><label>PS99 section</label><select name="subcategory"><option>Pets</option><option>Gems</option></select></div><div class="field"><label>Rarity</label><select name="rarity">{% for x in rarities_all %}<option>{{ x }}</option>{% endfor %}</select></div><div class="field"><label>Variant</label><select name="variant">{% for x in variants_all %}<option>{{ x }}</option>{% endfor %}</select></div><div class="field"><label>Listing format</label><select name="format"><option>Buy now</option><option>Auctions</option></select></div></div><div class="modal-actions"><button class="btn dark" type="button" onclick="closeCreateModal()">Cancel</button><button class="btn" type="submit">Create product</button></div></form></section></div>{% endif %}
    <script>function openCreateModal(){const m=document.getElementById('create-stuff');if(m){m.hidden=false;document.body.classList.add('modal-open');const first=m.querySelector('input[name="name"]');if(first)first.focus();}}function closeCreateModal(){const m=document.getElementById('create-stuff');if(m){m.hidden=true;document.body.classList.remove('modal-open');}}document.addEventListener('keydown',e=>{if(e.key==='Escape')closeCreateModal();});document.querySelectorAll('.filters input[type=checkbox]').forEach(x=>x.addEventListener('change',()=>{}));</script>"""
    return page("Market",body,products=products,category=category,subcategory=subcategory,q=q,sort=sort,fmt=fmt,min_price=min_price,max_price=max_price,rarities=rarities,variants=variants,rarities_all=rarities_all,variants_all=variants_all,rarity_counts=rarity_counts,variant_counts=variant_counts,counts=counts,csrf=csrf())

@app.route("/product/<int:pid>")
def product(pid):
    with db() as c: p=c.execute("SELECT * FROM products WHERE id=? AND active=1",(pid,)).fetchone()
    if not p: abort(404)
    body=r"""<div class="panel" style="max-width:850px;margin:55px auto;display:grid;grid-template-columns:minmax(180px,280px) 1fr;gap:25px;align-items:center"><div class="product-art" style="height:260px;border-radius:14px">{% if p['category']=='BetRush' %}<img class="betrush-logo" src="{{ url_for('uploaded_file',filename='betrush_logo.webp') }}">{% elif p['image'].startswith('uploads/') %}<img src="{{ url_for('uploaded_file',filename=p['image'][8:]) }}">{% elif p['image'].startswith('http') %}<img src="{{ p['image'] }}">{% else %}<span style="font-size:100px">{{ p['image'] }}</span>{% endif %}</div><div><div class="tag">{{ p['category'] }} · {{ p['rarity'] }} · {{ p['variant'] }}</div><h1>{{ p['name'] }}</h1><h2 class="coin">{{ '{:,}'.format(p['price']) }} P</h2><p class="muted">Stock: {{ 'Unlimited' if p['stock']<0 else p['stock'] }}</p><form method="post" action="{{ url_for('buy',pid=p['id']) }}"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn" {% if p['stock']==0 %}disabled{% endif %}>Buy with points</button></form></div></div>"""
    return page(p["name"],body,p=p,csrf=csrf())

@app.route("/buy/<int:pid>",methods=["POST"])
@login_required
def buy(pid):
    uid=session["uid"]
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        p=c.execute("SELECT * FROM products WHERE id=? AND active=1",(pid,)).fetchone()
        u=c.execute("SELECT * FROM users WHERE discord_id=?",(uid,)).fetchone()
        if not p:
            flash("Product not found.","error")
        elif p["stock"]==0:
            flash("This item is out of stock.","error")
        elif u["points"]<p["price"]:
            flash("You do not have enough points.","error")
        else:
            now=int(time.time())
            c.execute("UPDATE users SET points=points-? WHERE discord_id=?",(p["price"],uid))
            if p["stock"]>0:
                new_stock=p["stock"]-1
                if new_stock==0:
                    c.execute("UPDATE products SET stock=0, active=0 WHERE id=?",(pid,))
                else:
                    c.execute("UPDATE products SET stock=? WHERE id=?",(new_stock,pid))
            c.execute("""INSERT INTO purchases(
                discord_id,product_id,product_name,price,created_at,status
            ) VALUES(?,?,?,?,?,?)""",(uid,pid,p["name"],p["price"],now,"Inventory"))
            flash("Purchase complete! The item is now in your Inventory.","success")
    return redirect(url_for("history"))

@app.route("/login")
def login():
    if not CLIENT_ID or not CLIENT_SECRET:
        flash("Discord OAuth is not configured. Please check the setup instructions.","error")
        return redirect(url_for("home"))
    state=secrets.token_urlsafe(24); session["oauth_state"]=state; session.permanent=True
    params={"client_id":CLIENT_ID,"redirect_uri":REDIRECT_URI,"response_type":"code","scope":"identify","state":state}
    return redirect("https://discord.com/oauth2/authorize?"+urllib.parse.urlencode(params))

@app.route("/callback")
def callback():
    if request.args.get("error"): flash("Discord login was cancelled.","error"); return redirect(url_for("home"))
    state=request.args.get("state","")
    if not state or not secrets.compare_digest(state,session.pop("oauth_state","")): abort(400,"OAuth state mismatch")
    code=request.args.get("code")
    if not code: abort(400)
    try:
        token=requests.post("https://discord.com/api/oauth2/token",data={
            "client_id":CLIENT_ID,"client_secret":CLIENT_SECRET,"grant_type":"authorization_code",
            "code":code,"redirect_uri":REDIRECT_URI
        },headers={"Content-Type":"application/x-www-form-urlencoded"},timeout=15).json()
        if "access_token" not in token: raise ValueError("Discord token exchange failed")
        profile=requests.get("https://discord.com/api/users/@me",headers={"Authorization":"Bearer "+token["access_token"]},timeout=15).json()
        uid=str(profile["id"]); username=profile.get("global_name") or profile["username"]
        # Preserve the Discord username separately for admin username fallback.
        avatar=("https://cdn.discordapp.com/avatars/%s/%s.png?size=128"%(uid,profile["avatar"])) if profile.get("avatar") else ""
        with db() as c:
            c.execute("""INSERT INTO users(discord_id,username,avatar,created_at) VALUES(?,?,?,?)
                         ON CONFLICT(discord_id) DO UPDATE SET username=excluded.username,avatar=excluded.avatar""",
                      (uid,profile["username"],avatar,int(time.time())))
        session.clear(); session["uid"]=uid; session.permanent=True; csrf()
        flash("Successfully logged in with Discord!","success")
        return redirect(url_for("home"))
    except Exception:
        app.logger.exception("Discord OAuth callback failed")
        flash("Discord authentication failed. Please check your OAuth settings.","error")
        return redirect(url_for("home"))

@app.route("/logout")
def logout():
    session.clear(); flash("You have been logged out.","success"); return redirect(url_for("home"))

@app.route("/account")
@login_required
def account():
    u=current_user()
    body=r"""<div class="panel" style="max-width:700px;margin:45px auto"><div class="eyebrow">MY WALLET</div><h1>{{ u['username'] }}'s account</h1><p class="muted">Discord ID: {{ u['discord_id'] }}</p><h2>Available points</h2><div class="gradient" style="font-size:48px;font-weight:900">{{ "{:,}".format(u['points']) }} P</div><p class="muted">Points are used to purchase items from the market.</p><a class="btn" href="{{ url_for('market') }}">Browse market</a></div>"""
    return page("My account",body,u=u)

@app.route("/history")
@login_required
def history():
    with db() as c:
        rows=c.execute("""
            SELECT * FROM purchases
            WHERE discord_id=? AND status IN ('Inventory','Completed')
            ORDER BY id DESC
        """,(session["uid"],)).fetchall()
    body=r"""<div class="panel">
    <div class="section-head"><h2>My Inventory</h2><span class="badge">{{ rows|length }} item{% if rows|length != 1 %}s{% endif %}</span></div>
    <p class="muted">Items you bought are stored here. Request a withdrawal when you want the item delivered.</p>
    {% if rows %}
    <div class="tablewrap"><table>
      <tr><th>Item</th><th>Price</th><th>Purchased</th><th>Action</th></tr>
      {% for r in rows %}
      <tr>
        <td><b>{{ r['product_name'] }}</b></td>
        <td class="coin">{{ "{:,}".format(r['price']) }} P</td>
        <td>{{ r['created_at']|datetime }}</td>
        <td>
          <form method="post" action="{{ url_for('withdraw_item',purchase_id=r['id']) }}">
            <input type="hidden" name="_csrf" value="{{ csrf }}">
            <button class="btn small">Withdraw</button>
          </form>
        </td>
      </tr>
      {% endfor %}
    </table></div>
    {% else %}
      <div class="empty">Your inventory is empty. Visit the market to get started.</div>
    {% endif %}
    </div>"""
    return page("Inventory",body,rows=rows,csrf=csrf())

@app.route("/withdraw/<int:purchase_id>",methods=["POST"])
@login_required
def withdraw_item(purchase_id):
    uid=session["uid"]
    with db() as c:
        item=c.execute("""
            SELECT * FROM purchases
            WHERE id=? AND discord_id=? AND status IN ('Inventory','Completed')
        """,(purchase_id,uid)).fetchone()
        if not item:
            flash("That item is no longer available in your inventory.","error")
        else:
            c.execute("""
                UPDATE purchases
                SET status='Pending Withdrawal', withdrawal_requested_at=?
                WHERE id=? AND discord_id=? AND status IN ('Inventory','Completed')
            """,(int(time.time()),purchase_id,uid))
            flash("Withdrawal request submitted. Your item has been removed from Inventory.","success")
    return redirect(url_for("history"))

@app.route("/admin")
@admin_required
def admin():
    q=request.args.get("q","")
    with db() as c:
        users=c.execute("SELECT * FROM users WHERE username LIKE ? OR discord_id LIKE ? ORDER BY created_at DESC LIMIT 100",(f"%{q}%",f"%{q}%")).fetchall()
        products=c.execute("SELECT * FROM products ORDER BY id DESC").fetchall()
        logs=c.execute("SELECT l.*,u.username FROM point_logs l LEFT JOIN users u ON u.discord_id=l.discord_id ORDER BY l.id DESC LIMIT 15").fetchall()
        withdrawal_requests=c.execute("""
            SELECT p.*, u.username
            FROM purchases p
            LEFT JOIN users u ON u.discord_id=p.discord_id
            WHERE p.status='Pending Withdrawal'
            ORDER BY p.withdrawal_requested_at DESC, p.id DESC
        """).fetchall()
        recent_sales=c.execute("""
            SELECT p.*, u.username
            FROM purchases p
            LEFT JOIN users u ON u.discord_id=p.discord_id
            WHERE p.status='Sold'
            ORDER BY COALESCE(p.completed_at,p.created_at) DESC, p.id DESC
            LIMIT 50
        """).fetchall()
    body=r"""<div class="section-head" style="margin-top:35px"><h2>Admin dashboard</h2><span class="badge">ADMIN ACCESS</span></div>
    <div class="admin-layout">
      <div class="panel admin-nav">
        <b>CONTROL PANEL</b>
        <a href="#withdrawals">Withdrawal Requests{% if withdrawal_requests %} · {{ withdrawal_requests|length }}{% endif %}</a>
        <a href="#sales">Recent Sales</a>
        <a href="#users">Users & points</a>
        <a href="#products">Products</a>
        <a href="#logs">Point logs</a>
      </div>
      <div>
        <div class="panel" id="withdrawals">
          <div class="section-head"><h2>Withdrawal Requests</h2><span class="badge">{{ withdrawal_requests|length }} pending</span></div>
          <p class="muted">Confirm a request after the item has been delivered. Cancel returns the item to the user's Inventory.</p>
          {% if withdrawal_requests %}
          <div class="tablewrap"><table>
            <tr><th>User</th><th>Item</th><th>Value</th><th>Requested</th><th>Action</th></tr>
            {% for r in withdrawal_requests %}
            <tr>
              <td>{{ r['username'] or r['discord_id'] }}</td>
              <td><b>{{ r['product_name'] }}</b></td>
              <td class="coin">{{ "{:,}".format(r['price']) }} P</td>
              <td>{{ r['withdrawal_requested_at']|datetime }}</td>
              <td>
                <div style="display:flex;gap:6px">
                  <form method="post" action="{{ url_for('admin_withdraw_confirm',purchase_id=r['id']) }}">
                    <input type="hidden" name="_csrf" value="{{ csrf }}">
                    <button class="btn small">Confirm</button>
                  </form>
                  <form method="post" action="{{ url_for('admin_withdraw_cancel',purchase_id=r['id']) }}">
                    <input type="hidden" name="_csrf" value="{{ csrf }}">
                    <button class="btn small dark">Cancel</button>
                  </form>
                </div>
              </td>
            </tr>
            {% endfor %}
          </table></div>
          {% else %}
            <div class="empty">No pending withdrawal requests.</div>
          {% endif %}
        </div>

        <div class="panel" id="sales">
          <div class="section-head"><h2>Recent Sales</h2></div>
          {% if recent_sales %}
          <div class="tablewrap"><table>
            <tr><th>User</th><th>Item</th><th>Value</th><th>Completed</th></tr>
            {% for r in recent_sales %}
            <tr><td>{{ r['username'] or r['discord_id'] }}</td><td><b>{{ r['product_name'] }}</b></td><td class="coin">{{ "{:,}".format(r['price']) }} P</td><td>{{ (r['completed_at'] or r['created_at'])|datetime }}</td></tr>
            {% endfor %}
          </table></div>
          {% else %}
            <div class="empty">No completed withdrawals yet.</div>
          {% endif %}
        </div>

        <div class="panel" id="users"><h2>Users & Point Control</h2><form method="get"><div class="field"><label>Search by Discord username or ID</label><input name="q" value="{{ q }}" placeholder="d_vconge / Discord ID"></div><button class="btn small">Search users</button></form>
        <div class="tablewrap"><table><tr><th>User</th><th>Discord ID</th><th>Points</th><th>Adjust points</th></tr>{% for u in users %}<tr><td>{{ u['username'] }}</td><td>{{ u['discord_id'] }}</td><td class="coin">{{ "{:,}".format(u['points']) }} P</td><td><form method="post" action="{{ url_for('admin_points') }}" style="display:flex;gap:5px;min-width:240px"><input type="hidden" name="_csrf" value="{{ csrf }}"><input type="hidden" name="uid" value="{{ u['discord_id'] }}"><input name="amount" type="number" required placeholder="+/- points" style="width:105px"><input name="reason" placeholder="Reason" style="width:95px"><button class="btn small">Apply</button></form></td></tr>{% endfor %}</table></div></div>

        <div class="panel" id="products"><h2>Products</h2><p class="muted">Create and manage listings from the Market page.</p><a class="btn small" href="{{ url_for('market') }}">Open Market</a>
        <h3 style="margin-top:25px">Current products</h3><div class="tablewrap"><table><tr><th>Product</th><th>Game</th><th>Price</th><th>Stock</th><th>Action</th></tr>{% for p in products %}<tr><td>{{ p['category'] }} · {{ p['name'] }}</td><td>{{ p['game'] }}</td><td>{{ "{:,}".format(p['price']) }} P</td><td>{{ p['stock'] }}</td><td><form method="post" action="{{ url_for('admin_product_toggle',pid=p['id']) }}"><input type="hidden" name="_csrf" value="{{ csrf }}"><button class="btn small dark">{{ 'Hide' if p['active'] else 'Show' }}</button></form></td></tr>{% endfor %}</table></div></div>

        <div class="panel" id="logs"><h2>Recent point activity</h2><div class="tablewrap"><table><tr><th>User</th><th>Amount</th><th>Reason</th><th>Admin ID</th></tr>{% for l in logs %}<tr><td>{{ l['username'] or l['discord_id'] }}</td><td class="coin">{{ '+' if l['amount']>0 else '' }}{{ l['amount'] }} P</td><td>{{ l['reason'] }}</td><td>{{ l['admin_id'] }}</td></tr>{% endfor %}</table></div></div>
      </div>
    </div>"""
    return page("Admin",body,users=users,products=products,logs=logs,q=q,withdrawal_requests=withdrawal_requests,recent_sales=recent_sales,csrf=csrf())

@app.route("/admin/withdraw/<int:purchase_id>/confirm",methods=["POST"])
@admin_required
def admin_withdraw_confirm(purchase_id):
    with db() as c:
        item=c.execute("SELECT product_name FROM purchases WHERE id=? AND status='Pending Withdrawal'",(purchase_id,)).fetchone()
        if not item:
            flash("Withdrawal request not found or already processed.","error")
        else:
            c.execute("""
                UPDATE purchases
                SET status='Sold', completed_at=?
                WHERE id=? AND status='Pending Withdrawal'
            """,(int(time.time()),purchase_id))
            flash(f"Withdrawal confirmed for '{item['product_name']}'. It is now in Recent Sales.","success")
    return redirect(url_for("admin")+"#withdrawals")

@app.route("/admin/withdraw/<int:purchase_id>/cancel",methods=["POST"])
@admin_required
def admin_withdraw_cancel(purchase_id):
    with db() as c:
        item=c.execute("SELECT product_name FROM purchases WHERE id=? AND status='Pending Withdrawal'",(purchase_id,)).fetchone()
        if not item:
            flash("Withdrawal request not found or already processed.","error")
        else:
            c.execute("""
                UPDATE purchases
                SET status='Inventory', withdrawal_requested_at=NULL
                WHERE id=? AND status='Pending Withdrawal'
            """,(purchase_id,))
            flash(f"Withdrawal cancelled. '{item['product_name']}' was returned to the user's Inventory.","success")
    return redirect(url_for("admin")+"#withdrawals")

@app.route("/admin/points",methods=["POST"])
@admin_required
def admin_points():
    uid=request.form.get("uid",""); reason=request.form.get("reason","Admin point adjustment")[:120]
    try: amount=int(request.form.get("amount",""))
    except ValueError: flash("Enter a valid point amount.","error"); return redirect(url_for("admin"))
    if amount==0 or abs(amount)>100000000: flash("Point amount is outside the allowed range.","error"); return redirect(url_for("admin"))
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        user=c.execute("SELECT discord_id FROM users WHERE discord_id=?",(uid,)).fetchone()
        if not user: flash("User not found.","error")
        else:
            c.execute("UPDATE users SET points=MAX(0,points+?) WHERE discord_id=?",(amount,uid))
            actual=c.execute("SELECT points FROM users WHERE discord_id=?",(uid,)).fetchone()["points"]
            c.execute("INSERT INTO point_logs(discord_id,admin_id,amount,reason,created_at) VALUES(?,?,?,?,?)",(uid,session["uid"],amount,reason,int(time.time())))
            flash(f"Points updated. Current balance: {actual:,} P","success")
    return redirect(url_for("admin"))

@app.route("/admin/product/add",methods=["POST"])
@admin_required
def admin_product_add():
    image_path="🎮"
    try:
        name=request.form.get("name","").strip()
        category=request.form.get("category","").strip()
        price=int(request.form.get("price",""))
        stock=int(request.form.get("stock","1"))
        subcategory=request.form.get("subcategory","Pets")
        rarity=request.form.get("rarity","Common")
        variant=request.form.get("variant","Normal")
        fmt=request.form.get("format","Buy now")
        if category not in ("PS99","MM2","BetRush","Crypto") or not name or len(name)>100 or price<1 or price>1_000_000_000 or stock < -1:
            raise ValueError()
        if category=="BetRush":
            image_path="betrush_logo.webp"
        else:
            uploaded=request.files.get("image_file")
            if uploaded and uploaded.filename:
                safe=secure_filename(uploaded.filename)
                ext=safe.rsplit(".",1)[-1].lower() if "." in safe else ""
                if ext not in ALLOWED_IMAGE_EXTENSIONS:
                    raise ValueError("Unsupported image format")
                filename=f"{secrets.token_hex(12)}.{ext}"
                uploaded.save(os.path.join(UPLOAD_DIR,filename))
                image_path="uploads/"+filename
        if category!="PS99": subcategory="General"
        with db() as c:
            c.execute("""INSERT INTO products
                (name,game,description,price,image,stock,created_at,category,subcategory,rarity,variant,format)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",
                (name,category,"",price,image_path,stock,int(time.time()),category,subcategory,rarity,variant,fmt))
        flash(f"'{name}' has been added to {category}.","success")
    except (ValueError,TypeError):
        flash("Check the item name, category, point price, stock and image format.","error")
    return redirect(url_for("market",category=request.form.get("category","PS99")))

@app.route("/admin/product/<int:pid>/delete",methods=["POST"])
@admin_required
def admin_product_delete(pid):
    with db() as c:
        product=c.execute("SELECT image,name FROM products WHERE id=?",(pid,)).fetchone()
        if not product:
            flash("Product not found.","error")
        else:
            image=product["image"] or ""
            c.execute("DELETE FROM products WHERE id=?",(pid,))
            # Remove only locally uploaded product images; never touch the shared BetRush logo.
            if image.startswith("uploads/"):
                filename=os.path.basename(image[8:])
                if filename and filename == image[8:]:
                    try: os.remove(os.path.join(UPLOAD_DIR,filename))
                    except FileNotFoundError: pass
            flash(f"'{product['name']}' has been permanently deleted.","success")
    return redirect(url_for("market"))

@app.route("/admin/product/<int:pid>/toggle",methods=["POST"])
@admin_required
def admin_product_toggle(pid):
    with db() as c: c.execute("UPDATE products SET active=1-active WHERE id=?",(pid,))
    flash("Product visibility updated.","success"); return redirect(url_for("admin")+"#products")

@app.route("/uploads/<path:filename>")
def uploaded_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)

@app.errorhandler(403)
def forbidden(e): return page("Forbidden",'<div class="empty" style="margin:70px 0"><h2>403 · Access denied</h2>You do not have administrator access.</div>'),403

@app.errorhandler(400)
def bad_request(e): return page("Bad request",'<div class="empty" style="margin:70px 0"><h2>400 · Bad request</h2>Your request expired or was invalid. Please try again.</div>'),400

init_db()
if __name__ == "__main__":
    print("\\nBloxyShop running at http://127.0.0.1:5000")
    print("Discord OAuth redirect URI:", REDIRECT_URI)
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT",5000)), debug=False)
