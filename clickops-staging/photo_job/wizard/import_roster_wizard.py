# -*- coding: utf-8 -*-
import base64
import csv
import io

from odoo import models, fields, _
from odoo.exceptions import UserError

CSV_COLUMNS = [
    'Subject_Name', 'Subject_Phone', 'Subject_Email',
    'Guardian_1_Name', 'Guardian_1_Phone', 'Guardian_1_Email',
    'Guardian_2_Name', 'Guardian_2_Phone', 'Guardian_2_Email'
]


class ImportRosterWizard(models.TransientModel):
    _name = 'photo.job.import.roster.wizard'
    _description = 'Import Subjects Roster into Job'

    job_id = fields.Many2one('photo.job', required=True)
    same_person = fields.Boolean(string='Subject is the same person',
                                 default=lambda self: self.env.context.get('default_same_person', True))
    under_legal_age = fields.Boolean(string='Under legal age; parents in control',
                                     default=lambda self: self.env.context.get('default_under_legal_age', False))

    file = fields.Binary(required=True)
    filename = fields.Char()

    def action_import(self):
        self.ensure_one()
        if not self.file:
            raise UserError(_('Please upload a CSV file.'))

        # --- Decode CSV file ---
        try:
            data = base64.b64decode(self.file)
            text = data.decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(text))
        except Exception as e:
            raise UserError(_('CSV parse error: %s') % e)

        # --- Check required columns ---
        missing = [c for c in CSV_COLUMNS if c not in (reader.fieldnames or [])]
        if missing:
            raise UserError(_('Missing columns: %s') % ', '.join(missing))

        Subject = self.env['photo.subject']
        Partner = self.env['res.partner']

        for row in reader:
            subject_name = (row.get('Subject_Name') or '').strip()
            if not subject_name:
                continue  # skip completely empty rows

            # === Create Subject record ===
            subject_vals = {
                'job_id': self.job_id.id,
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

            # === Dynamically build contacts list ===
            contact_data = []

            # Subject contact (always create if subject exists)
            if subject.name:
                contact_data.append({
                    'name': subject.name,
                    'email': subject.email,
                    'phone': subject.phone,
                })

            # Guardian 1 contact
            if any([
                subject.guardian_name,
                subject.guardian_phone,
                subject.guardian_email
            ]):
                contact_data.append({
                    'name': subject.guardian_name or 'Guardian 1',
                    'email': subject.guardian_email,
                    'phone': subject.guardian_phone,
                })

            # Guardian 2 contact
            if any([
                subject.guardian_name_1,
                subject.guardian_phone_1,
                subject.guardian_email_1
            ]):
                contact_data.append({
                    'name': subject.guardian_name_1 or 'Guardian 2',
                    'email': subject.guardian_email_1,
                    'phone': subject.guardian_phone_1,
                })

            # === Create contacts in res.partner ===
            # === Create contacts in res.partner AND users ===
            for c in contact_data:
                # Create partner
                partner = Partner.sudo().create({
                    'name': c['name'],
                    'email': c.get('email'),
                    'phone': c.get('phone'),
                    'photo_subject_id': subject.id,
                    'type': 'contact',
                })

                # Skip user creation if no email
                if not partner.email:
                    continue

                # Check if a user with this login already exists
                existing_user = self.env['res.users'].sudo().search([('login', '=', partner.email)], limit=1)
                if existing_user:
                    continue

                # --- Generate password ---
                clean_name = (partner.name or "").replace(" ", "")  # remove spaces
                password = f"{clean_name}{partner.id}"  # Name + ID

                # --- Create User ---
                user = self.env['res.users'].sudo().create({
                    'name': partner.name,
                    'login': partner.email,  # login = email
                    'email': partner.email,
                    'password': password,
                    'partner_id': partner.id,
                    'groups_id': [(4, self.env.ref('base.group_portal').id)],  # make them Portal Users
                })
                wizard = self.env['change.password.wizard'].sudo().create({
                    'user_ids': [(0, 0, {
                        'user_id': user.id,
                        'new_passwd': password,
                    })]
                })

                wizard.sudo().change_password_button()

                # Optional: link subject to user (if you have user_id field)
                # subject.user_id = user.id
        self.job_id._compute_subject_stats()
        return self.job_id.action_open_subjects_kanban()
