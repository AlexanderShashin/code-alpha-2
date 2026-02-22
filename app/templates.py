FONTS = ""

CSS = """
<style>
@font-face {
    font-family: 'Benzin';
    src: url('/static/benzin-bold.otf') format('opentype');
    font-weight: bold;
    font-style: normal;
}
@font-face {
    font-family: 'CourierNew';
    src: url('/static/Courier New.ttf') format('truetype');
    font-weight: normal;
    font-style: normal;
}
@font-face {
    font-family: 'CourierNew';
    src: url('/static/Courier_New_Italic.ttf') format('truetype');
    font-weight: normal;
    font-style: italic;
}

*, *::before, *::after { margin: 0; padding: 0; box-sizing: border-box; }

/* Ключевое: html+body занимают всю высоту, body — flex-колонка */
html { height: 100%; }
body {
    height: 100%;
    background: #000;
    color: #fff;
    font-family: 'CourierNew', 'Courier New', Courier, monospace;
    letter-spacing: 0.4px;
    line-height: 1.6;
    display: flex;
    flex-direction: column;
}

/* Обёртка-страница — растягивается, футер прижат к низу */
.page-wrap {
    display: flex;
    flex-direction: column;
    min-height: 100vh;
}
.page-content {
    flex: 1;              /* занимает всё доступное пространство */
    width: 90%;
    max-width: 1200px;
    margin: 0 auto;
    animation: fadeUp 0.7s ease;
}
@keyframes fadeUp {
    from { opacity: 0; transform: translateY(22px); }
    to   { opacity: 1; transform: translateY(0); }
}

/* ── Loader ── */
#loader {
    position: fixed; inset: 0; background: #000; z-index: 9999;
    display: flex; flex-direction: column; align-items: center;
    justify-content: center; gap: 16px; transition: opacity 0.6s ease;
}
#loader.hidden { opacity: 0; pointer-events: none; }
#loader .loader-logo {
    font-family: 'Benzin', sans-serif;
    font-size: clamp(56px, 15vw, 130px);
    text-transform: uppercase; letter-spacing: 4px; line-height: 1;
    animation: loaderPulse 1.8s ease-in-out infinite;
}
#loader .loader-drop {
    font-family: 'CourierNew', 'Courier New', Courier, monospace;
    font-size: 12px; letter-spacing: 3px; color: #555;
}
#loader .loader-bar {
    width: 120px; height: 1px; background: #1a1a1a; margin-top: 8px;
    position: relative; overflow: hidden;
}
#loader .loader-bar::after {
    content: ''; position: absolute; left: -100%; top: 0;
    width: 100%; height: 100%; background: #fff;
    animation: loaderSlide 1.4s ease-in-out infinite;
}
@keyframes loaderPulse { 0%,100%{opacity:1} 50%{opacity:.35} }
@keyframes loaderSlide  { 0%{left:-100%} 100%{left:100%} }

/* ── Nav ── */
.nav {
    display: flex;
    justify-content: space-between;  /* Равномерно по всей ширине */
    align-items: center;
    width: 100%;                     /* На всю ширину */
    padding: 20px 0;
    font-family: 'Benzin', sans-serif;
    font-size: clamp(11px, 3vw, 13px);
    text-transform: uppercase;
    letter-spacing: 1px;
    white-space: nowrap;
    gap: 10px;                       /* Минимальный зазор */
}

/* Для мобильных - просто уменьшаем шрифт, но ширина остается 100% */
@media (max-width: 640px) {
    .nav {
        font-size: 10px;
        letter-spacing: 0.5px;
        padding: 15px 0;
        gap: 5px;
    }
}

@media (max-width: 480px) {
    .nav {
        font-size: 9px;
        gap: 3px;
    }
}

@media (max-width: 360px) {
    .nav {
        font-size: 8px;
    }
}
.nav a { color: #fff; text-decoration: none; transition: color .2s; }
.nav a:hover { color: #666; }
.nav a.active { border-bottom: 1px solid #fff; }

/* Разделитель — тонкий */
.divider { height: 1px; background: rgba(255,255,255,0.18); margin-bottom: 30px; }

/* ── Logo ── */
.logo { text-align: center; margin: 30px 0 20px; }
.logo h1 {
    font-family: 'Benzin', sans-serif;
    font-size: clamp(48px, 12vw, 150px);
    letter-spacing: 2px; text-transform: uppercase;
    display: inline-block; line-height: 1;
}
.logo p {
    font-family: 'CourierNew', 'Courier New', Courier, monospace;
    font-size: 12px; letter-spacing: 2px; text-transform: none;
    margin-top: 10px; color: #666;
}

/* ── Product grid ── */
.products-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 20px; margin: 30px 0;
}
@media (min-width: 768px)  { .products-grid { gap: 28px; margin: 40px 0; } }
@media (min-width: 1024px) { .products-grid { grid-template-columns: repeat(4, 1fr); } }

/* ── Product card ── */
.product-card {
    text-decoration: none; color: #fff; display: block;
    text-align: center; cursor: pointer; transition: transform .2s; position: relative;
}
.product-card:active { transform: scale(.98); }
.product-card.sold-out { pointer-events: none; }
.product-card.sold-out .image-container {
    filter: grayscale(100%);
    transition: filter .4s ease;
}

.sold-out-center {
    position: absolute; top: 42%; left: 50%;
    transform: translate(-50%,-50%);
    font-family: 'Benzin', sans-serif;
    font-size: clamp(12px, 3vw, 18px);
    letter-spacing: 3px; color: #fff; z-index: 10;
    text-shadow: 0 2px 14px rgba(0,0,0,.95);
    white-space: nowrap; text-transform: uppercase;
}

.image-container {
    position: relative; width: 100%; aspect-ratio: 1/1;
    margin-bottom: 10px; border-radius: 12px; overflow: hidden; background: #111;
}
@media (min-width: 768px) { .image-container { border-radius: 14px; margin-bottom: 12px; } }

.product-img {
    position: absolute; inset: 0; width: 100%; height: 100%;
    background-size: cover; background-position: center; transition: opacity .3s ease;
}
.img-default { opacity: 1; }
.img-hover   { opacity: 0; }
.product-card:not(.sold-out):hover .img-default { opacity: 0; }
.product-card:not(.sold-out):hover .img-hover   { opacity: 1; }

.product-title {
    font-family: 'Courier New', sans-serif; font-size: 13px;
    text-transform: uppercase; letter-spacing: 1.5px; margin-bottom: 5px;
}
@media (min-width: 768px) { .product-title { font-size: 15px; } }

.price-row {
    display: flex; align-items: baseline;
    justify-content: center; gap: 8px; flex-wrap: wrap;
}
.price { font-family: 'Benzin', sans-serif; font-size: 18px; text-transform: uppercase; }
@media (min-width: 768px) { .price { font-size: 22px; } }
.price span { border-bottom: 2px solid #fff; padding-bottom: 1px; }
.price small {
    font-family: 'CourierNew', 'Courier New', Courier, monospace;
    font-size: 11px; margin-left: 2px; text-transform: none;
}
.stock-counter     { font-family: 'CourierNew','Courier New',Courier,monospace; font-size: 10px; color: #666; letter-spacing: .5px; white-space: nowrap; }
.stock-counter.low { color: #c0622a; }
.stock-counter.out { color: #444; }

/* ── Product page — two-column on desktop ── */
.product-page { margin: 20px 0 40px; }
@media (min-width: 768px) {
    .product-page { display: grid; grid-template-columns: 1fr 1fr; gap: 50px; margin: 40px 0; align-items: start; }
}

/* Gallery */
.gallery { margin-bottom: 30px; }
.main-image {
    width: 100%; aspect-ratio: 1/1; border-radius: 12px;
    overflow: hidden; background: #111; margin-bottom: 12px;
    position: relative; transition: filter .4s ease;
}
@media (min-width: 768px) { .main-image { border-radius: 18px; margin-bottom: 16px; } }
.main-image img { width: 100%; height: 100%; object-fit: cover; display: block; }

/* SOLD OUT на странице товара: grayscale через класс */
.main-image.sold-out-img { filter: grayscale(100%); }
.sold-out-page-label {
    position: absolute; top: 50%; left: 50%;
    transform: translate(-50%,-50%);
    font-family: 'Benzin', sans-serif; font-size: 26px;
    letter-spacing: 4px; color: #fff; pointer-events: none;
    text-shadow: 0 0 30px rgba(0,0,0,.95); text-transform: uppercase;
}

.thumbnails { display: grid; grid-template-columns: repeat(auto-fill, minmax(65px,1fr)); gap: 8px; }
@media (min-width: 768px) { .thumbnails { grid-template-columns: repeat(auto-fill, minmax(75px,1fr)); gap: 10px; } }
.thumb {
    aspect-ratio: 1/1; border-radius: 6px; overflow: hidden;
    cursor: pointer; border: 2px solid transparent; transition: all .2s; background: #111;
}
.thumb:hover  { border-color: #fff; transform: scale(1.04); }
.thumb.active { border-color: #fff; }
.thumb img    { width: 100%; height: 100%; object-fit: cover; }

/* Product info */
.product-info { padding: 0; }
.product-info h1 {
    font-family: 'Benzin', sans-serif; font-size: 28px;
    letter-spacing: 2px; text-transform: uppercase; margin-bottom: 10px;
}
@media (min-width: 768px) { .product-info h1 { font-size: 38px; margin-bottom: 15px; } }
.product-info .price-row { justify-content: flex-start; margin-bottom: 22px; }
.product-info .price { font-size: 28px; }
@media (min-width: 768px) { .product-info .price { font-size: 36px; } }
.product-description {
    font-family: 'CourierNew','Courier New',Courier,monospace;
    color: #bbb; margin-bottom: 28px; font-size: 14px; line-height: 1.8;
}

/* Size selector */
.size-selector { margin-bottom: 28px; }
.size-title {
    font-family: 'CourierNew','Courier New',Courier,monospace;
    font-size: 11px; text-transform: uppercase; color: #666;
    margin-bottom: 14px; letter-spacing: 1px;
}
.sizes-grid { display: grid; grid-template-columns: repeat(auto-fill,minmax(64px,1fr)); gap: 10px; margin-bottom: 15px; }
.size-btn {
    background: #111; border: 1px solid #2a2a2a; color: #fff;
    padding: 12px 0; font-family: 'Benzin', sans-serif;
    font-size: 14px; text-transform: uppercase; border-radius: 10px;
    cursor: pointer; transition: all .2s; text-align: center;
}
.size-btn:hover:not(.disabled) { background:#fff; border-color:#fff; color:#000; transform:translateY(-2px); }
.size-btn.selected { background:#fff; border-color:#fff; color:#000; }
.size-btn.disabled { opacity:.22; cursor:not-allowed; text-decoration:line-through; }

/* Buttons */
.btn {
    display: inline-block; padding: 13px 26px;
    border: 1px solid #fff; background: transparent; color: #fff;
    font-family: 'Benzin', sans-serif; font-size: 13px;
    text-transform: uppercase; letter-spacing: 2px;
    border-radius: 20px; cursor: pointer; transition: all .25s;
    text-decoration: none; text-align: center;
}
@media (min-width: 768px) { .btn { padding: 15px 30px; font-size: 14px; } }
.btn:hover:not(:disabled) { background:#fff; border-color:#fff; color:#000; transform:translateY(-2px); box-shadow:0 8px 20px rgba(255,255,255,.15); }
.btn:active   { transform: translateY(0); }
.btn:disabled { opacity:.3; cursor:not-allowed; border-color:#555; }
.btn-small { padding:7px 14px; font-size:11px; border-radius:10px; }
.btn-danger { border-color:#c0392b; }
.btn-danger:hover:not(:disabled) { background:#c0392b; border-color:#c0392b; color:#fff; }
.btn-success { border-color:#27ae60; }
.btn-success:hover:not(:disabled) { background:#27ae60; border-color:#27ae60; color:#fff; }
.btn-block { width:100%; }

/* Modal */
.modal {
    display:none; position:fixed; inset:0; background:rgba(0,0,0,.96);
    align-items:center; justify-content:center; z-index:1000; padding:20px;
}
.modal-content {
    background:#0d0d0d; border:1px solid #222; border-radius:18px;
    padding:26px 20px; width:100%; max-width:440px; max-height:92vh; overflow-y:auto;
}
@media (min-width: 768px) { .modal-content { padding:32px; border-radius:20px; } }
.modal h2 {
    font-family:'Benzin',sans-serif;
    margin-bottom:20px; text-align:center; font-size:18px;
    text-transform:uppercase; letter-spacing:2px;
}
.modal-field-label {
    font-family:'CourierNew','Courier New',Courier,monospace;
    display:block; font-size:10px; color:#555; text-transform:uppercase;
    letter-spacing:1px; margin-bottom:4px; margin-top:6px;
}
.modal input {
    width:100%; background:#161616; border:1px solid #2a2a2a; color:#fff;
    padding:11px 14px; border-radius:8px; margin-bottom:2px;
    font-family:'CourierNew','Courier New',Courier,monospace; font-size:13px;
}
.modal input:focus { border-color:#555; outline:none; }
.modal-actions { display:flex; gap:10px; margin-top:16px; }
.modal-actions .btn { flex:1; }

/* Admin */
.admin-card { background:#111; border:1px solid #1e1e1e; border-radius:12px; padding:15px; transition:border-color .2s; }
@media (min-width: 768px) { .admin-card { padding:20px; border-radius:14px; } }
.admin-card:hover { border-color:#333; }

.stats-grid { display:grid; grid-template-columns:repeat(2,1fr); gap:12px; margin:20px 0; }
@media (min-width: 768px) { .stats-grid { grid-template-columns:repeat(4,1fr); gap:18px; margin:28px 0; } }
.stat-item { background:#0d0d0d; border:1px solid #1e1e1e; border-radius:10px; padding:15px; text-align:center; }
.stat-item b { display:block; font-family:'Benzin',sans-serif; font-size:26px; color:#fff; margin-top:8px; }

/* Forms */
.form-group { margin-bottom:18px; }
.form-group label {
    display:block; margin-bottom:5px; color:#666;
    font-family:'CourierNew','Courier New',Courier,monospace;
    text-transform:uppercase; font-size:10px; letter-spacing:1px;
}
.form-group input, .form-group textarea, .form-group select {
    width:100%; background:#111; border:1px solid #2a2a2a; color:#fff;
    padding:11px 13px; border-radius:7px;
    font-family:'CourierNew','Courier New',Courier,monospace; font-size:13px;
}
.form-group input:focus, .form-group textarea:focus, .form-group select:focus { border-color:#555; outline:none; }

/* Image manager (admin) */
.img-manager { display:flex; flex-wrap:wrap; gap:10px; margin:12px 0; }
.img-card {
    position:relative; width:90px; height:90px;
    border-radius:8px; overflow:hidden; border:2px solid #2a2a2a;
    cursor:pointer; transition:border-color .2s;
}
.img-card img { width:100%; height:100%; object-fit:cover; display:block; }
.img-card.main-img { border-color:#fff; }
.img-card .img-badge {
    position:absolute; bottom:0; left:0; right:0;
    background:rgba(0,0,0,.75); font-family:'Benzin',sans-serif;
    font-size:9px; text-transform:uppercase; letter-spacing:1px;
    color:#fff; text-align:center; padding:3px 0;
}
.img-card .img-del {
    position:absolute; top:3px; right:3px;
    background:#c0392b; color:#fff; border:none;
    width:20px; height:20px; border-radius:50%;
    font-size:13px; cursor:pointer; display:flex;
    align-items:center; justify-content:center; line-height:1;
    opacity:.9; transition:opacity .2s;
}
.img-card .img-del:hover { opacity:1; }
.img-card.main-img .img-badge { background:rgba(255,255,255,.25); color:#fff; }

/* Sizes admin */
.sizes-admin { display:grid; grid-template-columns:repeat(auto-fill,minmax(90px,1fr)); gap:10px; margin:14px 0; }
.size-input { background:#111; border:1px solid #2a2a2a; border-radius:7px; padding:10px; text-align:center; }
.size-input label { display:block; margin-bottom:5px; color:#fff; font-family:'Benzin',sans-serif; font-size:13px; text-transform:uppercase; }
.size-input input { width:100%; background:#000; border:1px solid #333; color:#fff; padding:7px; border-radius:5px; text-align:center; font-size:13px; }

.footer-inner {
    width: 100%;                     /* На всю ширину */
    max-width: 1200px;
    margin: 0 auto;
    display: flex;
    justify-content: space-between;  /* Левый - Центр - Правый */
    align-items: center;
    gap: 15px;
    padding: 0 15px;                 /* Небольшие отступы по краям */
    box-sizing: border-box;
}

/* Левая часть */
.footer-left {
    text-align: left;
    font-family: 'CourierNew','Courier New',Courier,monospace;
    font-size: 10px;
    color: #444;
    line-height: 1.8;
    white-space: nowrap;
    flex: 1;                         /* Равномерное распределение */
    min-width: 0;                    /* Позволяет сжиматься */
    overflow: hidden;                /* Прячем переполнение */
    text-overflow: ellipsis;         /* Добавляем ... если не влезает */
}

/* Центральная часть */
.footer-brand {
    font-family: 'Benzin', sans-serif;
    font-size: 18px;
    color: #fff;
    text-transform: uppercase;
    letter-spacing: 3px;
    white-space: nowrap;
    flex: 0 0 auto;                  /* Не растягивается, точная ширина */
}

/* Правая часть */
.footer-right {
    text-align: right;
    font-family: 'CourierNew','Courier New',Courier,monospace;
    font-size: 10px;
    color: #444;
    line-height: 1.8;
    white-space: nowrap;
    flex: 1;                         /* Равномерное распределение */
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
}

@media (max-width: 600px) {
    .footer-right {
        white-space: normal;
        font-size: 7px;
        display: flex;
        flex-direction: column;
        gap: 1px;
        align-items: flex-end;
    }
    .footer-right .sep { display: none; }
}

/* Ссылки в подвале */
.footer-link {
    color: #444;
    text-decoration: none;
    transition: color .2s;
    white-space: nowrap;
}

.footer-link:hover {
    color: #888;
}

/* Мобильная адаптация */
@media (max-width: 640px) {
    .footer-inner {
        gap: 10px;
        padding: 0 10px;
    }
    
    .footer-left,
    .footer-right {
        font-size: 8px;
    }
    
    .footer-brand {
        font-size: 14px;
        letter-spacing: 2px;
    }
}

@media (max-width: 480px) {
    .footer-inner {
        gap: 8px;
        padding: 0 8px;
    }
    
    .footer-left,
    .footer-right {
        font-size: 7px;
    }
    
    .footer-brand {
        font-size: 12px;
    }
    
    /* На очень маленьких экранах убираем имена и оставляем только ИНН */
    .footer-left .name {
        display: none;
    }
}

@media (max-width: 360px) {
    .footer-left,
    .footer-right {
        font-size: 6px;
    }
    
    .footer-brand {
        font-size: 10px;
    }
}

/* Мобильная адаптация */
@media (max-width: 640px) {
    .footer-inner {
        width: 95%;
        gap: 10px;
    }
    
    .footer-left,
    .footer-right {
        font-size: 8px;  /* Уменьшаем шрифт */
        letter-spacing: 0.3px;
    }
    
    .footer-brand {
        font-size: 14px;  /* Уменьшаем центральный логотип */
        letter-spacing: 2px;
    }
    
    /* Убираем перенос строк внутри текста */
    .footer-left br,
    .footer-right br {
        display: none;
    }
    
    /* Добавляем разделители для читаемости */
    .footer-left span.sep,
    .footer-right span.sep {
        display: inline;
    }
}

@media (max-width: 480px) {
    .footer-inner {
        gap: 8px;
    }
    
    .footer-left,
    .footer-right {
        font-size: 7px;  /* Ещё меньше для очень маленьких экранов */
    }
    
    .footer-brand {
        font-size: 12px;
    }
}

@media (max-width: 360px) {
    .footer-left,
    .footer-right {
        font-size: 6px;
    }
}
.footer-brand {
    font-family: 'Benzin', sans-serif; font-size: 18px;
    color: #fff; text-transform: uppercase; letter-spacing: 3px; text-align: center;
}
.footer-left, .footer-right {
    font-family: 'CourierNew','Courier New',Courier,monospace;
    font-size: 10px; color: #444; line-height: 1.8;
}
.footer-left  { text-align: left; }
.footer-right { text-align: right; }
.footer-link { color: #444; text-decoration: none; transition: color .2s; }
.footer-link:hover { color: #888; }

/* ── Concept ── */
.concept-page { min-height: 50vh; display:flex; flex-direction:column; justify-content:center; margin:40px 0; }
.concept-text { max-width:680px; margin:0 auto; font-size:15px; line-height:2; color:#bbb; }
.concept-text p { margin-bottom:22px; }

/* ── Delivery ── */
.delivery-page { margin: 40px 0; }
.concept-title {
    font-family:'Benzin',sans-serif; font-size:32px;
    margin-bottom:30px; text-align:center; text-transform:uppercase; letter-spacing:2px;
}
@media (min-width: 768px) { .concept-title { font-size:44px; } }

/* ── Contacts ── */
.contacts-grid { display:grid; grid-template-columns:1fr 1fr; gap:24px; margin:24px 0; align-items:start; }
.contact-item { display:flex; flex-direction:column; border-bottom:1px solid #1a1a1a; padding:14px 0; gap:3px; }
.contact-label { font-family:'Benzin',sans-serif; font-size:10px; color:#444; text-transform:uppercase; letter-spacing:1px; }
.contact-value { font-family:'CourierNew','Courier New',Courier,monospace; font-size:14px; color:#fff; }
.fingerprint {
    border-radius:12px; min-height:180px; height:100%; background:#0a0a0a;
    background-image:radial-gradient(circle at 30% 40%,#1e1e1e 1px,transparent 1px);
    background-size:16px 16px;
}

/* ── Password gate ── */
.gate-wrap {
    min-height:100vh; display:flex; flex-direction:column;
    align-items:center; justify-content:center; gap:20px; padding:40px 20px;
}
.gate-logo {
    font-family:'Benzin',sans-serif; font-size:clamp(48px,14vw,120px);
    text-transform:uppercase; letter-spacing:2px; line-height:1;
    animation:fadeUp .8s ease;
}
.gate-subtitle {
    font-family:'CourierNew','Courier New',Courier,monospace;
    font-size:11px; letter-spacing:2px; color:#555;
}
.gate-form { display:flex; flex-direction:column; gap:12px; width:100%; max-width:300px; }
.gate-input {
    background:#0d0d0d; border:1px solid #2a2a2a; color:#fff;
    padding:14px 18px; border-radius:10px;
    font-family:'CourierNew','Courier New',Courier,monospace;
    font-size:14px; text-align:center; letter-spacing:3px; outline:none;
    transition:border-color .2s;
    text-indent:3px;
}
.gate-input:focus { border-color:#666; }
.gate-error { font-family:'CourierNew','Courier New',Courier,monospace; font-size:11px; color:#c0392b; text-align:center; }

/* Блокируем авто-определение телефонов/чисел Safari */
a[href^="tel"], .footer-left, .footer-right, .contact-value,
.inn, .contact-item span {
    -webkit-touch-callout: none;
}
/* Если Safari всё равно делает ссылку — убираем стиль */
.footer-left a, .footer-right a:not(.footer-link),
.contact-value a, .inn a {
    color: inherit !important;
    text-decoration: none !important;
    pointer-events: none;
}

/* Статусы заказов */
.status-badge {
    display:inline-block; padding:3px 10px; border-radius:20px;
    font-family:'Benzin',sans-serif; font-size:10px; text-transform:uppercase; letter-spacing:1px;
}
.status-new    { background:#1a1a1a; color:#888; border:1px solid #333; }
.status-work   { background:#1a2a3a; color:#4db8ff; border:1px solid #2a4a6a; }
.status-ready  { background:#1a2a1a; color:#5dbb6a; border:1px solid #2a4a2a; }
/* Дополнительные фиксы для мобильных устройств */
@media (max-width: 480px) {
    .footer-left br, 
    .footer-right br {
        display: none;
    }
    
    .footer-left,
    .footer-right {
        display: flex;
        flex-direction: column;
        gap: 3px;
    }
}
</style>
"""


def base_layout(title: str, body: str, nav_current: str = "/", content: dict = None) -> str:
    if content is None:
        content = {}

    nav_pages = [
        ("/",         "code"),
        ("/concept",  "Суть"),
        ("/delivery", "Доставка"),
        ("/contacts", "Контакты"),
    ]
    nav_links = "".join(
        f'<a href="{url}" class="{"active" if url == nav_current else ""}">{label}</a>'
        for url, label in nav_pages
    )

    footer = f"""
    <footer class="footer">
        <div class="footer-inner">
            <div class="footer-left">
                <span class="name">{content.get("contacts_name", "Глебов • Владимир")}</span>
                <span class="sep"> · </span>
                <span class="inn">ИНН: {content.get("contacts_inn", "330710583474")}</span>
            </div>
            <div class="footer-brand">CODE</div>
            <div class="footer-right">
                <a href="#" class="footer-link">Публичная оферта</a>
                <span class="sep"> · </span>
                <a href="#" class="footer-link">Политика конфиденциальности</a>
            </div>
        </div>
    </footer>"""

    loader = """
    <div id="loader">
        <div class="loader-logo">CODE</div>
        <div class="loader-drop">CODE X VLADIMIR DROP 001</div>
        <div class="loader-bar"></div>
    </div>
    <script>
        function hideLoader() {
            var l = document.getElementById('loader');
            if (l && !l.classList.contains('hidden')) {
                l.classList.add('hidden');
                setTimeout(function(){ l.style.display='none'; }, 650);
            }
        }
        window.addEventListener('load', function() { setTimeout(hideLoader, 900); });
        setTimeout(hideLoader, 3500);
    </script>"""

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta name="format-detection" content="telephone=no, date=no, email=no, address=no">
    <title>CODE — {title}</title>
    {CSS}
</head>
<body>
    {loader}
    <div class="page-wrap">
        <div class="page-content">
            <nav class="nav">{nav_links}</nav>
            <div class="divider"></div>
            {body}
        </div>
        {footer}
    </div>
</body>
</html>"""


