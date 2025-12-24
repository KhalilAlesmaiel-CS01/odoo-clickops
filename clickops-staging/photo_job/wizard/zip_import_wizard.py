import base64
import io
import os
import zipfile

from odoo import models, fields
from odoo.exceptions import UserError


class PhotoJobZipImportWizard(models.TransientModel):
    _name = "photo.job.zip.import.wizard"
    _description = "Import ZIP Wizard"

    upload_zip = fields.Binary("ZIP File", required=True)

    def action_import(self):
        """Called when clicking IMPORT button"""
        self.ensure_one()

        job_id = self.env.context.get("active_id")
        job = self.env["photo.job"].browse(job_id)

        if not job:
            raise UserError("No job found.")

        if not self.upload_zip:
            raise UserError("Please upload a ZIP file first.")

        buffer = io.BytesIO(base64.b64decode(self.upload_zip))
        zf = zipfile.ZipFile(buffer)

        for name in zf.namelist():
            if name.endswith("/") or name.startswith("__MACOSX"):
                continue

            parts = name.split("/")
            folder = parts[-2] if len(parts) > 1 else ""
            filename = os.path.basename(name)
            file_data = zf.read(name)

            if not folder or folder.startswith("_"):
                continue

            subject = False
            for subj in job.subject_ids:
                if subj.name and subj.name.lower().replace(" ", "") in folder.lower().replace(" ", ""):
                    subject = subj
                    break

            if subject:
                self.env["photo.subject.photo"].create({
                    "name": filename,
                    "subject_id": subject.id,
                    "image": base64.b64encode(file_data),
                })

        return {
            "effect": {"fadeout": "slow", "message": "ZIP imported successfully!", "type": "rainbow_man"}
        }
