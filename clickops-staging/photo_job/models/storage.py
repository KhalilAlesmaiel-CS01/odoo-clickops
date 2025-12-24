from odoo import models, fields,api
class SubscriptionStorage(models.Model):
    _name = 'subscription.storage'
    _description = 'Storage Usage'

    photographer_id = fields.Many2one('res.company', string='Photographer', required=True)
    total_storage = fields.Float(string='Total Storage (GB)')
    used_storage = fields.Float(string='Used Storage (GB)')
    remaining_storage = fields.Float(
        string='Remaining Storage (GB)',
        compute='_compute_remaining_storage',
        store=True
    )

    @api.depends('total_storage', 'used_storage')
    def _compute_remaining_storage(self):
        for record in self:
            record.remaining_storage = record.total_storage - record.used_storage
