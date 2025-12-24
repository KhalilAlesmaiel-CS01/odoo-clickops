{
    'name': 'Photo Gallery Package Final',
    'version': '1.0',
    'depends': ['website', 'website_sale'],
    'data': [
        # 'views/assets.xml',
        'views/gallery_packages_page.xml',
        'views/gallery_package_detail.xml',
        'views/product_template_view.xml',
        # 'views/website_cart_inherit.xml'
    ],
    'assets': {
        'web.assets_frontend': [
            '/photo_gallery_package_final/static/src/js/selection.js',
            '/photo_gallery_package_final/static/src/css/gallery_style.css',

        ],
    },
    'application': True,
    'license': 'LGPL-3',
    'installable': True,
}
