# -*- coding: utf-8 -*-
import base64
import qrcode
from io import BytesIO
from qrcode.image.pil import PilImage
from odoo import models, fields, api, _

class PhotoSubject(models.Model):
    _name = 'photo.subject'
    _description = 'Photo Subject (Student)'
    _order = 'id asc'

    # ===== RELATION =====
    job_id = fields.Many2one('photo.job', required=True, ondelete='cascade', string='Photo Job')

    # ===== BASIC INFO =====
    name = fields.Char(string='Full Name', required=True)
    email = fields.Char(string='Email')
    phone = fields.Char(string='Phone')

    # ===== GUARDIAN INFO =====
    same_person = fields.Boolean(string='Subject is the same person', default=True)
    under_legal_age = fields.Boolean(string='Under legal age; parents in control', default=False)
    guardian_name = fields.Char(string='Guardian Name')
    guardian_email = fields.Char(string='Guardian Email')
    guardian_phone = fields.Char(string='Guardian Phone')
    guardian_name_1 = fields.Char(string='Guardian Name')
    guardian_email_1 = fields.Char(string='Guardian Email')
    guardian_phone_1 = fields.Char(string='Guardian Phone')

    # ===== IDENTIFIERS =====
    subject_code = fields.Char(string='Subject Code (e.g. S00001)', copy=False)
    subject_id_display = fields.Char(string='Subject ID (Display)', compute='_compute_subject_id', store=True)
    subject_id_clean = fields.Char(string='Subject ID (Clean)', compute='_compute_subject_id', store=True)

    _sql_constraints = [
        ('job_subject_code_uniq', 'unique(job_id, subject_code)', 'Subject Code must be unique per job.'),
    ]

    # ===== PUBLISHING =====
    is_published = fields.Boolean(string='Published', default=False)
    purchaser_type = fields.Selection([
        ('self', 'Self'),
        ('guardian', 'Guardian'),
    ], string='Purchaser Type', compute='_compute_purchaser_type', store=True)
    contact_ids = fields.One2many('res.partner', 'photo_subject_id', string='Contacts')


    @api.depends('under_legal_age')
    def _compute_purchaser_type(self):
        for rec in self:
            rec.purchaser_type = 'guardian' if rec.under_legal_age else 'self'

    # ===== QR CODE =====
    qr_image = fields.Binary(string='QR (Subject ID)', attachment=True)

    # ===== PHOTOS =====
    photo_ids = fields.One2many('photo.subject.photo', 'subject_id', string='Photos')

    # ===== COMPUTES =====
    @api.depends('job_id', 'subject_code')
    def _compute_subject_id(self):
        for rec in self:
            j = rec.job_id.name or ''
            s = rec.subject_code or ''
            rec.subject_id_display =  f"{j} - {self.name} - {self.email or self.phone}"
            rec.subject_id_clean = rec.subject_id_display

    # ===== CREATE & SEQUENCE =====
    @api.model
    def create(self, vals):
        # Generate per-job S-code
        if not vals.get('subject_code') and vals.get('job_id'):
            job = self.env['photo.job'].browse(vals['job_id'])
            if job.exists():
                job.subject_seq += 1
                vals['subject_code'] = f"S{job.subject_seq:05d}"
        rec = super().create(vals)
        rec._generate_qr(force=False)
        return rec

    # ===== QR GENERATION =====
    def _generate_qr(self, force=False):
        for rec in self:
            if not force and rec.qr_image:
                continue
            payload = rec.subject_id_clean or ''
            if not payload:
                continue
            qr = qrcode.QRCode(version=1, box_size=10, border=2)
            qr.add_data(payload)
            qr.make(fit=True)
            img = qr.make_image(image_factory=PilImage)
            buff = BytesIO()
            img.save(buff, format='PNG')
            rec.qr_image = base64.b64encode(buff.getvalue())
        return True

    # ===== GALLERY VIEW =====
    def action_open_gallery(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Gallery - %s') % self.name,
            'res_model': 'photo.subject.photo',
            'view_mode': 'kanban,tree,form',
            'domain': [('subject_id', '=', self.id)],
            'context': {'default_subject_id': self.id},
            'target': 'current',
        }

    # ===== STATUS HELPERS =====
    def _has_missing_info(self):
        """Return True if subject missing contact info."""
        for rec in self:
            if not (rec.email or rec.phone):
                return True
            if rec.under_legal_age and not rec.guardian_name:
                return True
        return False

    # (اختياري) استخدمه لاحقاً للحساب التلقائي في Job
    def _auto_validate_contact(self):
        """Mark subject as valid or missing info (for future automation)."""
        for rec in self:
            if rec._has_missing_info():
                rec.is_published = False
