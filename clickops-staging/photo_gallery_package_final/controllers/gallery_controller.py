# class GalleryController(http.Controller):
#
#     @http.route('/gallery/packages', type='http', auth='public', website=True)
#     def packages(self):
#         categories = request.env['product.public.category'].sudo().search([])
#         photos = request.env['product.template'].sudo().search([], limit=10)
#         return request.render("photo_gallery_package_final.gallery_packages_page", {
#             'categories': categories,
#             'photos': photos
#         })
#
#     # @http.route('/gallery/package/<int:cat_id>', type='http', auth='public', website=True)
#     # def package_detail(self, cat_id):
#     #     category = request.env['product.public.category'].sudo().browse(cat_id)
#     #     products = request.env['product.template'].sudo().search([
#     #         ('public_categ_ids','in',category.id)
#     #     ])
#     #     return request.render("photo_gallery_package_final.package_detail_page", {
#     #         'category': category,
#     #         'products': products
#     #     })
#     @http.route('/gallery/package/<int:category_id>', type='http', auth='public', website=True)
#     def package_detail(self, category_id):
#         category = request.env['product.public.category'].sudo().browse(category_id)
#
#         # كل المنتجات ضمن الكاتيجوري
#         products = request.env['product.template'].sudo().search([
#             ('public_categ_ids', 'in', category.id)
#         ])
#
#         # صور المستخدم (دمي الآن)
#         user_photos = [
#             "/photo_gallery_package/static/src/img/demo1.jpg",
#             "/photo_gallery_package/static/src/img/demo2.jpg",
#             "/photo_gallery_package/static/src/img/demo3.jpg",
#         ]
#
#         # إذا ما في → حط Placeholder
#         placeholder = "/photo_gallery_package/static/src/img/placeholder.svg"
#
#         return request.render("photo_gallery_package_final.package_detail_page", {
#             "category": category,
#             "products": products,
#             "user_photos": user_photos,
#             "placeholder": placeholder,
#         })
from odoo import http
from odoo.http import request


class GalleryController(http.Controller):
    #
    # @http.route('/gallery/packages', type='http', auth='public', website=True)
    # def show_packages(self):
    #     photos = request.env['ir.attachment'].sudo().search([
    #         ('mimetype', 'ilike', 'image'),
    #     ], limit=20)
    #
    #     categories = request.env['product.public.category'].sudo().search([])
    #
    #     return request.render("photo_gallery_package_final.gallery_packages_page", {
    #         'photos': photos,
    #         'categories': categories,
    #     })
    @http.route([
        '/gallery/packages',
        '/gallery/packages/<path:extra>',
    ], type='http', auth='public', website=True, csrf=False)
    def show_packages(self, extra=None):

        if request.env.user._is_public():
            return request.redirect('/web/login?redirect=/gallery/packages')

        partner_id = request.env.user.partner_id
        # subject = request.env['photo.subject'].sudo().search([
        #     ('id', '=', 7)
        # ], limit=1)
        subject = request.env['photo.subject'].sudo().search([
            ('contact_ids', 'in', [partner_id.id])
        ], limit=1)
        job_id = request.env['photo.job'].sudo().search([("subject_ids", "in", [subject.id])])

        photos = request.env['photo.subject.photo'].sudo().search([
            ('subject_id', '=', subject.id)
        ])

        categories = request.env['product.public.category'].sudo().search([("id", "in", job_id.packages.ids)])

        return request.render("photo_gallery_package_final.gallery_packages_page", {
            'photos': photos,
            'categories': categories,
            'db': request.db,  # اختياري
        })

    #
    # @http.route('/gallery/package/<int:category_id>', type='http', auth='public', website=True)
    # def package_detail(self, category_id):
    #     category = request.env['product.public.category'].sudo().browse(category_id)
    #
    #     products = request.env['product.template'].sudo().search([
    #         ('public_categ_ids', 'in', category.id)
    #     ])
    #
    #     return request.render("photo_gallery_package_final.package_detail_page", {
    #         'category': category,
    #         'products': products,
    #     })

    @http.route('/gallery/package/<int:category_id>', type='http', auth='public', website=True)
    def package_detail(self, category_id):

        partner = request.env.user.partner_id

        # subject = request.env['photo.subject'].sudo().search([
        #     ('partner_id', '=', partner.id)
        # ], limit=1)
        #
        # photos = request.env['photo.subject.photo'].sudo().search([
        #     ('subject_id', '=', subject.id)
        # ])
        partner_id = request.env.user.partner_id
        print("partner_id", partner_id)
        # subject = request.env['photo.subject'].sudo().search([
        #     ('id', '=', 7)
        # ], limit=1)
        subject = request.env['photo.subject'].sudo().search([
            ('contact_ids', 'in', [partner_id.id])
        ], limit=1)
        print("subject", subject)
        # subject = request.env['photo.subject'].sudo().search([("id", "=", 7)])
        photos = request.env['photo.subject.photo'].sudo().search([
            ('subject_id', '=', subject.id)
        ])

        category = request.env['product.public.category'].sudo().browse(category_id)

        products = request.env['product.template'].sudo().search([
            ('public_categ_ids', 'in', category.id)
        ])
        print("photos;;;", photos)

        return request.render("photo_gallery_package_final.package_detail_page", {
            'category': category,
            'products': products,
            'photos': photos,
        })

    # @http.route('/gallery/add_to_cart', type='json', auth='public', methods=['POST'], website=True)
    # def add_to_cart(self, selections):
    #     order = request.website.sale_get_order(force_create=True)
    #     for pid, qty in selections.items():
    #         order._cart_update(product_id=int(pid), add_qty=int(qty))
    #     return True
    # @http.route('/gallery/add_to_cart', type='json', auth='public', website=True)
    # def add_to_cart(self, selections):
    #     # الحصول على الموقع الحالي
    #     Website = request.env["website"]
    #     website = Website.get_current_website()
    #
    #     # إنشاء / جلب سلة الشراء
    #     order = website.sale_get_order(force_create=True)
    #     print("selections", selections)
    #     for orde in order.order_line:
    #         print("order::", orde.product_id)
    #
    #     for pid, imgs in selections.items():
    #         qty_total = imgs
    #         product_product = request.env['product.product'].sudo().search([('product_tmpl_id', '=', int(pid))])
    #         order._cart_update(
    #             product_id=int(product_product.id),
    #             add_qty=qty_total,
    #             set_qty=False
    #         )
    #
    #     return {"status": "ok"}

    @http.route('/gallery/add_to_cart', type='json', auth='public', website=True)
    def add_to_cart(self, selections):

        # selections = { product_id: { photo_id: qty } }

        order = request.website.sale_get_order(force_create=True)

        for product_id, photos_dict in selections.items():

            total_qty = sum(photos_dict.values())
            # qty_total = photos_dict
            product_product = request.env['product.product'].sudo().search([('product_tmpl_id', '=', int(product_id))])

            line = order._cart_update(
                product_id=int(product_product),
                set_qty=total_qty
            )

            # line_id = line.get("line_id")
            # if not line_id:
            #     continue
            #
            # line_obj = request.env['sale.order.line'].sudo().browse(line_id)
            #
            # photo_ids = [int(pid) for pid in photos_dict.keys()]
            # line_obj.selected_photo_ids = [(6, 0, photo_ids)]

        return {"status": "ok"}
