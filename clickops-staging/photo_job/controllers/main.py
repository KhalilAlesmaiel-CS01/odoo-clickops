# -*- coding: utf-8 -*-
import base64
import io
import zipfile
from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas
from odoo import http
from odoo.http import request, content_disposition
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
import qrcode
from io import BytesIO

class PhotoJobController(http.Controller):
    @http.route('/photo_job/qrs/<int:job_id>.zip', type='http', auth='user')
    def download_qrs(self, job_id, **kw):
        job = request.env['photo.job'].browse(job_id).sudo()

        if not job.exists():
            return request.not_found()
        mem = io.BytesIO()
        with zipfile.ZipFile(mem, 'w', zipfile.ZIP_DEFLATED) as zf:
            for s in job.subject_ids:
                if not s.qr_image:
                    s._generate_qr(force=True)
                zf.writestr(f"{s.subject_id_clean}.png", base64.b64decode(s.qr_image))
        mem.seek(0)
        headers = [
            ('Content-Type', 'application/zip'),
            ('Content-Disposition', f"attachment; filename={job.name}_QRs.zip")
        ]

        return request.make_response(mem.read(), headers)

    @http.route('/add_subject/<int:job_id>', type='http', auth='public', website=True)
    def add_subject_form(self, job_id, **kw):
        job = request.env['photo.job'].sudo().browse(job_id)
        print("job_name", job.job_name)
        return request.render('photo_job.add_subject_template', {
            'job_id': job_id,
            'job_name': job.job_name,  # 🔥 الاسم جاهز الآن

        })

    @http.route('/submit_subject/<int:job_id>', type='http', auth='public', methods=['POST'], csrf=False)
    def submit_subject(self, job_id, **kw):

        name = (kw.get('first_name') or '').strip()
        email = (kw.get('last_name') or '').strip()
        phone = (kw.get('number') or '').strip()

        # values for photo.subject
        vals = {
            'name': name,
            'email': email,
            'phone': phone,
            'job_id': job_id,
        }

        # ----- Check if subject already exists -----
        existing_subject = request.env['photo.subject'].sudo().search([
            '|', '|',
            ('name', '=', name),
            ('email', '=', email),
            ('phone', '=', phone),
        ], limit=1)
        print("existing_subject", existing_subject)

        if existing_subject:
            return request.render('photo_job.subject_exists_template', {
                'subject': existing_subject,
                'job_id': job_id,
            })

        # ----- Create Subject -----
        subject = request.env['photo.subject'].sudo().create(vals)

        # ----- Create Contact (res.partner) -----
        partner = request.env['res.partner'].sudo().create({
            'name': name,
            'email': email,
            'phone': phone,
            'photo_subject_id': subject.id,
            'type': 'contact',
        })

        # ----- Create User automatically (Portal User) -----
        if partner.email:
            # check if user already exists
            existing_user = request.env['res.users'].sudo().search([
                ('login', '=', partner.email)
            ], limit=1)

            if not existing_user:
                # generate password = NameWithoutSpaces + ID
                clean_name = (partner.name or "").replace(" ", "")
                password = f"{clean_name}{partner.id}"

                new_user = request.env['res.users'].sudo().create({
                    'name': partner.name,
                    'login': partner.email,
                    'email': partner.email,
                    'password': password,
                    'partner_id': partner.id,
                    'groups_id': [(4, request.env.ref('base.group_portal').id)],
                })
                wizard = request.env['change.password.wizard'].sudo().create({
                    'user_ids': [(0, 0, {
                        'user_id': new_user.id,
                        'new_passwd': password,
                    })]
                })

                wizard.sudo().change_password_button()

                # optional: link user to subject (if field exists)
                if 'user_id' in subject._fields:
                    subject.user_id = new_user.id

        # ----- Render Success Page -----
        return request.render('photo_job.thank_you_template', {
            'subject': subject,
            'job_id': job_id,
        })

    @http.route('/photo_job/<int:job_id>/qr_pdf', type='http', auth='user')
    def download_job_qr_pdf(self, job_id, **kwargs):
        job = request.env['photo.job'].sudo().browse(job_id)

        if not job.exists():
            return request.not_found()

        buffer = BytesIO()
        pdf = canvas.Canvas(buffer, pagesize=A4)
        width, height = A4

        # ---------- HEADER ----------
        pdf.setFillColor(HexColor("#81cada"))  # dark blue/gray
        pdf.rect(0, height - 80, width, 80, fill=True, stroke=False)

        pdf.setFillColor("white")
        pdf.setFont("Helvetica-Bold", 22)
        pdf.drawString(40, height - 50, f"QR Codes – Job {job.name}")

        pdf.setFont("Helvetica", 12)
        pdf.drawRightString(width - 40, height - 50, "Generated by PhotoStudio")

        y = height - 120

        # ---------- SUBJECT CARDS ----------
        for sub in job.subject_ids:

            # Start new page if needed
            if y < 180:
                pdf.showPage()
                # redraw header
                pdf.setFillColor(HexColor("#81cada"))
                pdf.rect(0, height - 80, width, 80, fill=True, stroke=False)
                pdf.setFillColor("white")
                pdf.setFont("Helvetica-Bold", 22)
                pdf.drawString(40, height - 50, f"QR Codes – Job {job.name}")
                y = height - 120

            # Box background
            pdf.setFillColor(HexColor("#ECEFF1"))
            pdf.roundRect(30, y - 140, width - 60, 140, radius=12, fill=True, stroke=False)

            # Border
            pdf.setLineWidth(2)
            pdf.setStrokeColor(HexColor("#e3f3f7"))
            pdf.roundRect(30, y - 140, width - 60, 140, radius=12, fill=False)

            # ---------- Details Text ----------
            pdf.setFillColor(HexColor("#37474F"))
            pdf.setFont("Helvetica-Bold", 14)
            pdf.drawString(50, y - 20, f"Name:  {sub.name}")

            pdf.setFont("Helvetica", 12)
            pdf.drawString(50, y - 45, f"Email:  {sub.email or 'N/A'}")
            pdf.drawString(50, y - 65, f"Phone:  {sub.phone or 'N/A'}")

            # ---------- QR Code ----------
            qr_text = f"{job.name} - {sub.name} - {sub.email or sub.phone}"
            qr = qrcode.QRCode(box_size=6, border=1)
            qr.add_data(qr_text)
            qr.make(fit=True)

            qr_img = qr.make_image(fill_color="black", back_color="white")
            img_buf = BytesIO()
            qr_img.save(img_buf, format='PNG')
            qr_final = ImageReader(img_buf)

            # Draw QR on right side
            qr_size = 110
            pdf.drawImage(qr_final, width - 160, y - 130, qr_size, qr_size)

            y -= 170

        pdf.save()
        pdf_data = buffer.getvalue()
        buffer.close()

        return request.make_response(
            pdf_data,
            [
                ('Content-Type', 'application/pdf'),
                ('Content-Disposition', content_disposition(f"{job.name}_qr_codes.pdf"))
            ]
        )
