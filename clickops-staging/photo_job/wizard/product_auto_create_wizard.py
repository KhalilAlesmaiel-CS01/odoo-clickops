from odoo import models, fields, api
from odoo.exceptions import UserError


class ProductAutoCreateWizard(models.Model):
    _name = "product.auto.create.wizard"
    _description = "Auto Create Products Wizard"

    category_id = fields.Many2many(
        comodel_name="product.public.category",
        relation="wizard_public_category_rel",
        string="Categories"
    )

    product_name = fields.Char(
        string="Base Product Name",
        required=True
    )

    max_count = fields.Integer(
        string="Max Products Count",
        required=True
    )
    description = fields.Text("Description")
    product_id = fields.Many2one("product.template")

    @api.constrains("max_count")
    def _check_max_count(self):
        for rec in self:
            if rec.max_count <= 0:
                raise UserError("Max count must be greater than zero.")

    def action_create_products(self):
        Product = self.env["product.template"]

        Product.create({
            "name": f"{self.product_name}",
            "public_categ_ids": self.category_id.ids,
            'max_count': self.max_count
        })

        return {
            "type": "ir.actions.client",
            "tag": "reload",
        }

    @api.model
    def create(self, vals):
        """Override create() so pressing 'Create' auto-generates the products"""
        record = super().create(vals)
        Product = self.env["product.template"]
        pp = Product.sudo().create({
            "name": f"{record.product_name}",
            "public_categ_ids": record.category_id.ids,
            'max_count': record.max_count,
        })
        print("pp", pp)
        record.product_id = pp.id
        # for cat in record.category_id.ids:
        #     cat.description = record.description

        return record

    def write(self, vals):
        # OVERRIDE
        print("vals", vals)
        print("kdmewkmdkwemfkwm", vals.get('name'))
        res = super().write(vals)
        if vals.get('product_name') or vals.get('public_categ_ids') or vals.get('max_count'):
            print("vals.get('name')", vals.get('name'))
            self.product_id.sudo().write({
                "name": f"{self.product_name}",
                "public_categ_ids": self.category_id.ids,
                'max_count': self.max_count,
            })
        return res


class InheritCategory(models.Model):
    _inherit = 'product.public.category'

    description = fields.Text("Description")
