from odoo import models, fields


class ProductTemplate(models.Model):
    _inherit = 'product.template'
    max_count = fields.Integer("Max selectable", default=1)
