# -*- coding: utf-8 -*-
import base64
from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PhotoWatermarkProfile(models.Model):
    _name = 'photo.watermark.profile'
    _description = 'Watermark Profile'
    _order = 'name asc'

    # ===== BASIC INFO =====
    name = fields.Char(string='Profile Name', required=True)
    active = fields.Boolean(default=True)
    description = fields.Text(string='Description')

    # ===== WATERMARK CONTENT =====
    wm_type = fields.Selection([
        ('image', 'Image Logo'),
        ('text', 'Text Overlay'),
    ], string='Type', required=True, default='image')

    image = fields.Binary(string='Watermark Image', attachment=True)
    text = fields.Char(string='Watermark Text')
    font_size = fields.Integer(string='Font Size', default=18)
    opacity = fields.Float(string='Opacity (%)', default=50.0)
    rotation = fields.Float(string='Rotation (°)', default=0.0)

    # ===== PLACEMENT =====
    position = fields.Selection([
        ('top_left', 'Top Left'),
        ('top_right', 'Top Right'),
        ('bottom_left', 'Bottom Left'),
        ('bottom_right', 'Bottom Right'),
        ('center', 'Center'),
    ], string='Position', default='bottom_right', required=True)

    margin_x = fields.Integer(string='Horizontal Margin (px)', default=20)
    margin_y = fields.Integer(string='Vertical Margin (px)', default=20)

    # ===== PREVIEW FIELD =====
    preview_image = fields.Binary(string='Preview (Auto)', compute='_compute_preview', store=False)

    @api.depends('wm_type', 'image', 'text', 'opacity', 'rotation', 'position')
    def _compute_preview(self):
        """Generate a simple preview (placeholder logic for now)."""
        for rec in self:
            rec.preview_image = rec.image  # just mirror until real preview logic is added

    # ===== VALIDATION =====
    @api.constrains('wm_type', 'image', 'text')
    def _check_required_fields(self):
        for rec in self:
            if rec.wm_type == 'image' and not rec.image:
                raise UserError(_("You must upload a watermark image for type 'Image'."))
            if rec.wm_type == 'text' and not rec.text:
                raise UserError(_("You must enter a watermark text for type 'Text'."))

    def action_preview(self):
        """(Optional) Open the record in form mode for manual preview."""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'res_model': 'photo.watermark.profile',
            'view_mode': 'form',
            'res_id': self.id,
            'target': 'new',
        }
