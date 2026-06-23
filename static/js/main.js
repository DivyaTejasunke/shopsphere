/* ShopSphere front-end behavior */
(function () {
    "use strict";

    function getCsrfToken() {
        const meta = document.querySelector('meta[name="csrf-token"]');
        return meta ? meta.getAttribute("content") : "";
    }

    /* ---------------------------------------------------------------
       Bootstrap toasts: auto-init any .toast present on page load
    --------------------------------------------------------------- */
    document.addEventListener("DOMContentLoaded", function () {
        document.querySelectorAll(".toast").forEach(function (el) {
            new bootstrap.Toast(el).show();
        });
    });

    /* ---------------------------------------------------------------
       Live search suggestions (navbar)
    --------------------------------------------------------------- */
    const searchInput = document.getElementById("navSearchInput");
    const suggestionsBox = document.getElementById("searchSuggestions");
    let searchTimer = null;

    if (searchInput && suggestionsBox) {
        searchInput.addEventListener("input", function () {
            const query = this.value.trim();
            clearTimeout(searchTimer);

            if (query.length < 2) {
                suggestionsBox.classList.remove("show");
                suggestionsBox.innerHTML = "";
                return;
            }

            searchTimer = setTimeout(function () {
                fetch("/products/search-suggestions/?q=" + encodeURIComponent(query))
                    .then(function (res) { return res.json(); })
                    .then(function (data) {
                        renderSuggestions(data.results || []);
                    })
                    .catch(function () { suggestionsBox.classList.remove("show"); });
            }, 250);
        });

        document.addEventListener("click", function (e) {
            if (!suggestionsBox.contains(e.target) && e.target !== searchInput) {
                suggestionsBox.classList.remove("show");
            }
        });

        function renderSuggestions(results) {
            if (!results.length) {
                suggestionsBox.classList.remove("show");
                suggestionsBox.innerHTML = "";
                return;
            }
            suggestionsBox.innerHTML = results.map(function (item) {
                const img = item.image
                    ? '<img src="' + item.image + '" alt="">'
                    : '<div class="d-flex align-items-center justify-content-center" style="width:38px;height:38px;background:#eee;border-radius:6px;"><i class="bi bi-image text-muted"></i></div>';
                return (
                    '<a href="' + item.url + '" class="search-suggestion-item text-decoration-none">' +
                        img +
                        '<div class="flex-grow-1">' +
                            '<div class="fw-semibold small">' + item.name + "</div>" +
                            '<div class="text-muted" style="font-size:.75rem;">' + item.category + "</div>" +
                        "</div>" +
                        '<div class="fw-bold small">$' + item.price + "</div>" +
                    "</a>"
                );
            }).join("");
            suggestionsBox.classList.add("show");
        }
    }

    /* ---------------------------------------------------------------
       Quantity selectors (product detail + cart page)
       Usage: <div class="quantity-selector" data-max="N">
                  <button data-action="decrease">-</button>
                  <input type="number" name="quantity" value="1" min="1">
                  <button data-action="increase">+</button>
              </div>
    --------------------------------------------------------------- */
    document.querySelectorAll(".quantity-selector").forEach(function (selector) {
        const input = selector.querySelector("input");
        const max = parseInt(selector.dataset.max || "9999", 10);

        selector.addEventListener("click", function (e) {
            const btn = e.target.closest("button");
            if (!btn) return;
            let value = parseInt(input.value || "1", 10);
            if (btn.dataset.action === "increase") {
                value = Math.min(max, value + 1);
            } else if (btn.dataset.action === "decrease") {
                value = Math.max(1, value - 1);
            }
            input.value = value;
            input.dispatchEvent(new Event("change", { bubbles: true }));
        });
    });

    /* ---------------------------------------------------------------
       Auto-submit cart quantity updates (cart page) with a short debounce
    --------------------------------------------------------------- */
    document.querySelectorAll("form.cart-update-form").forEach(function (form) {
        const input = form.querySelector('input[name="quantity"]');
        if (!input) return;
        let timer = null;
        input.addEventListener("change", function () {
            clearTimeout(timer);
            timer = setTimeout(function () { form.requestSubmit(); }, 300);
        });
    });

    /* ---------------------------------------------------------------
       Loading indicator on form submit (checkout / longer actions)
       Usage: add class "show-loading-on-submit" to a <form>
    --------------------------------------------------------------- */
    const overlay = document.createElement("div");
    overlay.className = "loading-spinner-overlay";
    overlay.innerHTML = '<div class="spinner-border text-light" style="width:3rem;height:3rem;color:#FF6B35!important;" role="status"><span class="visually-hidden">Loading...</span></div>';
    document.body.appendChild(overlay);

    document.querySelectorAll("form.show-loading-on-submit").forEach(function (form) {
        form.addEventListener("submit", function () {
            if (form.checkValidity()) {
                overlay.classList.add("active");
            }
        });
    });

    /* ---------------------------------------------------------------
       Bootstrap client-side validation styling
       Usage: add class "needs-validation" + novalidate to a <form>
    --------------------------------------------------------------- */
    document.querySelectorAll("form.needs-validation").forEach(function (form) {
        form.addEventListener("submit", function (event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
                overlay.classList.remove("active");
            }
            form.classList.add("was-validated");
        }, false);
    });

    /* ---------------------------------------------------------------
       Product gallery thumbnail swap (product detail page)
    --------------------------------------------------------------- */
    document.querySelectorAll(".product-thumb").forEach(function (thumb) {
        thumb.addEventListener("click", function () {
            const mainImg = document.getElementById("productMainImage");
            if (!mainImg) return;
            mainImg.src = thumb.dataset.fullImage || thumb.src;
            document.querySelectorAll(".product-thumb").forEach(function (t) { t.classList.remove("active"); });
            thumb.classList.add("active");
        });
    });

    /* ---------------------------------------------------------------
       AJAX: wishlist toggle heart buttons
    --------------------------------------------------------------- */
    document.querySelectorAll(".wishlist-toggle-btn").forEach(function (btn) {
        btn.addEventListener("click", function (e) {
            e.preventDefault();
            const url = btn.dataset.url;
            fetch(url, {
                method: "POST",
                headers: { "X-CSRFToken": getCsrfToken(), "X-Requested-With": "XMLHttpRequest" },
            })
                .then(function (res) { return res.json(); })
                .then(function (data) {
                    btn.classList.toggle("active", data.in_wishlist);
                    const icon = btn.querySelector("i");
                    if (icon) {
                        icon.classList.toggle("bi-heart", !data.in_wishlist);
                        icon.classList.toggle("bi-heart-fill", data.in_wishlist);
                    }
                });
        });
    });

    /* ---------------------------------------------------------------
       AJAX: add-to-cart buttons update the navbar badge without reload
    --------------------------------------------------------------- */
    document.querySelectorAll("form.ajax-add-to-cart").forEach(function (form) {
        form.addEventListener("submit", function (e) {
            e.preventDefault();
            const formData = new FormData(form);
            fetch(form.action, {
                method: "POST",
                headers: { "X-Requested-With": "XMLHttpRequest" },
                body: formData,
            })
                .then(function (res) { return res.json(); })
                .then(function (data) {
                    if (data.success) {
                        const badge = document.getElementById("cartBadge");
                        if (badge) badge.textContent = data.cart_count;
                        showQuickToast("Added to cart!");
                    }
                })
                .catch(function () { window.location.reload(); });
        });
    });

    function showQuickToast(message) {
        const container = document.getElementById("toast-container");
        if (!container) return;
        const toastEl = document.createElement("div");
        toastEl.className = "toast align-items-center text-bg-success border-0";
        toastEl.innerHTML = '<div class="d-flex"><div class="toast-body">' + message + '</div><button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>';
        container.appendChild(toastEl);
        new bootstrap.Toast(toastEl, { delay: 2500 }).show();
        toastEl.addEventListener("hidden.bs.toast", function () { toastEl.remove(); });
    }
})();
