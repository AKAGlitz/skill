/* 从《魔法少女的扣扣审判》v2.12 开场白中抽出的名册轮换实现（原样保留，仅加注释）。
   依赖：DOM 中需有 #galleryScroll、.gallery-card[data-index]、.gallery-spacer、.flip-card。
   AudioManager 相关调用可删或替换，删掉不影响轮换。 */

/* ---- renderGalleryWindow ---- */
function renderGalleryWindow() {
    var wrap = document.getElementById('galleryScroll');
    if (!wrap || !GALLERY_ROLES.length) return;
    var html = '<div class="gallery-spacer"></div>';
    html += GALLERY_ROLES.map(function (role, i) {
        var cls = i === gallerySelectedIndex ? 'selected' : 'slot-side';
        return makeGalleryCard(role, i, cls);
    }).join('');
    html += '<div class="gallery-spacer"></div>';
    wrap.innerHTML = html;

    if (!window.__bgLazyTimer) {
        window.__bgLazyTimer = setTimeout(function () {
            window.__bgLazyTimer = null;
            var nodes = document.querySelectorAll('[data-bgimg],[data-bgscreen]');
            var i = 0;
            (function paint() {
                var step = 2;
                for (var j = 0; j < step && i < nodes.length; j++, i++) {
                    var el = nodes[i];
                    el.style.backgroundImage = "url('" + (el.getAttribute('data-bgimg') || el.getAttribute('data-bgscreen')) + "')";
                    el.removeAttribute('data-bgimg'); el.removeAttribute('data-bgscreen');
                }
                if (i < nodes.length) setTimeout(paint, 120);
            })();
        }, 60);
    }
    _adjustGallerySpacers();
    wrap.querySelectorAll('.gallery-card').forEach(function (card) {
        var flip = card.querySelector('.flip-card');
        setupFlipCard(flip, card);
        card.addEventListener('click', function (e) {
            if (e.target && e.target.closest && e.target.closest('.contract-btn')) return;
            var idx = parseInt(card.getAttribute('data-index'), 10) || 0;
            if (idx !== gallerySelectedIndex) {
                e.preventDefault();
                e.stopPropagation();
                selectGalleryCard(idx, true);
            } else {
                _resetCardFlipsExcept(card);
            }
        }, true);
    });
    setTimeout(function () { _scrollToCard(gallerySelectedIndex, false); }, 30);
}

/* ---- _adjustGallerySpacers ---- */
function _adjustGallerySpacers() {
    var wrap = document.getElementById('galleryScroll');
    if (!wrap) return;
    var picker = wrap.closest('.gallery-picker') || wrap.parentElement;
    var containerW = picker ? picker.clientWidth : wrap.clientWidth;
    var firstCard = wrap.querySelector('.gallery-card');
    var cardW = firstCard ? firstCard.offsetWidth : 220;
    var spacerW = Math.max(0, (containerW - cardW) / 2);
    var spacers = wrap.querySelectorAll('.gallery-spacer');
    spacers.forEach(function (s) { s.style.width = spacerW + 'px'; });
    wrap.style.scrollPadding = '0 ' + spacerW + 'px';
}

/* ---- _updateCardClasses ---- */
function _updateCardClasses() {
    var wrap = document.getElementById('galleryScroll');
    if (!wrap) return;
    wrap.querySelectorAll('.gallery-card').forEach(function (card) {
        var idx = parseInt(card.getAttribute('data-index'), 10) || 0;
        var isSelected = (idx === gallerySelectedIndex);
        card.classList.remove('selected', 'slot-side', 'slot-far', 'slot-edge');
        card.classList.add(isSelected ? 'selected' : 'slot-side');
        var fc = card.querySelector('.flip-card');
        if (fc && fc.classList.contains('flipped') && !isSelected) fc.classList.remove('flipped');
    });
}

/* ---- _scrollToCard ---- */
function _scrollToCard(index, smooth) {
    var wrap = document.getElementById('galleryScroll');
    if (!wrap) return;
    var card = wrap.querySelector('.gallery-card[data-index="' + index + '"]');
    if (!card) return;
    if (!smooth) wrap.classList.add('no-snap');
    wrap.scrollTo({ left: card.offsetLeft - (wrap.clientWidth - card.offsetWidth) / 2, behavior: smooth ? 'smooth' : 'auto' });
    if (!smooth) setTimeout(function () { wrap.classList.remove('no-snap'); }, 50);
}

/* ---- selectGalleryCard ---- */
function selectGalleryCard(index, playSound) {
    var newIndex = modIndex(index);
    if (newIndex === gallerySelectedIndex) return;
    if (typeof AudioManager !== 'undefined' && AudioManager.stopIntroChannel) AudioManager.stopIntroChannel();
    if (playSound) AudioManager.play(AUDIO_ASSETS.flip_page, VOLUME.flip);
    gallerySelectedIndex = newIndex;
    _updateCardClasses();
    _scrollToCard(newIndex, true);
}

/* ---- moveGallerySelection ---- */
function moveGallerySelection(delta) {
    selectGalleryCard(gallerySelectedIndex + delta, true);
}

/* ---- _resetCardFlipsExcept ---- */
function _resetCardFlipsExcept(exceptCard) {
    document.querySelectorAll('#galleryScroll .gallery-card').forEach(function (card) {
        if (card === exceptCard) return;
        var fc = card.querySelector('.flip-card');
        if (fc && fc.classList.contains('flipped')) fc.classList.remove('flipped');
    });
}
