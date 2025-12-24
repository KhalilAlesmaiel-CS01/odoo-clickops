from odoo import models, fields

class SubscriptionPlan(models.Model):
    _name = 'subscription.plan'
    _description = 'Subscription Plan'

    name = fields.Char(string='Plan Name', required=True)
    description = fields.Text(string='Description')
    price = fields.Float(string='Monthly Price')
    storage_limit = fields.Float(string='Storage Limit (GB)')
    active = fields.Boolean(string='Active', default=True)
