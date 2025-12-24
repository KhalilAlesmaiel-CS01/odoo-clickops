/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { jsonrpc } from "@web/core/network/rpc_service";

publicWidget.registry.GallerySelection = publicWidget.Widget.extend({

    selector: ".package-detail-root",

    events: {
        "click .photo-plus": "_onPhotoPlus",
        "click .photo-minus": "_onPhotoMinus",
        "click #add-to-cart": "_onAddToCart",
    },

    start() {
        this.selections = {};
        return this._super(...arguments);
    },

    _onPhotoPlus(ev) {

        const btn = $(ev.currentTarget);
        const prodId = btn.data("prod");
        const photoId = btn.data("photo");

        const section = btn.closest(".package-section");
        const max = parseInt(section.data("max"));

        if (!this.selections[prodId]) {
            this.selections[prodId] = {};
        }

        let total = 0;
        for (let pid in this.selections[prodId]) {
            total += this.selections[prodId][pid];
        }

        if (total >= max) {
            alert(`Maximum photos allowed: ${max}`);
            return;
        }

        this.selections[prodId][photoId] =
            (this.selections[prodId][photoId] || 0) + 1;

        $(`#count-${prodId}-${photoId}`).text(this.selections[prodId][photoId]);
    },

    _onPhotoMinus(ev) {
        const btn = $(ev.currentTarget);
        const prodId = btn.data("prod");
        const photoId = btn.data("photo");

        if (!this.selections[prodId] || !this.selections[prodId][photoId]) return;

        this.selections[prodId][photoId]--;

        if (this.selections[prodId][photoId] <= 0) {
            delete this.selections[prodId][photoId];
        }

        if (Object.keys(this.selections[prodId]).length === 0) {
            delete this.selections[prodId];
        }

        $(`#count-${prodId}-${photoId}`).text(
            this.selections[prodId]?.[photoId] || 0
        );
    },

    _onAddToCart() {
        jsonrpc("/gallery/add_to_cart", {
            selections: this.selections
        }).then(() => {
            window.location.href = "/shop/cart";
        });
    },

});
