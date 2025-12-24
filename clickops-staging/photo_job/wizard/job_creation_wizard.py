# -*- coding: utf-8 -*-
import base64
import csv
import io

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class PhotoJobCreationWizard(models.TransientModel):
    """Wizard لإنشاء Photo Job خطوة بخطوة"""
    _name = 'photo.job.create.wizard'
    _description = 'Photo Job Creation Wizard'

    # ===== STEP TRACKING =====
    current_step = fields.Selection([
        ('step1_basic', 'Basic Info'),
        ('step2_subjects', 'Add Subjects'),
        ('step3_upload', 'Upload Photos'),
        ('step4_review', 'Review & Submit'),
    ], default='step1_basic', required=True)

    # ===== STEP 1: BASIC INFO =====
    job_name = fields.Char(string='Job Name', required=True)
    description = fields.Text(string='Description')
    client_id = fields.Many2one('res.partner', string='Client')
    area = fields.Char(string='Area')
    shooting_date_start = fields.Datetime(string='Shooting Start')
    shooting_date_end = fields.Datetime(string='Shooting End')

    # ===== STEP 2: YES/NO QUESTIONS =====
    has_subject_list = fields.Boolean(
        string='Do you have a subject list ready?',
        default=False
    )
    wants_download_template = fields.Boolean(
        string='Do you want to download a template ZIP first?',
        default=False
    )

    # ===== STEP 2: SUBJECTS DATA =====
    subject_ids = fields.One2many(
        'photo.job.create.wizard.subject',
        'wizard_id',
        string='Subjects'
    )

    # Option B: CSV Import
    import_csv_file = fields.Binary(string='Import CSV')
    import_csv_filename = fields.Char()

    # ===== STEP 3: UPLOAD =====
    upload_zip_file = fields.Binary(string='Upload ZIP with Photos')
    upload_zip_filename = fields.Char()

    # ===== DRAFT JOB REFERENCE =====
    draft_job_id = fields.Many2one(
        'photo.job',
        string='Draft Job',
        readonly=True
    )

    # ===== COMPUTED: STEP VISIBILITY =====
    show_subject_import = fields.Boolean(
        compute='_compute_step_visibility',
        string='Show Import Option'
    )
    show_manual_entry = fields.Boolean(
        compute='_compute_step_visibility'
    )
    show_upload_step = fields.Boolean(
        compute='_compute_step_visibility'
    )

    @api.depends('has_subject_list', 'current_step', 'draft_job_id')
    def _compute_step_visibility(self):
        """حساب visibility للخطوات بناءً على Yes/No answers"""
        for rec in self:
            rec.show_subject_import = (
                rec.current_step == 'step2_subjects' and
                rec.has_subject_list
            )
            rec.show_manual_entry = (
                rec.current_step == 'step2_subjects' and
                not rec.has_subject_list
            )
            rec.show_upload_step = (
                rec.current_step == 'step3_upload' and
                rec.draft_job_id
            )

    # ===== STEP NAVIGATION =====
    def action_next_step(self):
        """الانتقال للخطوة التالية مع validation"""
        self.ensure_one()

        if self.current_step == 'step1_basic':
            if not self.job_name:
                raise UserError(_('Job Name is required'))
            self._ensure_draft_job()

        elif self.current_step == 'step2_subjects':
            if not self.draft_job_id:
                raise UserError(_('Please complete Step 1 first'))
            # Save manual subjects first
            if self.subject_ids:
                self.action_save_wizard_subjects()
            # Validate: check actual job subjects (source of truth)
            if not self.draft_job_id.subject_ids:
                raise UserError(_('Please add at least one subject'))

        elif self.current_step == 'step3_upload':
            if not self.draft_job_id:
                raise UserError(_('Please complete previous steps first'))

        # Move to next step
        step_order = [
            'step1_basic',
            'step2_subjects',
            'step3_upload',
            'step4_review'
        ]
        current_idx = step_order.index(self.current_step)
        if current_idx < len(step_order) - 1:
            self.current_step = step_order[current_idx + 1]

        return self._reload_wizard()

    def action_previous_step(self):
        """الرجوع للخطوة السابقة"""
        step_order = [
            'step1_basic',
            'step2_subjects',
            'step3_upload',
            'step4_review'
        ]
        current_idx = step_order.index(self.current_step)
        if current_idx > 0:
            self.current_step = step_order[current_idx - 1]
        return self._reload_wizard()

    def _reload_wizard(self):
        """إعادة تحميل wizard view"""
        return {
            'type': 'ir.actions.act_window',
            'name': _('Create Photo Job'),
            'res_model': 'photo.job.create.wizard',
            'res_id': self.id,
            'view_mode': 'form',
            'target': 'new',
        }

    # ===== DRAFT JOB MANAGEMENT =====
    def _ensure_draft_job(self):
        """إنشاء أو تحديث draft job"""
        if not self.draft_job_id:
            self.draft_job_id = self.env['photo.job'].create({
                'job_name': self.job_name,
                'description': self.description,
                'client': self.client_id.id if self.client_id else False,
                'area': self.area,
                'shooting_date_start': self.shooting_date_start,
                'shooting_date_end': self.shooting_date_end,
                'status': 'draft',
            })
        else:
            self.draft_job_id.write({
                'job_name': self.job_name,
                'description': self.description,
                'client': self.client_id.id if self.client_id else False,
                'area': self.area,
                'shooting_date_start': self.shooting_date_start,
                'shooting_date_end': self.shooting_date_end,
            })
        return self.draft_job_id

    # ===== SUBJECTS MANAGEMENT =====
    def action_save_wizard_subjects(self):
        """حفظ subjects من wizard إلى photo.subject"""
        if not self.draft_job_id:
            raise UserError(_('Please complete Step 1 first'))

        for wizard_subject in self.subject_ids:
            existing = self.env['photo.subject'].search([
                ('job_id', '=', self.draft_job_id.id),
                ('name', '=', wizard_subject.name)
            ], limit=1)

            if not existing:
                self.env['photo.subject'].create({
                    'job_id': self.draft_job_id.id,
                    'name': wizard_subject.name,
                    'email': wizard_subject.email,
                    'phone': wizard_subject.phone,
                    'guardian_name': wizard_subject.guardian_name,
                    'guardian_email': wizard_subject.guardian_email,
                    'guardian_phone': wizard_subject.guardian_phone,
                    'under_legal_age': wizard_subject.under_legal_age,
                })
        return True

    def action_import_csv(self):
        """استيراد subjects من CSV"""
        if not self.import_csv_file:
            raise UserError(_('Please upload a CSV file'))

        if not self.draft_job_id:
            self._ensure_draft_job()

        try:
            data = base64.b64decode(self.import_csv_file)
            text = data.decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(text))
        except Exception as e:
            raise UserError(_('CSV parse error: %s') % e)

        CSV_COLUMNS = [
            'Subject_Name', 'Subject_Phone', 'Subject_Email',
            'Guardian_1_Name', 'Guardian_1_Phone', 'Guardian_1_Email',
            'Guardian_2_Name', 'Guardian_2_Phone', 'Guardian_2_Email'
        ]

        missing = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise UserError(_('Missing columns: %s') % ', '.join(missing))

        Subject = self.env['photo.subject']
        Partner = self.env['res.partner']

        created_count = 0
        for row in reader:
            subject_name = (row.get('Subject_Name') or '').strip()
            if not subject_name:
                continue

            subject_vals = {
                'job_id': self.draft_job_id.id,
                'name': subject_name,
                'email': (row.get('Subject_Email') or '').strip(),
                'phone': (row.get('Subject_Phone') or '').strip(),
                'guardian_name': (row.get('Guardian_1_Name') or '').strip(),
                'guardian_phone': (row.get('Guardian_1_Phone') or '').strip(),
                'guardian_email': (row.get('Guardian_1_Email') or '').strip(),
                'guardian_name_1': (row.get('Guardian_2_Name') or '').strip(),
                'guardian_phone_1': (row.get('Guardian_2_Phone') or '').strip(),
                'guardian_email_1': (row.get('Guardian_2_Email') or '').strip(),
            }
            subject = Subject.create(subject_vals)
            created_count += 1

            # Create contacts
            contact_data = []
            if subject.name:
                contact_data.append({
                    'name': subject.name,
                    'email': subject.email,
                    'phone': subject.phone,
                })
            if subject.guardian_name or subject.guardian_phone or subject.guardian_email:
                contact_data.append({
                    'name': subject.guardian_name or 'Guardian 1',
                    'email': subject.guardian_email,
                    'phone': subject.guardian_phone,
                })
            if subject.guardian_name_1 or subject.guardian_phone_1 or subject.guardian_email_1:
                contact_data.append({
                    'name': subject.guardian_name_1 or 'Guardian 2',
                    'email': subject.guardian_email_1,
                    'phone': subject.guardian_phone_1,
                })

            for c in contact_data:
                partner = Partner.sudo().create({
                    'name': c['name'],
                    'email': c.get('email'),
                    'phone': c.get('phone'),
                    'photo_subject_id': subject.id,
                    'type': 'contact',
                })

                if not partner.email:
                    continue

                existing_user = self.env['res.users'].sudo().search([
                    ('login', '=', partner.email)
                ], limit=1)
                if existing_user:
                    continue

                clean_name = (partner.name or "").replace(" ", "")
                password = f"{clean_name}{partner.id}"

                user = self.env['res.users'].sudo().create({
                    'name': partner.name,
                    'login': partner.email,
                    'email': partner.email,
                    'password': password,
                    'partner_id': partner.id,
                    'groups_id': [(4, self.env.ref('base.group_portal').id)],
                })

                wizard = self.env['change.password.wizard'].sudo().create({
                    'user_ids': [(0, 0, {
                        'user_id': user.id,
                        'new_passwd': password,
                    })]
                })
                wizard.sudo().change_password_button()

        self.draft_job_id._compute_subject_stats()

        return {
            'effect': {
                'fadeout': 'slow',
                'message': _('%s subjects imported successfully!') % created_count,
                'type': 'rainbow_man'
            }
        }

    # ===== TEMPLATE & UPLOAD =====
    def action_download_template(self):
        """تحميل ZIP template"""
        if not self.draft_job_id:
            raise UserError(_('Please complete Step 1 first'))

        if not self.draft_job_id.subject_ids:
            raise UserError(_('Please add subjects first before downloading template'))

        return self.draft_job_id.create_zip_template()

    def action_upload_zip(self):
        """رفع ZIP مع الصور"""
        if not self.upload_zip_file:
            raise UserError(_('Please upload a ZIP file'))

        if not self.draft_job_id:
            raise UserError(_('Job not found'))

        self.draft_job_id.write({
            'upload_zip': self.upload_zip_file
        })

        return self.draft_job_id.action_import_zip()

    # ===== FINAL SUBMIT =====
    def action_final_submit(self):
        """Submit نهائي"""
        if not self.draft_job_id:
            raise UserError(_('Job not found'))

        if not self.draft_job_id.subject_ids:
            raise UserError(_('Please add at least one subject'))

        self.draft_job_id.action_mark_ready()

        return {
            'type': 'ir.actions.act_window',
            'name': _('Photo Job'),
            'res_model': 'photo.job',
            'res_id': self.draft_job_id.id,
            'view_mode': 'form',
            'target': 'current',
        }


class PhotoJobCreationWizardSubject(models.TransientModel):
    """Temporary subject entries في wizard"""
    _name = 'photo.job.create.wizard.subject'
    _description = 'Wizard Subject Entry'

    wizard_id = fields.Many2one(
        'photo.job.create.wizard',
        required=True,
        ondelete='cascade'
    )

    name = fields.Char(string='Name', required=True)
    email = fields.Char(string='Email')
    phone = fields.Char(string='Phone')
    guardian_name = fields.Char(string='Guardian Name')
    guardian_email = fields.Char(string='Guardian Email')
    guardian_phone = fields.Char(string='Guardian Phone')
    under_legal_age = fields.Boolean(string='Under Legal Age', default=False)

