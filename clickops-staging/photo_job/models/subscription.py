from odoo import models, fields, _

from odoo.exceptions import UserError


class SubscriptionSubscription(models.Model):
    _name = 'subscription.subscription'
    _description = 'Photographer Subscription'

    photographer_id = fields.Many2one('res.company', string='Photographer', required=True)
    plan_id = fields.Many2one('subscription.plan', string='Plan', required=True)
    signup_date = fields.Datetime(string='Signup Date', default=fields.Datetime.now)
    status = fields.Selection([
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('expired', 'Expired')
    ], string='Status', default='active')
    storage_id = fields.Many2one('subscription.storage', string='Storage')

    def action_download_photo(self):
        self.ensure_one()
        if not self.image:
            raise UserError(_("No image to download."))
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content/{self.id}/image?download=true",
            'target': 'new',
        }

    def action_open_subject(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'photo.subject',
            'res_id': self.subject_id.id,
            'view_mode': 'form',
            'target': 'current',
        }

    def action_open_full_view(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': f'Preview - {self.name}',
            'res_model': 'photo.subject.photo',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
