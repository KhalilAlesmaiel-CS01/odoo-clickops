# -*- coding: utf-8 -*-
import base64
import io
import os
import zipfile

from odoo import _
from odoo import models, fields, api
from odoo.exceptions import UserError
from odoo.tools import ustr


class PhotoJob(models.Model):
    _name = 'photo.job'
    _description = 'Photo Job'
    _inherit = ['mail.thread', 'mail.activity.mixin']  # Activity Tab + chatter
    _order = 'id desc'

    # ===== BASIC / HEADER =====
    name = fields.Char(string='Job Code', copy=False, tracking=True)
    job_name = fields.Char(string='Job Name', required=True, tracking=True)
    description = fields.Text(string='Job Description', tracking=True)
    area = fields.Char(string='Area', tracking=True)
    shooting_date = fields.Date(string='Shooting Date', default=fields.Date.context_today)

    # Dates range (Basics + Overview)
    shooting_date_start = fields.Datetime(string='Shooting Start Date', tracking=True)
    shooting_date_end = fields.Datetime(string='Shooting End Date', tracking=True)

    # Client as partner (as per your model)
    client = fields.Many2one('res.partner', string='Client (School/Event)', tracking=True)

    # Owner
    user_id = fields.Many2one('res.users', string='Job Owner', default=lambda self: self.env.user, tracking=True)

    # Wizard defaults
    w_same_person = fields.Boolean(string='Subject is the same person', default=True)
    w_under_legal_age = fields.Boolean(string='Subject under legal age; parents in control', default=False)

    # Subjects
    subject_ids = fields.One2many('photo.subject', 'job_id', string='Subjects')
    subject_count = fields.Integer(compute='_compute_subject_stats', store=True)
    missing_info_count = fields.Integer(compute='_compute_subject_stats', store=True)

    # Internal per-job running sequence for S00000
    subject_seq = fields.Integer(default=0)
    packages = fields.Many2many("product.public.category", relation="job_category_rel", )

    # Status (updated states)
    status = fields.Selection([
        ('draft', 'Draft'),
        ('ready', 'Ready'),
        ('live', 'Live'),
        ('archived', 'Archived'),
    ], string='Status', default='draft', tracking=True, index=True)

    # Published %
    published_percent = fields.Float(string='Published (%)', compute='_compute_published_percent', store=True)

    # KPIs
    order_count = fields.Integer(string='Orders (#)', default=0)
    revenue = fields.Monetary(string='Revenue', currency_field='currency_id', default=0.0)
    currency_id = fields.Many2one('res.currency', string='Currency', default=lambda self: self.env.company.currency_id)

    # Catalog / taxes
    pricelist_id = fields.Many2one('product.pricelist', string='Price List')
    tax_profile_id = fields.Many2one('account.tax', string='Taxes Profile')
    # default_promo_id = fields.Many2one('sale.promotion', string='Default Promo')  # uncomment if you have it

    # Product toggles
    enable_digital = fields.Boolean(string='Enable Digital Products', default=True)
    enable_prints = fields.Boolean(string='Enable Prints', default=True)
    enable_merch = fields.Boolean(string='Enable Merchandise', default=False)
    enable_bundles = fields.Boolean(string='Enable Bundles', default=False)

    # Settings
    watermark_profile_id = fields.Many2one('photo.watermark.profile', string='Watermark Profile')
    gallery_expiry_date = fields.Date(string='Gallery Expiry')

    # Archiving
    active = fields.Boolean("Is Active", default=True)
    template_zip = fields.Binary("Template ZIP", readonly=True)
    upload_zip = fields.Binary('Upload')
    template_filename = fields.Char(default="photo_template.zip")
    qr_pack_ids = fields.One2many(
        'photo.job.qrpack',
        'job_id',
        string="QR Packs"
    )
    missing_subjects = fields.Many2many("photo.subject", relation="missing_subject")

    def action_open_add_subject_page(self):
        self.ensure_one()
        base_url = self.env['ir.config_parameter'].sudo().get_param('web.base.url')
        full_url = f"{base_url}/add_subject/{self.id}"
        return {
            'type': 'ir.actions.act_url',
            'target': 'new',
            'url': full_url,
        }

    def create_zip_template(self):
        """Generate ZIP and download immediately"""
        self.ensure_one()

        # Create ZIP in memory
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for subject in self.subject_ids:
                folder_name = f"{ustr(subject.name)}/"
                # فقط ننشئ المجلد بدون أي README
                zf.writestr(folder_name, "")

        buffer.seek(0)
        file_data = base64.b64encode(buffer.read())
        file_name = f"{self.name}_template.zip"

        # Create a downloaded attachment
        attachment = self.env['ir.attachment'].create({
            'name': file_name,
            'type': 'binary',
            'datas': file_data,
            'public': False,
            'mimetype': 'application/zip',
        })

        # Return download action
        return {
            'type': 'ir.actions.act_url',
            'url': f"/web/content/{attachment.id}?download=true",
            'target': 'self',
        }

    def action_import_zip(self):
        """Import ZIP, match folders by subject code or name, and create photo records."""
        self.ensure_one()

        if not self.upload_zip:
            raise UserError(_("Please upload a ZIP file first."))

        buffer = io.BytesIO(base64.b64decode(self.upload_zip))
        zf = zipfile.ZipFile(buffer)
        log_lines = []

        # iterate all files in the ZIP
        for name in zf.namelist():
            if name.endswith("/") or name.startswith("__MACOSX"):
                continue

            parts = name.split("/")
            folder = parts[-2] if len(parts) > 1 else ""
            filename = os.path.basename(name)
            file_data = zf.read(name)

            if not folder or folder.startswith("_"):
                log_lines.append(f"[UNASSIGNED] {filename}")
                continue

            subject = False
            for subj in self.subject_ids:
                print("subj.name", subj.name)
                print("folder.lower()", folder.lower())
                if subj.name and subj.name.lower().replace(" ", "") in folder.lower().replace(" ", ""):
                    subject = subj
                    break

            if subject:
                self.env["photo.subject.photo"].create({
                    "name": filename,
                    "subject_id": subject.id,
                    "image": base64.b64encode(file_data),
                })
                log_lines.append(f"[OK] {filename} → {subject.name}")
            else:
                log_lines.append(f"[NO MATCH] {filename}")

        # self.results_log = "\n".join(log_lines)
        return {
            "effect": {"fadeout": "slow", "message": "ZIP processed & photos imported!", "type": "rainbow_man"}
        }

    def action_import_zip_2(self):
        return {
            'name': 'Import ZIP',
            'type': 'ir.actions.act_window',
            'view_mode': 'form',
            'res_model': 'photo.job.zip.import.wizard',  # غيّريها لاسم الـ wizard الحقيقي عندك
            'res_id': self.id,
            'target': 'new',
        }

    # ===== DELETE GUARD =====
    def unlink(self):
        for job in self:
            if job.status != 'draft':
                raise UserError(_("You can only delete jobs in Draft status."))
        return super(PhotoJob, self).unlink()

    # ===== BULK ACTIONS (fixed to your fields) =====
    def action_bulk_archive(self):
        jobs = self.env['photo.job'].browse(self.env.context.get('active_ids', []))
        for job in jobs.sudo():
            job.write({'active': False, 'status': 'archived'})

    def action_bulk_unarchive(self):
        for job in self.env['photo.job'].sudo().search([('active', '=', False)]):
            job.write({'active': True, 'status': 'ready'})

    def action_bulk_unpublish(self):
        for job in self:
            job.action_unpublish()

    def action_bulk_generate_qrs(self):
        for job in self:
            if not job.subject_ids:
                raise UserError(_("Job %s has no roster; cannot generate QR pack.") % (job.name,))
            job.action_generate_qr_pack()

    def action_bulk_export_csv(self):
        """Generate CSV and return download action."""
        import io, base64, csv
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Job Code', 'Job Name', 'Client', 'Area', 'Status', 'Subjects', 'Revenue'])
        for job in self:
            writer.writerow([
                job.name or '',
                job.job_name or '',
                job.client.display_name if job.client else '',
                job.area or '',
                job.status or '',
                job.subject_count or 0,
                job.revenue or 0.0
            ])
        data = output.getvalue().encode()
        output.close()
        attachment = self.env['ir.attachment'].create({
            'name': 'photo_jobs_export.csv',
            'datas': base64.b64encode(data),
            'res_model': 'photo.job',
            'type': 'binary'
        })
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{attachment.id}?download=true',
            'target': 'new',
        }

    # ===== COMPUTES =====
    @api.depends('subject_ids', 'subject_ids.email', 'subject_ids.phone', 'subject_ids.under_legal_age',
                 'subject_ids.guardian_name')
    def _compute_subject_stats(self):
        for job in self:
            subs = job.subject_ids
            print("jnjkkjjlk")
            job.subject_count = len(subs)
            miss = 0
            sun = []
            for s in subs:
                phones = []
                emails = []
                print("s.phone", s.phone)
                contact_ok = bool((s.email and s.phone))
                if not contact_ok:
                    if len(s.contact_ids) > 0:
                        for con in s.contact_ids:
                            print("kkkk", con.phone)
                            if con.phone:
                                phones.append(con.phone)
                            if con.email:
                                emails.append(con.email)
                    if len(phones) == 0 or len(emails) == 0 and len(s.contact_ids) > 0:
                        miss += 1
                        sun.append(s.id)
            job.missing_subjects = []
            job.missing_subjects = sun
            job.missing_info_count = miss
            print("  job.missing_subjects", job.missing_subjects)

    @api.depends('subject_ids', 'subject_ids.is_published')
    def _compute_published_percent(self):
        for job in self:
            total = len(job.subject_ids)
            if not total:
                job.published_percent = 0.0
            else:
                published = len(job.subject_ids.filtered(lambda s: s.is_published))
                job.published_percent = round(100.0 * published / total, 2)

    # ===== CREATE (sequence) =====
    @api.model
    def create(self, vals):
        # if vals.get('name', '/') in ('/', False):
        if not vals.get('name') or vals.get('name') == '/':
            vals['name'] = self.env['ir.sequence'].next_by_code('photo.job') or '/'
        rec = super().create(vals)
        rec.message_post(body=_("Job created"))
        return rec

    def action_download_qr_pdf(self):
        """Return URL to custom PDF route"""
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/photo_job/{self.id}/qr_pdf',
            'target': 'self',
        }

    # ===== Smart button / window =====
    def action_open_subjects_kanban(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Subjects of %s') % self.name,
            'res_model': 'photo.subject',
            'view_mode': 'kanban,tree,form',
            'domain': [('job_id', '=', self.id)],
            'context': {
                'default_job_id': self.id,
                'default_same_person': self.w_same_person,
                'default_under_legal_age': self.w_under_legal_age,
            },
        }

    # ===== STATUS / PUBLISH WORKFLOW =====
    def action_set_draft(self):
        self.write({'status': 'draft'})
        self.message_post(body=_("Status changed to Draft"))

    def action_mark_ready(self):
        for job in self:
            if job.missing_info_count > 0:
                raise UserError(_("You still have %s subjects with missing info.") % job.missing_info_count)
        self.write({'status': 'ready'})
        self.message_post(body=_("Status changed to Ready"))

    def action_publish(self):
        for job in self:
            # allow publish from ready only
            if job.status not in ('ready', 'live'):
                raise UserError(_("You can only publish when status is Ready."))
            for s in job.subject_ids:
                # publish valid subjects only
                if (s.email or s.phone) and (not s.under_legal_age or s.guardian_name):
                    s.is_published = True
            job.status = 'live'
            job.message_post(body=_("Job published"))

    def action_unpublish(self):
        for job in self:
            job.subject_ids.write({'is_published': False})
            if job.status == 'live':
                job.status = 'ready'
            job.message_post(body=_("Job unpublished"))

    def action_archive(self):
        for rec in self:
            rec.write({'active': False, 'status': 'archived'})
            rec.message_post(body=_("Job archived"))

    # ===== QR PACK =====

    def action_generate_qr_pack(self):
        IrAttachment = self.env['ir.attachment']
        QrPack = self.env['photo.job.qrpack']

        for job in self:
            valid_subs = job.subject_ids.filtered(
                lambda s: (s.email or s.phone) and (not s.under_legal_age or s.guardian_name)
            )

            if not valid_subs:
                raise UserError(_("At least one valid subject is required to generate a QR pack."))

            content = (
                    "QR PACK for job %s\nSubjects: %s" %
                    (job.name, ", ".join(valid_subs.mapped("name") or []))
            ).encode("utf-8")

            # ✅ الحل الصحيح — encode مباشرة
            att = IrAttachment.create({
                'name': f"qr_pack_{job.name.replace('/', '_')}.txt",
                'type': 'binary',
                'datas': base64.b64encode(content),
                'res_model': 'photo.job',
                'res_id': job.id,
                'mimetype': 'text/plain',
            })

            QrPack.create({
                'job_id': job.id,
                'attachment_id': att.id,
            })

            job.message_post(body=_("QR pack generated"))

    def action_download_qrs_zip(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/photo_job/qrs/{self.id}.zip',
            'target': 'self',
        }


class PhotoJobQrPack(models.Model):
    _name = 'photo.job.qrpack'
    _description = 'Photo Job QR Pack'
    _order = 'create_date desc'

    job_id = fields.Many2one('photo.job', required=True, ondelete='cascade')
    attachment_id = fields.Many2one('ir.attachment', string='Pack File', required=True)
    create_date = fields.Datetime(string='Generated On', readonly=True)
    create_uid = fields.Many2one('res.users', string='Generated By', readonly=True)
    qr_image = fields.Binary(related="attachment_id.datas", string="QR Code", store=False)

    def action_download(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_url',
            'url': f'/web/content/{self.attachment_id.id}?download=true',
            'target': 'new',
        }
