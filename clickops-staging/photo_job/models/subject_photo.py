# -*- coding: utf-8 -*-
from odoo import models, fields, _

from odoo.exceptions import UserError


class PhotoSubjectPhoto(models.Model):
    _name = 'photo.subject.photo'
    _description = 'Subject Photo'
    _order = 'id desc'

    name = fields.Char(string='Title')
    subject_id = fields.Many2one('photo.subject', required=True, ondelete='cascade')
    image = fields.Binary(string='Image', attachment=True, required=True)
    notes = fields.Text()

    def action_download_photo(self):
        self.ensure_one()
        if not self.image:
            raise UserError(_("No image to download."))
        url = 'http://localhost:8071/' + '/web/image?' + 'model=photo.subject.photo&id=' + str(
            self.id) + '&field=image'
        return {
            'type': 'ir.actions.act_url',
            'url': f"{url}&download=true",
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
