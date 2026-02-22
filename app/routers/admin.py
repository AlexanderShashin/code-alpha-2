import csv
import hashlib
import io
import json
import os
import secrets
import time
from datetime import datetime

from fastapi import APIRouter, Cookie, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse

from app.database import db_session, UPLOAD_DIR
from app.utils import check_session, safe_json
from app.templates import CSS

router = APIRouter(prefix="/admin")

SIZES_ORDER = ["XS", "S", "M", "L", "XL"]
MAX_IMAGES  = 8


# ════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════

def _hash(pw: str) -> str:
    return hashlib.sha256(pw.encode()).hexdigest()


def _require_auth(session: str | None):
    if not check_session(session):
        return RedirectResponse("/admin", status_code=302)
    return None


ADMIN_EXTRA_CSS = """
<style>
.img-manager { display:flex; flex-wrap:wrap; gap:10px; margin:14px 0; align-items:flex-start; }
.img-card {
    position:relative; width:96px; height:96px;
    border-radius:8px; overflow:hidden;
    border:2px solid #2a2a2a; flex-shrink:0;
    transition:border-color .2s; user-select:none;
}
.img-card img { width:100%; height:100%; object-fit:cover; display:block; }
.img-card.is-main { border-color:#fff; }
.img-card .img-actions {
    position:absolute; inset:0; background:rgba(0,0,0,.6);
    display:flex; flex-direction:column; align-items:center;
    justify-content:center; gap:5px; opacity:0; transition:opacity .2s;
}
.img-card:hover .img-actions { opacity:1; }
.img-card .img-actions button {
    background:#000; color:#fff; border:1px solid #555;
    font-family:'Benzin',sans-serif; font-size:9px;
    text-transform:uppercase; letter-spacing:1px;
    padding:4px 8px; border-radius:5px; cursor:pointer;
    width:74px; transition:background .15s;
}
.img-card .img-actions button:hover { background:#222; }
.img-card .img-actions button.del-btn { border-color:#c0392b; color:#e74c3c; }
.img-card .img-actions button.del-btn:hover { background:#c0392b; color:#fff; }
.main-badge {
    position:absolute; bottom:0; left:0; right:0;
    background:rgba(255,255,255,.18);
    font-family:'Benzin',sans-serif; font-size:8px; text-transform:uppercase;
    letter-spacing:1px; color:#fff; text-align:center; padding:3px 0;
    pointer-events:none;
}
.order-row {
    display:grid;
    grid-template-columns: 1fr 1fr 1fr auto;
    gap:12px; align-items:center;
    padding:14px 18px; background:#111;
    border:1px solid #1e1e1e; border-radius:10px; margin-bottom:8px;
}
@media(max-width:700px) { .order-row { grid-template-columns:1fr; } }
.order-meta { font-size:11px; color:#555; margin-top:2px; line-height:1.7; }
.status-badge {
    display:inline-block; padding:3px 10px; border-radius:20px;
    font-family:'Benzin',sans-serif; font-size:10px;
    text-transform:uppercase; letter-spacing:1px; margin-bottom:4px;
}
.s-new   { border:1px solid #333; color:#666; }
.s-work  { border:1px solid #2a4a6a; color:#4db8ff; }
.s-ready { border:1px solid #2a4a2a; color:#5dbb6a; }
</style>
"""


def _admin_layout(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CODE Admin — {title}</title>
    {CSS}
    {ADMIN_EXTRA_CSS}
    <style>
        /* Фикс для админки */
        body {{
            display: block;
            background: #000;
        }}
        .admin-wrapper {{
            width: 100%;
            max-width: 1200px;
            margin: 0 auto;
            padding: 0 20px;
        }}
        @media (max-width: 768px) {{
            .admin-wrapper {{
                padding: 0 15px;
            }}
        }}
        .container {{
            width: 100% !important;
            max-width: 960px !important;
            margin: 0 auto !important;
        }}
    </style>
</head>
<body>
    <div class="admin-wrapper">
        <div class="container">
            {body}
        </div>
    </div>
</body>
</html>"""


def _sizes_inputs_html(values: dict = None) -> str:
    if values is None:
        values = {}
    return "".join(
        f'<div class="size-input"><label>{s}</label>'
        f'<input type="number" name="size_{s}" value="{values.get(s, 0)}" min="0"></div>'
        for s in SIZES_ORDER
    )


def _image_manager_js(existing_images: list) -> str:
    return f"""
<script>
let imgList = {json.dumps(existing_images)};
const newFiles = {{}};
let deleteList = [];

function renderImgManager() {{
    const mgr = document.getElementById('imgManager');
    if (!mgr) return;
    mgr.innerHTML = '';
    imgList.forEach((url, idx) => {{
        const card = document.createElement('div');
        card.className = 'img-card' + (idx === 0 ? ' is-main' : '');
        card.dataset.idx = idx;
        card.draggable = true;

        const img = document.createElement('img');
        img.src = url;
        card.appendChild(img);

        if (idx === 0) {{
            const badge = document.createElement('div');
            badge.className = 'main-badge';
            badge.textContent = 'Главное';
            card.appendChild(badge);
        }}

        const acts = document.createElement('div');
        acts.className = 'img-actions';

        if (idx !== 0) {{
            const mkMain = document.createElement('button');
            mkMain.type = 'button';
            mkMain.textContent = '★ Главное';
            mkMain.onclick = () => {{ const [item] = imgList.splice(idx, 1); imgList.unshift(item); renderImgManager(); }};
            acts.appendChild(mkMain);
        }}

        const del = document.createElement('button');
        del.type = 'button';
        del.className = 'del-btn';
        del.textContent = '✕ Удалить';
        del.onclick = () => {{
            if (!url.startsWith('blob:')) deleteList.push(url);
            else delete newFiles[url];
            imgList.splice(idx, 1);
            renderImgManager();
        }};
        acts.appendChild(del);
        card.appendChild(acts);

        card.addEventListener('dragstart', e => {{ e.dataTransfer.setData('text/plain', String(idx)); card.style.opacity='.4'; }});
        card.addEventListener('dragend',   () => {{ card.style.opacity='1'; }});
        card.addEventListener('dragover',  e => e.preventDefault());
        card.addEventListener('drop', e => {{
            e.preventDefault();
            const from = parseInt(e.dataTransfer.getData('text/plain'));
            const to   = parseInt(card.dataset.idx);
            if (from === to) return;
            const [moved] = imgList.splice(from, 1);
            imgList.splice(to, 0, moved);
            renderImgManager();
        }});

        mgr.appendChild(card);
    }});
}}

function addImages(input) {{
    Array.from(input.files).forEach(file => {{
        if (imgList.length >= {MAX_IMAGES}) return;
        const blobUrl = URL.createObjectURL(file);
        newFiles[blobUrl] = file;
        imgList.push(blobUrl);
    }});
    input.value = '';
    renderImgManager();
}}

function prepareSubmit() {{
    const existingOrder = imgList.filter(u => !u.startsWith('blob:')).join(',');
    document.getElementById('imagesOrder').value  = existingOrder;
    document.getElementById('imagesDelete').value = deleteList.join(',');
    const dt = new DataTransfer();
    imgList.filter(u => u.startsWith('blob:')).forEach(u => {{ if (newFiles[u]) dt.items.add(newFiles[u]); }});
    const fi = document.querySelector('input[name="new_images"]');
    if (fi) fi.files = dt.files;
    return true;
}}

renderImgManager();
</script>"""


# ════════════════════════════════════════════════════════════
#  LOGIN / LOGOUT
# ════════════════════════════════════════════════════════════

@router.get("", response_class=HTMLResponse)
def login_page():
    body = """
    <div style="min-height:100vh;display:flex;align-items:center;justify-content:center;">
        <div class="admin-card" style="width:100%;max-width:360px;padding:36px;">
            <h1 style="text-align:center;margin-bottom:28px;font-size:18px;letter-spacing:3px;">ADMIN</h1>
            <form method="post" action="/admin/login">
                <div class="form-group"><label>Логин</label><input name="login" required autofocus></div>
                <div class="form-group"><label>Пароль</label>
                    <input type="password" name="password" required></div>
                <button type="submit" class="btn btn-block">Войти</button>
            </form>
        </div>
    </div>"""
    return HTMLResponse(_admin_layout("Вход", body))


@router.post("/login")
def login(login: str = Form(...), password: str = Form(...)):
    with db_session() as conn:
        user = conn.execute(
            "SELECT id FROM users WHERE login=? AND password=?",
            (login, _hash(password)),
        ).fetchone()
    if not user:
        return RedirectResponse("/admin", status_code=302)
    token = secrets.token_hex(32)
    with db_session() as conn:
        conn.execute("INSERT INTO sessions (token, created) VALUES (?,?)", (token, int(time.time())))
    resp = RedirectResponse("/admin/dashboard", status_code=302)
    resp.set_cookie("session", token, httponly=True, samesite="lax")
    return resp


@router.get("/logout")
def logout(session: str = Cookie(None)):
    with db_session() as conn:
        conn.execute("DELETE FROM sessions WHERE token=?", (session,))
    resp = RedirectResponse("/admin", status_code=302)
    resp.delete_cookie("session")
    return resp


# ════════════════════════════════════════════════════════════
#  DASHBOARD
# ════════════════════════════════════════════════════════════

@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(session: str = Cookie(None)):
    if r := _require_auth(session):
        return r

    now = int(time.time())
    with db_session() as conn:
        tv  = conn.execute("SELECT COUNT(*) FROM analytics").fetchone()[0]
        td  = conn.execute("SELECT COUNT(*) FROM analytics WHERE ts>?", (now-86400,)).fetchone()[0]
        onl = conn.execute("SELECT COUNT(DISTINCT ip) FROM analytics WHERE ts>?", (now-300,)).fetchone()[0]
        tot = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        cnt = dict(conn.execute("SELECT key, value FROM content").fetchall())
        prods = [dict(r) for r in conn.execute("SELECT * FROM products ORDER BY id").fetchall()]
        ords  = [dict(r) for r in conn.execute(
            "SELECT o.*, p.title as ptitle FROM orders o "
            "LEFT JOIN products p ON o.product_id=p.id ORDER BY o.id DESC LIMIT 60"
        ).fetchall()]

    gate_on  = cnt.get("gate_enabled", "0") == "1"
    gate_pwd = cnt.get("gate_password", "drop001")

    # ── Products ──
    prod_html = ""
    for p in prods:
        with db_session() as conn:
            stk = conn.execute("SELECT COALESCE(SUM(quantity),0) FROM sizes WHERE product_id=?", (p["id"],)).fetchone()[0]
        imgs    = safe_json(p.get("images"))
        preview = imgs[0] if imgs else "https://placehold.co/54x54/111/555?text=X"
        prod_html += f"""
        <div class="admin-card" style="display:flex;align-items:center;gap:14px;flex-wrap:wrap;margin-bottom:8px;">
            <img src="{preview}" style="width:54px;height:54px;border-radius:7px;object-fit:cover;flex-shrink:0;">
            <div style="flex:1;min-width:100px;">
                <b style="font-family:'Benzin',sans-serif;font-size:12px;">{p['title']}</b>
                <div style="color:#555;font-size:11px;margin-top:2px;">
                    {p['price']} ₽ · {len(imgs)} фото ·
                    <span style="color:{'#4caf50' if stk>0 else '#e53935'};">{stk} шт.</span>
                </div>
            </div>
            <div style="display:flex;gap:7px;flex-wrap:wrap;">
                <a href="/admin/product/edit/{p['id']}" class="btn btn-small">Изменить</a>
                <a href="/admin/product/toggle/{p['id']}" class="btn btn-small {'btn-danger' if p['active'] else ''}">
                    {'Деакт.' if p['active'] else 'Акт.'}</a>
                <a href="/admin/product/delete/{p['id']}" class="btn btn-small btn-danger"
                   onclick="return confirm('Удалить «{p['title']}»?')">✕</a>
            </div>
        </div>"""

    # ── Orders ──
    SL = {"new":"Принято","work":"В работе","ready":"Готово"}
    SN = {"new":"work","work":"ready","ready":"new"}
    SC = {"new":"#666","work":"#4db8ff","ready":"#5dbb6a"}
    SS = {"new":"s-new","work":"s-work","ready":"s-ready"}

    ord_html = ""
    for o in ords:
        dt  = datetime.fromtimestamp(o["created"]).strftime("%d.%m %H:%M")
        st  = o.get("status", "new")
        nxt = SN.get(st, "new")
        ord_html += f"""
        <div class="order-row">
            <div>
                <div style="font-family:'Benzin',sans-serif;font-size:12px;">
                    #{o['id']} · {o.get('ptitle') or 'Товар #'+str(o['product_id'])}
                </div>
                <div class="order-meta">{o['size']} · {o['amount']} ₽ · {dt}</div>
            </div>
            <div class="order-meta">{o['telegram']}<br>{o['phone']}</div>
            <div class="order-meta" style="word-break:break-word;">{o['address']}</div>
            <div style="display:flex;flex-direction:column;align-items:flex-end;gap:6px;">
                <span class="status-badge {SS.get(st,'s-new')}">{SL.get(st,st)}</span>
                <a href="/admin/order/status/{o['id']}/{nxt}"
                   class="btn btn-small" style="font-size:10px;padding:5px 10px;">
                   → {SL.get(nxt,'?')}</a>
            </div>
        </div>"""

    _concept_default = (
        "Привет! Мы создаем базовые силуэты повседневной одежды в лимитированном "
        "количестве из премиальных материалов на основе твоего стиля и любви к своей родине.\n\n"
        "Когда ты взрослеешь, по-другому начинаешь воспринимать место, в котором проходили "
        "или проходят важные моменты твоей жизни — от веселого к грустному и наоборот. "
        "У многих это теплая ностальгия, кто-то нейтрален, и самая малость тех, у кого вместо "
        "первого и второго — отторжение. Мы из первых и для первых. Любовь к малой родине, к "
        "своему ремеслу, чувство стиля и понимание качества стали приоритетным фундаментом "
        "для создания этого движения."
    )
    concept_text_val = cnt.get("concept_text", _concept_default)

    body = f"""
    <div style="display:flex;justify-content:space-between;align-items:center;
                flex-wrap:wrap;gap:12px;margin:22px 0 18px;">
        <h1 style="font-size:16px;letter-spacing:2px;">PANEL</h1>
        <div style="display:flex;gap:8px;">
            <a href="/" target="_blank" class="btn btn-small">Сайт ↗</a>
            <a href="/admin/logout" class="btn btn-small btn-danger">Выход</a>
        </div>
    </div>

    <div class="stats-grid">
        <div class="stat-item">Визитов<b>{tv}</b></div>
        <div class="stat-item">За 24ч<b>{td}</b></div>
        <div class="stat-item">Онлайн<b>{onl}</b></div>
        <div class="stat-item">Заказов<b>{tot}</b></div>
    </div>

    <h2 style="margin:26px 0 12px;font-size:13px;letter-spacing:2px;">ДОСТУП НА САЙТ</h2>
    <div class="admin-card" style="margin-bottom:26px;">
        <div style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:14px;margin-bottom:16px;">
            <div>
                <div style="font-family:'Benzin',sans-serif;font-size:12px;text-transform:uppercase;">Паролевый вход</div>
                <div style="font-size:11px;color:#555;margin-top:2px;">Когда включён — посетители вводят пароль</div>
            </div>
            <a href="/admin/gate-toggle" class="btn btn-small {'btn-danger' if gate_on else ''}"
               style="min-width:100px;text-align:center;">
               {'🔴 Включён' if gate_on else '⚪ Выключен'}</a>
        </div>
        <form method="post" action="/admin/gate-password"
              style="display:flex;gap:10px;flex-wrap:wrap;align-items:flex-end;">
            <div class="form-group" style="flex:1;min-width:160px;margin:0;">
                <label>Пароль для посетителей</label>
                <input name="gate_password" value="{gate_pwd}" style="letter-spacing:2px;"></div>
            <button type="submit" class="btn btn-small">Сохранить</button>
        </form>
    </div>

    <h2 style="margin:0 0 12px;font-size:13px;letter-spacing:2px;">КОНТЕНТ</h2>
    <form method="post" action="/admin/content" class="admin-card" style="margin-bottom:26px;">
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:14px;">
            <div class="form-group"><label>Название сайта</label>
                <input name="site_title" value="{cnt.get('site_title','CODE')}"></div>
            <div class="form-group"><label>ИНН</label>
                <input name="contacts_inn" value="{cnt.get('contacts_inn','')}"></div>
        </div>
        <div class="form-group"><label>Имя в контактах</label>
            <input name="contacts_name" value="{cnt.get('contacts_name','')}"></div>
        <div class="form-group"><label>Instagram</label>
            <input name="contacts_instagram" value="{cnt.get('contacts_instagram','@code.store')}" placeholder="@code.store"></div>
        <div class="form-group"><label>Telegram (поддержка)</label>
            <input name="contacts_telegram" value="{cnt.get('contacts_telegram','@code_support')}" placeholder="@code_support"></div>
        <div class="form-group"><label>E-Mail</label>
            <input name="contacts_email" value="{cnt.get('contacts_email','hello@code.store')}" placeholder="hello@code.store"></div>
        <hr style="border:none;border-top:1px solid #1e1e1e;margin:14px 0;">
        <div class="form-group"><label>Раздел «Суть» — текст (абзацы разделяйте пустой строкой)</label>
            <textarea name="concept_text" rows="6" style="resize:vertical;">{concept_text_val}</textarea></div>
        <div class="form-group"><label>Раздел «Доставка» — заголовок (верхний текст)</label>
            <input name="delivery_headline" value="{cnt.get('delivery_headline','CODE РАБОТАЕТ ПО СИСТЕМЕ ДРОПОВ — КАЖДЫЙ АЙТЕМ ОТШИВАЕТСЯ ПОСЛЕ СТАРТА ПРОДАЖ.')}" placeholder="CODE РАБОТАЕТ ПО СИСТЕМЕ ДРОПОВ..."></div>
        <div class="form-group"><label>Раздел «Доставка» — блок 01 (Оплата)</label>
            <input name="delivery_block1" value="{cnt.get('delivery_block1','Оплата производится при оформлении заказа')}"></div>
        <div class="form-group"><label>Раздел «Доставка» — блок 02 (Производство)</label>
            <input name="delivery_block2" value="{cnt.get('delivery_block2','После подтверждения заказа мы запускаем производство')}"></div>
        <div class="form-group"><label>Раздел «Доставка» — блок 03 (Срок)</label>
            <input name="delivery_block3" value="{cnt.get('delivery_block3','Срок доставки 1.5–2 недели')}"></div>
        <div class="form-group"><label>Раздел «Доставка» — нижний слоган</label>
            <input name="delivery_slogan" value="{cnt.get('delivery_slogan','КАЖДЫЙ ГОРОД — СВОЙ CODE')}"></div>
        <button type="submit" class="btn">Сохранить</button>
    </form>

    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <h2 style="font-size:13px;letter-spacing:2px;">ТОВАРЫ</h2>
        <a href="/admin/product/add" class="btn btn-small">+ Добавить</a>
    </div>
    <div style="margin-bottom:26px;">
        {prod_html or '<div class="admin-card" style="color:#555;">Нет товаров</div>'}
    </div>

    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;">
        <h2 style="font-size:13px;letter-spacing:2px;">ЗАКАЗЫ</h2>
        <a href="/admin/orders/export" class="btn btn-small">⬇ CSV</a>
    </div>
    <div style="margin-bottom:50px;">
        {ord_html or '<div class="admin-card" style="color:#555;">Нет заказов</div>'}
    </div>"""

    return HTMLResponse(_admin_layout("Dashboard", body))


# ════════════════════════════════════════════════════════════
#  ORDER STATUS
# ════════════════════════════════════════════════════════════

@router.get("/order/status/{oid}/{status}")
def order_status(oid: int, status: str, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    if status not in ("new", "work", "ready"):
        return RedirectResponse("/admin/dashboard", status_code=302)
    with db_session() as conn:
        conn.execute("UPDATE orders SET status=? WHERE id=?", (status, oid))
    return RedirectResponse("/admin/dashboard", status_code=302)


# ════════════════════════════════════════════════════════════
#  CSV EXPORT
# ════════════════════════════════════════════════════════════

@router.get("/orders/export")
def orders_export(session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    with db_session() as conn:
        ords = [dict(r) for r in conn.execute(
            "SELECT o.*, p.title as ptitle FROM orders o "
            "LEFT JOIN products p ON o.product_id=p.id ORDER BY o.id DESC"
        ).fetchall()]

    buf = io.StringIO()
    w   = csv.writer(buf)
    w.writerow(["#","Товар","Размер","Сумма","Статус","Адрес","Телефон","Telegram","Дата"])
    SL = {"new":"Принято","work":"В работе","ready":"Готово"}
    for o in ords:
        dt = datetime.fromtimestamp(o["created"]).strftime("%d.%m.%Y %H:%M")
        w.writerow([
            o["id"],
            o.get("ptitle") or f"#{o['product_id']}",
            o["size"], o["amount"],
            SL.get(o.get("status","new"), o.get("status","new")),
            o["address"], o["phone"], o["telegram"], dt,
        ])

    buf.seek(0)
    fname = f"orders_{datetime.now().strftime('%Y%m%d_%H%M')}.csv"
    return StreamingResponse(
        iter([buf.getvalue().encode("utf-8-sig")]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


# ════════════════════════════════════════════════════════════
#  GATE
# ════════════════════════════════════════════════════════════

@router.get("/gate-toggle")
def gate_toggle(session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    with db_session() as conn:
        cur = conn.execute("SELECT value FROM content WHERE key='gate_enabled'").fetchone()
        new = "0" if (cur and cur["value"] == "1") else "1"
        conn.execute("INSERT OR REPLACE INTO content (key,value) VALUES ('gate_enabled',?)", (new,))
    return RedirectResponse("/admin/dashboard", status_code=302)


@router.post("/gate-password")
def gate_password(gate_password: str = Form(...), session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    with db_session() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO content (key,value) VALUES ('gate_password',?)",
            (gate_password.strip(),),
        )
    return RedirectResponse("/admin/dashboard", status_code=302)


# ════════════════════════════════════════════════════════════
#  CONTENT
# ════════════════════════════════════════════════════════════

@router.post("/content")
async def save_content(request: Request, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    form = await request.form()
    with db_session() as conn:
        for key, value in form.items():
            conn.execute("INSERT OR REPLACE INTO content (key,value) VALUES (?,?)", (key, value))
    return RedirectResponse("/admin/dashboard", status_code=302)


# ════════════════════════════════════════════════════════════
#  PRODUCT ADD
# ════════════════════════════════════════════════════════════

@router.get("/product/add", response_class=HTMLResponse)
def add_product_page(session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    body = f"""
    <div style="margin:20px 0;"><a href="/admin/dashboard" class="btn btn-small">← Назад</a></div>
    <h1 style="margin-bottom:20px;font-size:15px;letter-spacing:2px;">НОВЫЙ ТОВАР</h1>
    <form method="post" action="/admin/product/add" enctype="multipart/form-data"
          class="admin-card" id="productForm" onsubmit="prepareSubmit()">
        <div class="form-group"><label>Название</label><input name="title" required></div>
        <div class="form-group"><label>Описание</label>
            <textarea name="description" rows="3" required></textarea></div>
        <div class="form-group"><label>Цена (₽)</label>
            <input type="number" name="price" min="1" required></div>
        <div class="form-group">
            <label>Изображения — перетаскивайте для смены порядка, первое станет главным</label>
            <div class="img-manager" id="imgManager"></div>
            <input type="hidden" name="images_order"  id="imagesOrder">
            <input type="hidden" name="images_delete" id="imagesDelete" value="">
            <div style="margin-top:10px;">
                <label class="btn btn-small" style="cursor:pointer;display:inline-block;">
                    + Добавить фото
                    <input type="file" name="new_images" accept="image/*" multiple
                           style="display:none;" onchange="addImages(this)">
                </label>
            </div>
        </div>
        <div class="form-group">
            <label>Количество по размерам</label>
            <div class="sizes-admin">{_sizes_inputs_html()}</div>
        </div>
        <button type="submit" class="btn btn-block">Создать товар</button>
    </form>
    {_image_manager_js([])}"""
    return HTMLResponse(_admin_layout("Новый товар", body))


@router.post("/product/add")
async def add_product(request: Request, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    form        = await request.form()
    title       = form.get("title", "")
    description = form.get("description", "")
    price       = int(form.get("price", 0) or 0)
    image_urls  = await _save_uploaded_images(form.getlist("new_images"), title)

    with db_session() as conn:
        conn.execute(
            "INSERT INTO products (title, description, price, images, active) VALUES (?,?,?,?,1)",
            (title, description, price, json.dumps(image_urls)),
        )
        pid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        _upsert_sizes(conn, pid, form)

    return RedirectResponse("/admin/dashboard", status_code=302)


# ════════════════════════════════════════════════════════════
#  PRODUCT EDIT
# ════════════════════════════════════════════════════════════

@router.get("/product/edit/{pid}", response_class=HTMLResponse)
def edit_product_page(pid: int, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r

    with db_session() as conn:
        p_row = conn.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        sizes = conn.execute(
            "SELECT size, quantity FROM sizes WHERE product_id=?"
            " ORDER BY CASE size WHEN 'XS' THEN 1 WHEN 'S' THEN 2 WHEN 'M' THEN 3"
            " WHEN 'L' THEN 4 WHEN 'XL' THEN 5 ELSE 6 END",
            (pid,),
        ).fetchall()

    if not p_row:
        return RedirectResponse("/admin/dashboard", status_code=302)

    p           = dict(p_row)
    images      = safe_json(p.get("images"))
    size_values = {s["size"]: s["quantity"] for s in sizes}

    body = f"""
    <div style="margin:20px 0;"><a href="/admin/dashboard" class="btn btn-small">← Назад</a></div>
    <h1 style="margin-bottom:20px;font-size:15px;letter-spacing:2px;">{p['title'].upper()}</h1>
    <form method="post" action="/admin/product/edit/{pid}" enctype="multipart/form-data"
          class="admin-card" id="productForm" onsubmit="prepareSubmit()">
        <div class="form-group"><label>Название</label>
            <input name="title" value="{p['title']}" required></div>
        <div class="form-group"><label>Описание</label>
            <textarea name="description" rows="3" required>{p['description']}</textarea></div>
        <div class="form-group"><label>Цена (₽)</label>
            <input type="number" name="price" value="{p['price']}" min="1" required></div>
        <div class="form-group">
            <label>Изображения — перетаскивайте для порядка, первое = главное</label>
            <div class="img-manager" id="imgManager"></div>
            <input type="hidden" name="images_order"  id="imagesOrder">
            <input type="hidden" name="images_delete" id="imagesDelete" value="">
            <div style="margin-top:10px;">
                <label class="btn btn-small" style="cursor:pointer;display:inline-block;">
                    + Добавить фото
                    <input type="file" name="new_images" accept="image/*" multiple
                           style="display:none;" onchange="addImages(this)">
                </label>
            </div>
        </div>
        <div class="form-group">
            <label>Количество по размерам</label>
            <div class="sizes-admin">{_sizes_inputs_html(size_values)}</div>
        </div>
        <button type="submit" class="btn btn-block">Сохранить</button>
    </form>
    {_image_manager_js(images)}"""
    return HTMLResponse(_admin_layout(f"Ред. {p['title']}", body))


@router.post("/product/edit/{pid}")
async def edit_product(pid: int, request: Request, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    form        = await request.form()
    title       = form.get("title", "")
    description = form.get("description", "")
    price       = int(form.get("price", 0) or 0)

    with db_session() as conn:
        p_row = conn.execute("SELECT images FROM products WHERE id=?", (pid,)).fetchone()
    current = safe_json(p_row["images"]) if p_row else []

    # Удалить помеченные
    del_set   = set(filter(None, (form.get("images_delete") or "").split(",")))
    remaining = [img for img in current if img not in del_set]
    for url in del_set:
        _delete_image_files([url])

    # Применить порядок
    order_str = (form.get("images_order") or "").strip()
    if order_str:
        ordered = [u for u in order_str.split(",") if u in remaining]
        for img in remaining:
            if img not in ordered:
                ordered.append(img)
        remaining = ordered

    # Добавить новые
    new_urls     = await _save_uploaded_images(form.getlist("new_images"), title)
    final_images = remaining + new_urls

    if not final_images:
        slug = title.replace(" ", "+")
        final_images = [
            f"https://placehold.co/800x800/111/fff?text={slug}+1",
            f"https://placehold.co/800x800/222/fff?text={slug}+2",
        ]

    with db_session() as conn:
        conn.execute(
            "UPDATE products SET title=?,description=?,price=?,images=? WHERE id=?",
            (title, description, price, json.dumps(final_images), pid),
        )
        _upsert_sizes(conn, pid, form)

    return RedirectResponse("/admin/dashboard", status_code=302)


@router.get("/product/toggle/{pid}")
def toggle_product(pid: int, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    with db_session() as conn:
        conn.execute("UPDATE products SET active = 1 - active WHERE id=?", (pid,))
    return RedirectResponse("/admin/dashboard", status_code=302)


@router.get("/product/delete/{pid}")
def delete_product(pid: int, session: str = Cookie(None)):
    if r := _require_auth(session):
        return r
    with db_session() as conn:
        p_row = conn.execute("SELECT images FROM products WHERE id=?", (pid,)).fetchone()
        if p_row:
            _delete_image_files(safe_json(p_row["images"]))
        conn.execute("DELETE FROM products WHERE id=?", (pid,))
    return RedirectResponse("/admin/dashboard", status_code=302)


# ════════════════════════════════════════════════════════════
#  PRIVATE HELPERS
# ════════════════════════════════════════════════════════════

async def _save_uploaded_images(files, title: str) -> list[str]:
    urls = []
    for i, file in enumerate(files[:MAX_IMAGES]):
        if not (hasattr(file, "filename") and file.filename):
            continue
        ext      = os.path.splitext(file.filename)[1].lower() or ".jpg"
        filename = f"prod_{int(time.time())}_{i}{ext}"
        path     = os.path.join(UPLOAD_DIR, filename)
        data     = await file.read()
        if not data:
            continue
        with open(path, "wb") as f:
            f.write(data)
        urls.append(f"/static/uploads/{filename}")
    return urls


def _upsert_sizes(conn, pid: int, form) -> None:
    for size in SIZES_ORDER:
        qty      = int(form.get(f"size_{size}", 0) or 0)
        existing = conn.execute(
            "SELECT id FROM sizes WHERE product_id=? AND size=?", (pid, size)
        ).fetchone()
        if existing:
            if qty > 0:
                conn.execute("UPDATE sizes SET quantity=? WHERE id=?", (qty, existing["id"]))
            else:
                conn.execute("DELETE FROM sizes WHERE id=?", (existing["id"],))
        elif qty > 0:
            conn.execute(
                "INSERT INTO sizes (product_id, size, quantity) VALUES (?,?,?)", (pid, size, qty)
            )


def _delete_image_files(urls: list) -> None:
    for url in urls:
        if url and url.startswith("/static/uploads/"):
            path = os.path.join("static", "uploads", os.path.basename(url))
            try:
                os.remove(path)
            except OSError:
                pass


