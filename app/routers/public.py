import json
import time

from fastapi import APIRouter, Cookie, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse

from app.database import db_session
from app.utils import track, safe_json
from app.templates import base_layout, CSS

router = APIRouter()

TOTAL_LIMIT = 33   # Лимит дропа — отображается X/33
SIZES_ORDER = ["XS", "S", "M", "L", "XL"]


# ════════════════════════════════════════════════════════════
#  HELPERS
# ════════════════════════════════════════════════════════════

def _get_content() -> dict:
    with db_session() as conn:
        rows = conn.execute("SELECT key, value FROM content").fetchall()
    return dict(rows)


def _placeholder(title: str, n: int) -> str:
    return f"https://placehold.co/800x800/111111/ffffff?text={title.replace(' ', '+')}+{n}"


def _total_stock(product_id: int) -> int:
    with db_session() as conn:
        row = conn.execute(
            "SELECT COALESCE(SUM(quantity), 0) FROM sizes WHERE product_id = ?",
            (product_id,),
        ).fetchone()
    return row[0] if row else 0


def _gate_enabled(content: dict) -> bool:
    return content.get("gate_enabled", "0") == "1"


def _check_gate_session(token: str | None) -> bool:
    if not token:
        return False
    with db_session() as conn:
        row = conn.execute(
            "SELECT 1 FROM gate_sessions WHERE token = ?", (token,)
        ).fetchone()
    return row is not None


def _gate_page(error: str = "") -> str:
    error_html = f'<div class="gate-error">{error}</div>' if error else ""
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>CODE</title>
    {CSS}
</head>
<body>
<div class="gate-wrap">
    <div class="gate-logo">CODE</div>
    <div class="gate-subtitle">CODE X VLADIMIR DROP 001</div>
    <form class="gate-form" method="post" action="/gate-login">
        <input class="gate-input" type="password" name="password"
               placeholder="········" autocomplete="off" autofocus>
        {error_html}
        <button type="submit" class="btn btn-block">Войти</button>
    </form>
</div>
</body>
</html>"""


# ════════════════════════════════════════════════════════════
#  GATE
# ════════════════════════════════════════════════════════════

@router.get("/gate-login", response_class=HTMLResponse)
def gate_get():
    return HTMLResponse(_gate_page())


@router.post("/gate-login")
def gate_post(password: str = Form(...)):
    content = _get_content()
    correct = content.get("gate_password", "drop001")
    if password.strip() != correct:
        return HTMLResponse(_gate_page("Неверный пароль"), status_code=401)

    import secrets
    token = secrets.token_hex(24)
    with db_session() as conn:
        conn.execute(
            "INSERT INTO gate_sessions (token, created) VALUES (?, ?)",
            (token, int(time.time())),
        )

    resp = RedirectResponse("/", status_code=302)
    resp.set_cookie("gate_session", token, httponly=True, samesite="lax", max_age=86400 * 7)
    return resp


# ════════════════════════════════════════════════════════════
#  API — живой счётчик
# ════════════════════════════════════════════════════════════

@router.get("/api/stock/{product_id}")
def api_stock(product_id: int):
    stock = _total_stock(product_id)
    return JSONResponse({"stock": stock, "total": TOTAL_LIMIT, "sold_out": stock == 0})


# ════════════════════════════════════════════════════════════
#  ГЛАВНАЯ
# ════════════════════════════════════════════════════════════

@router.get("/", response_class=HTMLResponse)
def index(request: Request, gate_session: str = Cookie(None)):
    content = _get_content()
    if _gate_enabled(content) and not _check_gate_session(gate_session):
        return RedirectResponse("/gate-login", status_code=302)
    track(request, "view_home")

    with db_session() as conn:
        products = [dict(r) for r in conn.execute(
            "SELECT * FROM products WHERE active = 1"
        ).fetchall()]

    cards_html = ""
    for p in products:
        stock    = _total_stock(p["id"])
        sold_out = stock == 0
        images   = safe_json(p.get("images"))
        img1     = images[0] if images else _placeholder(p["title"], 1)
        img2     = images[1] if len(images) > 1 else _placeholder(p["title"], 2)

        counter_cls = (
            "stock-counter out" if sold_out
            else "stock-counter low" if stock <= 5
            else "stock-counter"
        )

        # SOLD OUT: текст по центру поверх обесцвеченного фото
        sold_out_html = '<div class="sold-out-center">SOLD OUT</div>' if sold_out else ""

        cards_html += f"""
        <a href="/product/{p['id']}" class="product-card {'sold-out' if sold_out else ''}">
            <div class="image-container">
                <div class="product-img img-default" style="background-image:url('{img1}');"></div>
                <div class="product-img img-hover"   style="background-image:url('{img2}');"></div>
                {sold_out_html}
            </div>
            <div class="product-title">{p['title']}</div>
            <div class="price-row">
                <div class="price"><span>{p['price']}</span><small> ₽</small></div>
                <span class="{counter_cls}" id="counter-{p['id']}">{stock}/{TOTAL_LIMIT}</span>
            </div>
        </a>"""

    product_ids = [p["id"] for p in products]
    live_js = f"""
    <script>
    const TOTAL = {TOTAL_LIMIT};
    const pids = {json.dumps(product_ids)};

    async function refreshCounters() {{
        for (const id of pids) {{
            try {{
                const d = await (await fetch('/api/stock/' + id)).json();
                const el = document.getElementById('counter-' + id);
                const card = el?.closest('.product-card');
                if (!el) continue;
                el.textContent = d.stock + '/' + TOTAL;
                el.className = 'stock-counter' + (d.sold_out ? ' out' : d.stock <= 5 ? ' low' : '');
                if (!card) continue;
                if (d.sold_out) {{
                    card.classList.add('sold-out');
                    card.style.pointerEvents = 'none';
                    const ic = card.querySelector('.image-container');
                    if (ic && !ic.querySelector('.sold-out-center')) {{
                        const s = document.createElement('div');
                        s.className = 'sold-out-center';
                        s.textContent = 'SOLD OUT';
                        ic.appendChild(s);
                    }}
                }} else {{
                    card.classList.remove('sold-out');
                    card.style.pointerEvents = '';
                    card.querySelector('.sold-out-center')?.remove();
                }}
            }} catch(e) {{}}
        }}
    }}
    refreshCounters();
    setInterval(refreshCounters, 30000);
    </script>"""

    body = f"""
    <div class="logo">
        <h1>CODE</h1>
        <p>CODE X VLADIMIR DROP 001</p>
    </div>
    <div class="products-grid">{cards_html}</div>
    {live_js}"""

    return HTMLResponse(base_layout(content.get("site_title", "CODE"), body, "/", content))


# ════════════════════════════════════════════════════════════
#  СУТЬ
# ════════════════════════════════════════════════════════════

@router.get("/concept", response_class=HTMLResponse)
def concept(request: Request, gate_session: str = Cookie(None)):
    content = _get_content()
    if _gate_enabled(content) and not _check_gate_session(gate_session):
        return RedirectResponse("/gate-login", status_code=302)
    track(request, "view_concept")

    raw_text = content.get(
        "concept_text",
        "Привет! Мы создаем базовые силуэты повседневной одежды в лимитированном количестве из премиальных материалов на основе твоего стиля и любви к своей родине.\n\nКогда ты взрослеешь, по-другому начинаешь воспринимать место, в котором проходили или проходят важные моменты твоей жизни — от веселого к грустному и наоборот. У многих это теплая ностальгия, кто-то нейтрален, и самая малость тех, у кого вместо первого и второго — отторжение. Мы из первых и для первых. Любовь к малой родине, к своему ремеслу, чувство стиля и понимание качества стали приоритетным фундаментом для создания этого движения."
    )
    paragraphs_html = "".join(
        f"<p>{p.strip()}</p>" for p in raw_text.split("\n\n") if p.strip()
    )

    body = f"""
    <div class="concept-page">
        <div class="concept-text">
            {paragraphs_html}
        </div>
    </div>"""

    return HTMLResponse(base_layout("Суть", body, "/concept", content))


# ════════════════════════════════════════════════════════════
#  ДОСТАВКА
# ════════════════════════════════════════════════════════════

@router.get("/delivery", response_class=HTMLResponse)
def delivery(request: Request, gate_session: str = Cookie(None)):
    content = _get_content()
    if _gate_enabled(content) and not _check_gate_session(gate_session):
        return RedirectResponse("/gate-login", status_code=302)
    track(request, "view_delivery")

    delivery_headline = content.get("delivery_headline", "CODE РАБОТАЕТ ПО СИСТЕМЕ ДРОПОВ — КАЖДЫЙ АЙТЕМ ОТШИВАЕТСЯ ПОСЛЕ СТАРТА ПРОДАЖ.")
    delivery_block1   = content.get("delivery_block1", "Оплата производится при оформлении заказа")
    delivery_block2   = content.get("delivery_block2", "После подтверждения заказа мы запускаем производство")
    delivery_block3   = content.get("delivery_block3", "Срок доставки 1.5–2 недели")
    delivery_slogan   = content.get("delivery_slogan", "КАЖДЫЙ ГОРОД —<br>СВОЙ CODE")

    body = f"""
    <div class="delivery-page">
        <div style="max-width:700px;margin:60px auto 0;text-align:center;">
            <p style="font-family:'Benzin',sans-serif;font-size:clamp(14px,2.2vw,20px);
                      text-transform:uppercase;letter-spacing:2px;line-height:1.9;color:#fff;">
                {delivery_headline}
            </p>
        </div>
        <div style="width:40px;height:1px;background:#333;margin:40px auto;"></div>
        <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));
                    gap:2px;max-width:800px;margin:0 auto;border:1px solid #1e1e1e;
                    border-radius:14px;overflow:hidden;">
            <div style="padding:32px 28px;background:#0a0a0a;border-right:1px solid #1e1e1e;">
                <div style="font-family:'Benzin',sans-serif;font-size:11px;color:#444;letter-spacing:2px;margin-bottom:14px;">01</div>
                <div style="font-family:'Benzin',sans-serif;font-size:13px;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px;">Оплата</div>
                <div style="font-family:'CourierNew',monospace;font-size:12px;color:#777;line-height:1.8;">{delivery_block1}</div>
            </div>
            <div style="padding:32px 28px;background:#0a0a0a;border-right:1px solid #1e1e1e;">
                <div style="font-family:'Benzin',sans-serif;font-size:11px;color:#444;letter-spacing:2px;margin-bottom:14px;">02</div>
                <div style="font-family:'Benzin',sans-serif;font-size:13px;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px;">Производство</div>
                <div style="font-family:'CourierNew',monospace;font-size:12px;color:#777;line-height:1.8;">{delivery_block2}</div>
            </div>
            <div style="padding:32px 28px;background:#0a0a0a;">
                <div style="font-family:'Benzin',sans-serif;font-size:11px;color:#444;letter-spacing:2px;margin-bottom:14px;">03</div>
                <div style="font-family:'Benzin',sans-serif;font-size:13px;text-transform:uppercase;letter-spacing:1px;margin-bottom:10px;">Срок</div>
                <div style="font-family:'CourierNew',monospace;font-size:12px;color:#777;line-height:1.8;">{delivery_block3}</div>
            </div>
        </div>
        <div style="text-align:center;margin:50px auto 40px;max-width:500px;">
            <div style="font-family:'Benzin',sans-serif;font-size:clamp(16px,3vw,26px);
                        text-transform:uppercase;letter-spacing:3px;line-height:1.4;">
                {delivery_slogan}
            </div>
            <div style="width:30px;height:1px;background:#333;margin:24px auto 0;"></div>
        </div>
    </div>"""

    return HTMLResponse(base_layout("Доставка", body, "/delivery", content))


# ════════════════════════════════════════════════════════════
#  КОНТАКТЫ
# ════════════════════════════════════════════════════════════

@router.get("/contacts", response_class=HTMLResponse)
def contacts(request: Request, gate_session: str = Cookie(None)):
    content = _get_content()
    if _gate_enabled(content) and not _check_gate_session(gate_session):
        return RedirectResponse("/gate-login", status_code=302)
    track(request, "view_contacts")

    body = f"""
    <div class="logo"><h1>CODE</h1></div>
    <div class="contacts-grid">
        <div>
            <div class="contact-item">
                <span class="contact-label">Instagram</span>
                <span class="contact-value">{content.get('contacts_instagram', '@code.store')}</span>
            </div>
            <div class="contact-item">
                <span class="contact-label">Telegram</span>
                <span class="contact-value">{content.get('contacts_telegram', '@code_support')}</span>
            </div>
            <div class="contact-item">
                <span class="contact-label">E-Mail</span>
                <span class="contact-value">{content.get('contacts_email', 'hello@code.store')}</span>
            </div>
            <div class="contact-item" style="border-bottom:none;">
                <span class="contact-label">{content.get('contacts_name', 'Глебов • Владимир')}</span>
                <span class="contact-value" style="color:#444;font-size:11px;">
                    ИНН: {content.get('contacts_inn', '330710583474')}
                </span>
            </div>
        </div>
        <div class="fingerprint"></div>
    </div>"""

    return HTMLResponse(base_layout("Контакты", body, "/contacts", content))


# ════════════════════════════════════════════════════════════
#  СТРАНИЦА ТОВАРА
# ════════════════════════════════════════════════════════════

@router.get("/product/{product_id}", response_class=HTMLResponse)
def product_page(request: Request, product_id: int, gate_session: str = Cookie(None)):
    content = _get_content()
    if _gate_enabled(content) and not _check_gate_session(gate_session):
        return RedirectResponse("/gate-login", status_code=302)
    track(request, f"view_product_{product_id}")

    with db_session() as conn:
        p_row = conn.execute(
            "SELECT * FROM products WHERE id = ? AND active = 1", (product_id,)
        ).fetchone()
        sizes = conn.execute(
            "SELECT size, quantity FROM sizes WHERE product_id = ?"
            " ORDER BY CASE size WHEN 'XS' THEN 1 WHEN 'S' THEN 2"
            " WHEN 'M' THEN 3 WHEN 'L' THEN 4 WHEN 'XL' THEN 5 ELSE 6 END",
            (product_id,),
        ).fetchall()

    if not p_row:
        return RedirectResponse("/", status_code=302)

    p         = dict(p_row)
    images    = safe_json(p.get("images"))
    stock     = _total_stock(product_id)
    has_stock = stock > 0

    if not images:
        images = [_placeholder(p["title"], 1)]

    counter_cls = (
        "stock-counter out" if not has_stock
        else "stock-counter low" if stock <= 5
        else "stock-counter"
    )

    thumbs_html = "".join(
        f'<div class="thumb {"active" if i==0 else ""}" onclick="changeImage(this,\'{img}\')">'
        f'<img src="{img}" alt="thumb {i+1}"></div>'
        for i, img in enumerate(images)
    )

    # ── FIX 1: показываем ВСЕ размеры которые есть у товара, не только M/L/XL ──
    sizes_html = ""
    for s in sizes:
        disabled = "disabled" if s["quantity"] == 0 else ""
        sizes_html += (
            f'<div class="size-btn {disabled}" '
            f'data-size="{s["size"]}" '
            f'onclick="selectSize(this,\'{s["size"]}\',{int(s["quantity"]>0)})">'
            f'{s["size"]}</div>'
        )
    if not sizes_html:
        sizes_html = '<div style="color:#555;font-size:12px;font-family:CourierNew,monospace;">Размеры не заданы</div>'

    # ── FIX 2: sold-out — grayscale через CSS класс на main-image и image-container ──
    sold_out_cls   = "sold-out-img" if not has_stock else ""
    sold_out_label = '<div class="sold-out-page-label">SOLD OUT</div>' if not has_stock else ""
    buy_disabled   = "disabled" if not has_stock else ""

    body = f"""
    <div class="product-page">
        <div class="gallery">
            <div class="main-image {sold_out_cls}" id="mainImgWrapper">
                <img src="{images[0]}" id="mainImgEl" alt="{p['title']}">
                {sold_out_label}
            </div>
            <div class="thumbnails">{thumbs_html}</div>
        </div>

        <div class="product-info">
            <h1>{p['title']}</h1>
            <div class="price-row">
                <div class="price"><span>{p['price']}</span><small> ₽</small></div>
                <span class="{counter_cls}" id="product-counter">{stock}/{TOTAL_LIMIT}</span>
            </div>
            <p class="product-description">{p['description']}</p>

            <div class="size-selector">
                <div class="size-title">Выберите размер</div>
                <div class="sizes-grid">{sizes_html}</div>
            </div>

            <button class="btn btn-block" onclick="buyNow()" id="buyBtn" {buy_disabled}>
                {"КУПИТЬ" if has_stock else "РАСПРОДАНО"}
            </button>
        </div>
    </div>

    <div id="orderModal" class="modal">
        <div class="modal-content">
            <h2>Оформление заказа</h2>
            <form method="post" action="/create-order" onsubmit="return validateForm()">
                <input type="hidden" name="product_id" value="{p['id']}">
                <input type="hidden" name="amount"     value="{p['price']}">
                <input type="hidden" name="size"       id="modalSize">
                <div style="margin-bottom:16px;padding:10px 14px;background:#111;border-radius:8px;
                            font-family:'CourierNew',monospace;font-size:11px;color:#555;">
                    {p['title']} &nbsp;·&nbsp; Размер: <span style="color:#fff;" id="sizeDisplay">—</span>
                </div>
                <label class="modal-field-label">Полное имя (ФИО)</label>
                <input type="text" name="full_name" placeholder="Иванов Иван Иванович" required>
                <label class="modal-field-label">Город доставки</label>
                <input type="text" name="city" placeholder="Москва" required>
                <label class="modal-field-label">Адрес доставки</label>
                <input type="text" name="address" placeholder="ул. Пушкина, д. 10, кв. 5" required>
                <label class="modal-field-label">Телефон</label>
                <input type="tel" name="phone" placeholder="+7 999 000 00 00" required>
                <label class="modal-field-label">Telegram</label>
                <input type="text" name="telegram" placeholder="@username" required>
                <div class="modal-actions">
                    <button type="submit" class="btn">Оплатить</button>
                    <button type="button" class="btn" onclick="closeModal()"
                            style="background:#111;border-color:#2a2a2a;">Отмена</button>
                </div>
            </form>
        </div>
    </div>

    <script>
    const TOTAL = {TOTAL_LIMIT};
    let selectedSize = null, selectedEl = null;

    function changeImage(thumb, src) {{
        document.getElementById('mainImgEl').src = src;
        document.querySelectorAll('.thumb').forEach(t => t.classList.remove('active'));
        thumb.classList.add('active');
    }}

    function selectSize(el, size, inStock) {{
        if (!inStock) return;
        if (selectedEl) selectedEl.classList.remove('selected');
        el.classList.add('selected');
        selectedEl = el; selectedSize = size;
        document.getElementById('modalSize').value = size;
        document.getElementById('sizeDisplay').textContent = size;
    }}

    function buyNow() {{
        if (!selectedSize) {{ alert('Выберите размер'); return; }}
        document.getElementById('orderModal').style.display = 'flex';
    }}

    function validateForm() {{
        if (!document.getElementById('modalSize').value) {{
            alert('Выберите размер'); return false;
        }}
        return true;
    }}

    function closeModal() {{
        document.getElementById('orderModal').style.display = 'none';
    }}

    window.addEventListener('click', e => {{
        if (e.target === document.getElementById('orderModal')) closeModal();
    }});

    async function refreshProductCounter() {{
        try {{
            const d = await (await fetch('/api/stock/{p["id"]}')).json();
            const el = document.getElementById('product-counter');
            if (!el) return;
            el.textContent = d.stock + '/' + TOTAL;
            el.className = 'stock-counter' + (d.sold_out ? ' out' : d.stock <= 5 ? ' low' : '');
            if (d.sold_out) {{
                document.getElementById('buyBtn').disabled = true;
                document.getElementById('buyBtn').textContent = 'РАСПРОДАНО';
                const w = document.getElementById('mainImgWrapper');
                w.classList.add('sold-out-img');
                if (!w.querySelector('.sold-out-page-label')) {{
                    const lbl = document.createElement('div');
                    lbl.className = 'sold-out-page-label';
                    lbl.textContent = 'SOLD OUT';
                    w.appendChild(lbl);
                }}
            }}
        }} catch(e) {{}}
    }}
    refreshProductCounter();
    setInterval(refreshProductCounter, 30000);
    </script>"""

    return HTMLResponse(base_layout(p["title"], body, "/", content))


# ════════════════════════════════════════════════════════════
#  СОЗДАНИЕ ЗАКАЗА
# ════════════════════════════════════════════════════════════

@router.post("/create-order")
async def create_order(
    request:    Request,
    product_id: int = Form(...),
    size:       str = Form(...),
    full_name:  str = Form(...),
    city:       str = Form(...),
    address:    str = Form(...),
    phone:      str = Form(...),
    telegram:   str = Form(...),
    amount:     int = Form(...),
):
    track(request, "order_created")
    full_address = f"{city}, {address}"

    with db_session() as conn:
        size_row = conn.execute(
            "SELECT id FROM sizes WHERE product_id = ? AND size = ? AND quantity > 0",
            (product_id, size),
        ).fetchone()

        if not size_row:
            return HTMLResponse(
                "<body style='background:#000;color:#fff;font-family:Courier New;padding:40px;'>"
                "<h2>Размер недоступен</h2><p>Вернитесь назад и выберите другой размер.</p></body>",
                status_code=409,
            )

        conn.execute("UPDATE sizes SET quantity = quantity - 1 WHERE id = ?", (size_row["id"],))
        conn.execute(
            "INSERT INTO orders (product_id, size, address, phone, telegram, amount, created)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (product_id, size, full_address, phone, f"{telegram} | {full_name}", amount, int(time.time())),
        )

    payment_url = (
        f"https://yoomoney.ru/quickpay/confirm.xml"
        f"?receiver=4100117583834369&quickpay-form=shop"
        f"&targets=CODE+hoodie&paymentType=AC&sum={amount}"
    )
    return RedirectResponse(payment_url, status_code=302)


# ════════════════════════════════════════════════════════════
#  УСПЕХ
# ════════════════════════════════════════════════════════════

@router.get("/payment/success", response_class=HTMLResponse)
def payment_success(request: Request):
    track(request, "payment_success")
    content = _get_content()

    body = """
    <div style="min-height:60vh;display:flex;align-items:center;justify-content:center;">
        <div style="text-align:center;background:#0d0d0d;border:1px solid #1e1e1e;
                    border-radius:16px;padding:50px 30px;max-width:480px;width:100%;">
            <div style="font-size:40px;margin-bottom:20px;">✓</div>
            <h1 style="font-family:'Benzin',sans-serif;font-size:24px;margin-bottom:18px;
                       text-transform:uppercase;letter-spacing:3px;">Спасибо!</h1>
            <p style="color:#666;margin-bottom:30px;font-size:13px;line-height:1.9;">
                Ваш заказ принят.<br>
                Трек-номер придёт в Telegram в течение 24 часов.
            </p>
            <a href="/" class="btn">На главную</a>
        </div>
    </div>"""

    return HTMLResponse(base_layout("Оплачено", body, "/", content))


