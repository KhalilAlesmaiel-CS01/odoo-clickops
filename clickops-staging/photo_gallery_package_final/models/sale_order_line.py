from odoo import models, fields


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    selected_photo_ids = fields.Many2many(
        "photo.subject.photo",
        string="Selected Photos"
    )
