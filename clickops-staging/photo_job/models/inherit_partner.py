from odoo import models, fields


class ResPartner(models.Model):
    _inherit = 'res.partner'

    plan_id = fields.Many2one('subscription.plan', string='Plan')
    status = fields.Selection([
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('expired', 'Expired')
    ], string='Status', default='active')
    signup_date = fields.Datetime(string='Signup Date', default=fields.Datetime.now)
    storage_used = fields.Float(string='Storage Used (GB)', store=True)
    domain = fields.Char(string='Domain')
    photo_subject_id = fields.Many2one('photo.subject', string='Photo Subject', ondelete='cascade')


    # @api.depends('id')
    # def _compute_storage_used(self):
    #     for partner in self:
    #         storage = self.env['subscription.storage'].search([('photographer_id', '=', partner.id)], limit=1)
    #         partner.storage_used = storage.used_storage if storage else 0.0

    def action_open_plan_settings(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Plans & Subscriptions',
            'res_model': 'subscription.plan',
            'view_mode': 'tree,form',
            'target': 'current',
        }

    def action_open_storage_policy(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Storage Policy',
            'res_model': 'subscription.storage',
            'view_mode': 'tree,form',
            'target': 'current',
        }
    #
    # def action_open_domain_settings(self):
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': 'Domain Settings',
    #         'res_model': 'domain.setting',
    #         'view_mode': 'tree,form',
    #         'target': 'current',
    #     }
